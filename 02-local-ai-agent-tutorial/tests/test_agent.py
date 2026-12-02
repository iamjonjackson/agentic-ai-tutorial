import sys
import types
import unittest
from unittest import mock

_fake_openai = types.ModuleType("openai")
_fake_openai.OpenAI = mock.MagicMock()
sys.modules.setdefault("openai", _fake_openai)

from agent import main as agent_main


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


if __name__ == "__main__":
    unittest.main()
