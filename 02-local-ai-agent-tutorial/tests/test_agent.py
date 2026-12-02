import json
import os
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

_fake_openai = types.ModuleType("openai")
_fake_openai.OpenAI = mock.MagicMock()
sys.modules.setdefault("openai", _fake_openai)

from agent import main as agent_main
from agent import policy, tools_fs


def make_reply(content, tool_calls=None):
    message = types.SimpleNamespace(content=content, tool_calls=tool_calls)
    return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)])


class TestChatLoop(unittest.TestCase):
    def setUp(self):
        agent_main.client = mock.MagicMock()

    def test_main_remembers_across_turns_and_exits(self):
        agent_main.client.chat.completions.create.side_effect = [
            make_reply("nice to meet you, Ada"),
            make_reply("Your name is Ada."),
        ]
        inputs = iter(["my name is Ada", "what is my name?", "exit"])
        with mock.patch("builtins.input", lambda prompt="": next(inputs)):
            with mock.patch("builtins.print"):
                agent_main.main()
        self.assertEqual(agent_main.client.chat.completions.create.call_count, 2)
        second_call_messages = agent_main.client.chat.completions.create.call_args_list[1].kwargs["messages"]
        self.assertIn({"role": "user", "content": "my name is Ada"}, second_call_messages)


class TestRunAgent(unittest.TestCase):
    def setUp(self):
        agent_main.client = mock.MagicMock()

    def _call(self, name="nope", args="{}"):
        return types.SimpleNamespace(
            id="call-1", function=types.SimpleNamespace(name=name, arguments=args)
        )

    def test_plain_answer_exits_after_one_model_call(self):
        agent_main.client.chat.completions.create.return_value = make_reply("the answer")
        messages = []
        with mock.patch("builtins.print"):
            agent_main.run_agent(messages)
        self.assertEqual(agent_main.client.chat.completions.create.call_count, 1)
        self.assertEqual(messages[-1].content, "the answer")

    def test_tool_call_goes_through_dispatch_stub_and_loops(self):
        agent_main.client.chat.completions.create.side_effect = [
            make_reply(None, tool_calls=[self._call("mystery_tool")]),
            make_reply("done"),
        ]
        messages = []
        with mock.patch("builtins.print"):
            agent_main.run_agent(messages)
        tool_messages = [m for m in messages if isinstance(m, dict) and m.get("role") == "tool"]
        self.assertEqual(len(tool_messages), 1)
        self.assertEqual(tool_messages[0]["tool_call_id"], "call-1")
        self.assertEqual(tool_messages[0]["content"], "error: unknown tool mystery_tool")
        self.assertEqual(agent_main.client.chat.completions.create.call_count, 2)

    def test_max_turns_caps_the_loop(self):
        agent_main.client.chat.completions.create.return_value = make_reply(
            None, tool_calls=[self._call()]
        )
        with mock.patch("builtins.print"):
            agent_main.run_agent([], max_turns=3)
        self.assertEqual(agent_main.client.chat.completions.create.call_count, 3)


class TestFsTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        tools_fs.JAIL_ROOT = os.path.realpath(self.tmp)
        tools_fs.CWD["cwd"] = os.path.realpath(self.tmp)
        self._ask = set(policy.ASK)
        policy.ASK.clear()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        policy.ASK.clear()
        policy.ASK.update(self._ask)

    def _call(self, name, args):
        return types.SimpleNamespace(
            function=types.SimpleNamespace(name=name, arguments=json.dumps(args))
        )

    def test_write_and_read_roundtrip(self):
        tools_fs.write_file("sub/hello.txt", "hi there")
        self.assertEqual(tools_fs.read_file("sub/hello.txt"), "hi there")
        self.assertIn("hello.txt", tools_fs.list_dir("sub"))

    def test_jail_blocks_paths_outside_root(self):
        with self.assertRaises(PermissionError):
            tools_fs.read_file("/etc/passwd")
        with self.assertRaises(PermissionError):
            tools_fs.write_file("../escape.txt", "nope")

    def test_read_truncation_notice_and_offset(self):
        tools_fs.write_file("big.txt", "x" * 9000)
        first = tools_fs.read_file("big.txt")
        self.assertIn("(truncated at 8000 bytes; re-read with offset=8000 for more)", first)
        rest = tools_fs.read_file("big.txt", offset=8000)
        self.assertEqual(rest, "x" * 1000)

    def test_cd_changes_cwd_and_rejects_files(self):
        tools_fs.mkdir("inner")
        tools_fs.write_file("plain.txt", "x")
        self.assertIn("cwd is now", tools_fs.cd("inner"))
        self.assertTrue(tools_fs.CWD["cwd"].endswith("inner"))
        tools_fs.cd("..")
        self.assertIn("not a directory", tools_fs.cd("plain.txt"))

    def test_dispatch_unknown_tool_and_appends_reminder(self):
        self.assertEqual(
            tools_fs.dispatch(self._call("nope", {})), "error: unknown tool nope"
        )
        result = tools_fs.dispatch(self._call("write_file", {"path": "a.txt", "content": "data"}))
        self.assertIn("wrote 4 bytes to a.txt", result)
        self.assertIn(tools_fs.TOOL_REMINDER, result)

    def test_dispatch_reports_jail_violation_as_error_string(self):
        result = tools_fs.dispatch(self._call("read_file", {"path": "/etc/passwd"}))
        self.assertIn("error:", result)
        self.assertIn("outside jail", result)


class TestSearchFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        tools_fs.JAIL_ROOT = os.path.realpath(self.tmp)
        tools_fs.CWD["cwd"] = os.path.realpath(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_finds_pattern_in_nested_file(self):
        tools_fs.mkdir("pkg")
        tools_fs.write_file("pkg/notes.txt", "hello\nTODO: fix this\nbye")
        result = tools_fs.search_files("TODO", path="pkg")
        self.assertIn("TODO: fix this", result)
        self.assertIn("notes.txt:2:", result)

    def test_no_matches_message(self):
        tools_fs.write_file("a.txt", "nothing here")
        self.assertEqual(tools_fs.search_files("zzz"), "(no matches for 'zzz')")

    def test_results_capped_with_truncation_notice(self):
        tools_fs.write_file("many.txt", "\n".join(f"hit {i}" for i in range(10)))
        result = tools_fs.search_files("hit", max_results=3)
        self.assertIn("(truncated at 3 matches", result)
        self.assertEqual(len([l for l in result.splitlines() if ":hit " in l]), 3)

    def test_skips_hidden_directories(self):
        tools_fs.mkdir(".hidden")
        tools_fs.write_file(".hidden/secret.txt", "TODO hidden")
        self.assertEqual(tools_fs.search_files("TODO"), "(no matches for 'TODO')")


class TestPolicy(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        tools_fs.JAIL_ROOT = os.path.realpath(self.tmp)
        tools_fs.CWD["cwd"] = os.path.realpath(self.tmp)
        policy.DENY.clear()
        policy.ASK.clear()
        policy.ASK.add("write_file")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        policy.DENY.clear()
        policy.ASK.clear()
        policy.ASK.add("write_file")

    def _call(self, name, args):
        return types.SimpleNamespace(
            function=types.SimpleNamespace(name=name, arguments=json.dumps(args))
        )

    def test_policy_check_defaults(self):
        self.assertEqual(policy.policy_check("write_file", {}), "ask")
        self.assertEqual(policy.policy_check("read_file", {}), "allow")
        policy.DENY.add("delete_file")
        self.assertEqual(policy.policy_check("delete_file", {}), "deny")

    def test_ask_denied_returns_denial_string(self):
        with mock.patch("builtins.input", return_value="n"):
            with mock.patch("builtins.print"):
                result = tools_fs.dispatch(self._call("write_file", {"path": "a.txt", "content": "x"}))
        self.assertIn("User denied", result)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "a.txt")))

    def test_ask_approved_executes(self):
        with mock.patch("builtins.input", return_value="y"):
            with mock.patch("builtins.print"):
                result = tools_fs.dispatch(self._call("write_file", {"path": "a.txt", "content": "x"}))
        self.assertIn("wrote 1 bytes", result)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "a.txt")))

    def test_deny_refuses_without_executing(self):
        policy.DENY.add("mkdir")
        result = tools_fs.dispatch(self._call("mkdir", {"path": "nope"}))
        self.assertIn("denied by the permission system", result)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "nope")))


class TestProjectMemory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_loads_agent_md(self):
        with open(os.path.join(self.tmp, "AGENT.md"), "w") as f:
            f.write("rule one")
        self.assertEqual(agent_main.load_project_memory(self.tmp), "rule one")

    def test_prefers_agent_md_over_claude_md_and_caps_at_4000(self):
        with open(os.path.join(self.tmp, "AGENT.md"), "w") as f:
            f.write("a" * 5000)
        with open(os.path.join(self.tmp, "CLAUDE.md"), "w") as f:
            f.write("claude rules")
        memory = agent_main.load_project_memory(self.tmp)
        self.assertEqual(len(memory), 4000)

    def test_returns_empty_when_no_memory_file(self):
        self.assertEqual(agent_main.load_project_memory(self.tmp), "")

    def test_main_injects_memory_as_first_user_message(self):
        with open(os.path.join(self.tmp, "AGENT.md"), "w") as f:
            f.write("always be brief")
        agent_main.client = mock.MagicMock()
        agent_main.client.chat.completions.create.return_value = make_reply("ok")
        inputs = iter(["hello", "exit"])
        with mock.patch("agent.main.os.getcwd", return_value=self.tmp):
            with mock.patch("builtins.input", lambda prompt="": next(inputs)):
                with mock.patch("builtins.print"):
                    agent_main.main()
        first_call_messages = agent_main.client.chat.completions.create.call_args_list[0].kwargs["messages"]
        self.assertIn({"role": "user", "content": "always be brief"}, first_call_messages)


if __name__ == "__main__":
    unittest.main()
