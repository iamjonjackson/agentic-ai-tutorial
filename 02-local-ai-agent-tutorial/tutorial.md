# Tutorial 02 — Local AI Agent

Build a local, tool-using AI agent from scratch and **see it work at every step**: a chat loop, an agent loop with structured tool calls, filesystem tools behind a path jail, grep-style search, a permission layer, and project memory — all running against a local Ollama model, no API key.

The tutorial is a sequence of **7 steps (0–6), each one a commit**. For every step: create the files exactly as shown (each code block is the complete file, ready to copy-paste), run the tests, then run the "see it work" commands and check the output matches. Stuck? Each step links to its commit so you can inspect the exact code.

## How to use this guide

- **Start clean.** Do not build inside a clone of this repo. Create a brand-new empty folder of your own and work there, e.g.:

  ```bash
  mkdir my-agent && cd my-agent
  ```

  All commands below run from that folder. (This repo on GitHub exists only so you can read this guide and use the commit links as a reference.)
- For each step: create the files, run `python -m unittest discover -s tests`, then try the "see it work" commands. Optionally `git init` in your own folder and commit after each step to mirror the reference history.

## Tutorial map

| Step | What you build | Commit |
| --- | --- | --- |
| 0 | Project scaffold + dependencies | [52b0a14](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/52b0a1482c6573d8a48a9024b6e0cf0c4b834271) |
| 1 | Multi-turn chat loop against local Ollama | [54f9990](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/54f999097660ee4b4b7921901fa9c8c6f7d9655f) |
| 2 | Agent loop with structured tool-call dispatch | [3dd86ca](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/3dd86caaf40ecaf186346565f4d94d58a431c73a) |
| 3 | Filesystem tools with a path jail | [181cd24](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/181cd24ba60b60e5fc02b6af22417cebdeff4b54) |
| 4 | Grep-style `search_files` tool with capped results | [b888ece](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/b888ece88572b604595c338e89c532f48ccb8efc) |
| 5 | Structural policy layer (deny/ask/allow) | [e7a7297](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/e7a7297658ea271d566e236268f5774b3af73bc9) |
| 6 | Project memory via `AGENT.md` | [40e14d4](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/40e14d40574e92e02fe531571ae6a7251cdd433f) |

## Setup (do this once, before step 0)

> **Already did tutorial 01 (RAG)?** You already have Ollama installed and running and a model pulled — skip straight to step 1 of this setup: just pull the small chat model with `ollama pull qwen2.5:0.5b` and continue at step 0 below.

1. **Python 3.10+** — check with `python3 --version`.
2. **Install Ollama** from [ollama.com](https://ollama.com) (macOS / Windows / Linux). Ollama runs the model locally — no API key needed.
3. **Start Ollama and pull the chat model** (tiny, runs on a laptop):

   ```bash
   ollama serve              # or just open the Ollama app; it runs in the background
   ollama pull qwen2.5:0.5b
   ```

4. **Verify Ollama is up and the model is available** (both talk only to your local machine):

   ```bash
   ollama list
   python -c "import json, urllib.request; print([m['name'] for m in json.load(urllib.request.urlopen('http://localhost:11434/api/tags'))['models']])"
   ```

   Both should show `qwen2.5:0.5b`.

Note: the unit tests stub the model client, so `python -m unittest discover -s tests` always runs. The "see it work" commands from step 1 onward need Ollama running.

---

## Step 0 — Scaffold ([52b0a14](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/52b0a1482c6573d8a48a9024b6e0cf0c4b834271))

**Goal:** a project folder with the one Python dependency (`openai`, used to talk to Ollama's OpenAI-compatible endpoint).

`requirements.txt`:

```text
openai
```

**See it work:**

```bash
pip install -r requirements.txt
python -c "import openai; print('deps ok')"
```

Expected: `deps ok`.

---

## Step 1 — Multi-turn chat loop ([54f9990](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/54f999097660ee4b4b7921901fa9c8c6f7d9655f))

**Goal:** a plain multi-turn chat loop against the local model — the outer conversation loop every agent wraps. The whole message list stays in memory, so the model remembers earlier turns.

`agent/__init__.py` — an empty file:

```bash
mkdir -p agent tests && touch agent/__init__.py
```

`agent/main.py`:

```python
import os

from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
)

MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")

SYSTEM_MESSAGE = "You are a terminal assistant. Be concise."


def chat_once(messages):
    reply = client.chat.completions.create(model=MODEL, messages=messages)
    message = reply.choices[0].message
    messages.append(message)
    return message


def main():
    messages = [{"role": "system", "content": SYSTEM_MESSAGE}]
    while True:
        user_input = input("> ")
        if user_input.strip().lower() in ("exit", "quit"):
            break
        messages.append({"role": "user", "content": user_input})
        reply = chat_once(messages)
        print(reply.content)


if __name__ == "__main__":
    main()
```

`tests/test_agent.py`:

```python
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

    def test_chat_once_uses_model_and_appends_reply(self):
        agent_main.client.chat.completions.create.return_value = make_reply("hi there")
        messages = [{"role": "system", "content": "s"}]
        reply = agent_main.chat_once(messages)
        agent_main.client.chat.completions.create.assert_called_once_with(
            model=agent_main.MODEL, messages=messages
        )
        self.assertEqual(reply.content, "hi there")
        self.assertEqual(messages[-1].content, "hi there")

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


if __name__ == "__main__":
    unittest.main()
```

**Run the tests:**

```bash
python -m unittest discover -s tests
```

Expected: `Ran 2 tests ... OK`.

**See it work** (Ollama running):

```bash
python -m agent.main
```

Then hold a two-turn conversation — type `my name is Ada`, then `what is my name?` — the agent must answer from memory of the earlier turn. Type `exit` to quit.

---

## Step 2 — Agent loop with structured tool calls ([3dd86ca](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/3dd86caaf40ecaf186346565f4d94d58a431c73a))

**Goal:** wrap the model call in `run_agent(messages, max_turns=25)`: the model may emit structured tool calls (name + JSON args — never shell strings), the harness dispatches them and feeds results back as tool messages, and the loop ends when the model answers in plain text. `dispatch` is still a stub.

Replace `agent/main.py` with:

```python
import os

from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
)

MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")

SYSTEM_MESSAGE = "You are a terminal assistant. Be concise."

TOOLS = []


def dispatch(call):
    return f"error: unknown tool {call.function.name}"


def run_agent(messages, max_turns=25):
    for _ in range(max_turns):
        reply = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        message = reply.choices[0].message
        messages.append(message)
        if not message.tool_calls:
            print(message.content)
            return message
        for call in message.tool_calls:
            result = dispatch(call)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    print("(max turns reached)")


def main():
    messages = [{"role": "system", "content": SYSTEM_MESSAGE}]
    while True:
        user_input = input("> ")
        if user_input.strip().lower() in ("exit", "quit"):
            break
        messages.append({"role": "user", "content": user_input})
        run_agent(messages)


if __name__ == "__main__":
    main()
```

Replace `tests/test_agent.py` with:

```python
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
```

**Run the tests:**

```bash
python -m unittest discover -s tests
```

Expected: `Ran 4 tests ... OK` (plain answer, stub dispatch, max-turns cap).

**See it work:** `python -m agent.main`, ask any plain question — with no tools registered the loop exits after one model call.

---

## Step 3 — Filesystem tools with a path jail ([181cd24](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/181cd24ba60b60e5fc02b6af22417cebdeff4b54))

**Goal:** real structured tools — `list_dir`, `read_file` (8000-byte cap with `offset`), `write_file`, `cd`, `mkdir` — every path resolved and **jailed** under the directory the agent started in. `dispatch` executes tools, returns errors as tool-result strings (never raises), and appends a per-result reminder.

Create `agent/tools_fs.py`:

```python
import json
import os

JAIL_ROOT = os.path.realpath(os.getcwd())

CWD = {"cwd": os.getcwd()}

TOOL_REMINDER = (
    "Reminder: only perform the requested task. Never delete files. "
    "Ask the user if uncertain."
)


def _resolve(path=None):
    base = CWD["cwd"]
    if path is None or path == "":
        resolved = os.path.realpath(base)
    else:
        resolved = os.path.realpath(os.path.join(base, path))
    if not (resolved == JAIL_ROOT or resolved.startswith(JAIL_ROOT + os.sep)):
        raise PermissionError(f"path outside jail: {path}")
    return resolved


def list_dir(path=None):
    entries = sorted(os.listdir(_resolve(path)))
    if not entries:
        return "(empty directory)"
    return "\n".join(entries)


def read_file(path, offset=0, max_bytes=8000):
    with open(_resolve(path), "rb") as f:
        f.seek(offset)
        data = f.read(max_bytes + 1)
    truncated = len(data) > max_bytes
    text = data[:max_bytes].decode(errors="replace")
    if truncated:
        text += f"\n(truncated at {max_bytes} bytes; re-read with offset={offset + max_bytes} for more)"
    return text


def write_file(path, content):
    resolved = _resolve(path)
    os.makedirs(os.path.dirname(resolved), exist_ok=True)
    with open(resolved, "w") as f:
        f.write(content)
    return f"wrote {len(content)} bytes to {path}"


def cd(path):
    resolved = _resolve(path)
    if not os.path.isdir(resolved):
        return f"error: not a directory: {path}"
    CWD["cwd"] = resolved
    return f"cwd is now {resolved}"


def mkdir(path):
    os.makedirs(_resolve(path), exist_ok=True)
    return f"created directory {path}"


TOOL_IMPLS = {
    "list_dir": list_dir,
    "read_file": read_file,
    "write_file": write_file,
    "cd": cd,
    "mkdir": mkdir,
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "List the entries of a directory (default: the current working directory).",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Directory path relative to the working directory. Optional.",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file's contents, capped at 8000 bytes; use offset to continue reading.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to the working directory."},
                    "offset": {
                        "type": "integer",
                        "description": "Byte offset to start reading from. Default 0.",
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write text content to a file, creating parent directories as needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to the working directory."},
                    "content": {"type": "string", "description": "Full text content to write."},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cd",
            "description": "Change the agent's working directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory to move to."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mkdir",
            "description": "Create a directory (and parents), like mkdir -p.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory to create."},
                },
                "required": ["path"],
            },
        },
    },
]


def dispatch(call):
    name = call.function.name
    impl = TOOL_IMPLS.get(name)
    if impl is None:
        return f"error: unknown tool {name}"
    try:
        args = json.loads(call.function.arguments or "{}")
    except json.JSONDecodeError as e:
        return f"error: invalid tool arguments: {e}"
    try:
        result = impl(**args)
    except PermissionError as e:
        return f"error: {e}"
    except Exception as e:
        return f"error: {type(e).__name__}: {e}"
    return f"{result}\n\n{TOOL_REMINDER}"
```

Replace `agent/main.py` with:

```python
import os

from openai import OpenAI

from agent import tools_fs

client = OpenAI(
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
)

MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")

SYSTEM_MESSAGE = "You are a terminal assistant. Be concise."

TOOLS = tools_fs.TOOLS

dispatch = tools_fs.dispatch


def run_agent(messages, max_turns=25):
    for _ in range(max_turns):
        reply = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        message = reply.choices[0].message
        messages.append(message)
        if not message.tool_calls:
            print(message.content)
            return message
        for call in message.tool_calls:
            result = dispatch(call)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    print("(max turns reached)")


def main():
    messages = [{"role": "system", "content": SYSTEM_MESSAGE}]
    while True:
        user_input = input("> ")
        if user_input.strip().lower() in ("exit", "quit"):
            break
        messages.append({"role": "user", "content": user_input})
        run_agent(messages)


if __name__ == "__main__":
    main()
```

Replace `tests/test_agent.py` with:

```python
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
from agent import tools_fs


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

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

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


if __name__ == "__main__":
    unittest.main()
```

**Run the tests:**

```bash
python -m unittest discover -s tests
```

Expected: `Ran 10 tests ... OK`.

**See it work:**

```bash
python -m agent.main
```

Ask: `list the files here` → `create a folder called test-dir and put hello.txt in it saying hi` → `what does test-dir/hello.txt say?` Then ask it to read `/etc/passwd` — the jail must refuse with a `path outside jail` tool result, and the agent should react to that.

---

## Step 4 — Grep-style search ([b888ece](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/b888ece88572b604595c338e89c532f48ccb8efc))

**Goal:** a `search_files(pattern, path, max_results)` tool: recursive regex search returning `path:line:text` matches, capped, with a truncation notice telling the model to narrow and re-search. Hidden directories and unreadable files are skipped.

Replace `agent/tools_fs.py` with:

```python
import json
import os
import re

JAIL_ROOT = os.path.realpath(os.getcwd())

CWD = {"cwd": os.getcwd()}

TOOL_REMINDER = (
    "Reminder: only perform the requested task. Never delete files. "
    "Ask the user if uncertain."
)


def _resolve(path=None):
    base = CWD["cwd"]
    if path is None or path == "":
        resolved = os.path.realpath(base)
    else:
        resolved = os.path.realpath(os.path.join(base, path))
    if not (resolved == JAIL_ROOT or resolved.startswith(JAIL_ROOT + os.sep)):
        raise PermissionError(f"path outside jail: {path}")
    return resolved


def list_dir(path=None):
    entries = sorted(os.listdir(_resolve(path)))
    if not entries:
        return "(empty directory)"
    return "\n".join(entries)


def read_file(path, offset=0, max_bytes=8000):
    with open(_resolve(path), "rb") as f:
        f.seek(offset)
        data = f.read(max_bytes + 1)
    truncated = len(data) > max_bytes
    text = data[:max_bytes].decode(errors="replace")
    if truncated:
        text += f"\n(truncated at {max_bytes} bytes; re-read with offset={offset + max_bytes} for more)"
    return text


def write_file(path, content):
    resolved = _resolve(path)
    os.makedirs(os.path.dirname(resolved), exist_ok=True)
    with open(resolved, "w") as f:
        f.write(content)
    return f"wrote {len(content)} bytes to {path}"


def cd(path):
    resolved = _resolve(path)
    if not os.path.isdir(resolved):
        return f"error: not a directory: {path}"
    CWD["cwd"] = resolved
    return f"cwd is now {resolved}"


def mkdir(path):
    os.makedirs(_resolve(path), exist_ok=True)
    return f"created directory {path}"


def search_files(pattern, path=None, max_results=50):
    root = _resolve(path)
    regex = re.compile(pattern)
    matches = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            try:
                with open(filepath, errors="ignore") as f:
                    for lineno, line in enumerate(f, 1):
                        if regex.search(line):
                            entry = f"{filepath}:{lineno}:{line.strip()[:200]}"
                            matches.append(entry)
                            if len(matches) >= max_results:
                                matches.append(
                                    f"(truncated at {max_results} matches — "
                                    "narrow the pattern or path and search again)"
                                )
                                return "\n".join(matches)
            except (OSError, UnicodeDecodeError):
                continue
    if not matches:
        return f"(no matches for '{pattern}')"
    return "\n".join(matches)


TOOL_IMPLS = {
    "list_dir": list_dir,
    "read_file": read_file,
    "write_file": write_file,
    "cd": cd,
    "mkdir": mkdir,
    "search_files": search_files,
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "List the entries of a directory (default: the current working directory).",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Directory path relative to the working directory. Optional.",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file's contents, capped at 8000 bytes; use offset to continue reading.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to the working directory."},
                    "offset": {
                        "type": "integer",
                        "description": "Byte offset to start reading from. Default 0.",
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write text content to a file, creating parent directories as needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to the working directory."},
                    "content": {"type": "string", "description": "Full text content to write."},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cd",
            "description": "Change the agent's working directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory to move to."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mkdir",
            "description": "Create a directory (and parents), like mkdir -p.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory to create."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search file contents recursively under the working directory (or path) for a regex pattern. Returns matching lines as path:line:text. Results are capped; if truncated, narrow the pattern or path and search again.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Regex pattern to match against each line."},
                    "path": {"type": "string", "description": "Directory to search under. Defaults to the working directory."},
                    "max_results": {"type": "integer", "description": "Maximum number of matching lines to return. Default 50."},
                },
                "required": ["pattern"],
            },
        },
    },
]


def dispatch(call):
    name = call.function.name
    impl = TOOL_IMPLS.get(name)
    if impl is None:
        return f"error: unknown tool {name}"
    try:
        args = json.loads(call.function.arguments or "{}")
    except json.JSONDecodeError as e:
        return f"error: invalid tool arguments: {e}"
    try:
        result = impl(**args)
    except PermissionError as e:
        return f"error: {e}"
    except Exception as e:
        return f"error: {type(e).__name__}: {e}"
    return f"{result}\n\n{TOOL_REMINDER}"
```

Replace `tests/test_agent.py` with:

```python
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
from agent import tools_fs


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

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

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


if __name__ == "__main__":
    unittest.main()
```

**Run the tests:**

```bash
python -m unittest discover -s tests
```

Expected: `Ran 14 tests ... OK`.

**See it work:** put a file containing the word `TODO` in a subfolder, then ask the agent `where in this project is the word TODO mentioned?` — watch it search, pick a hit, and read the file.

---

## Step 5 — Permission layer ([e7a7297](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/e7a7297658ea271d566e236268f5774b3af73bc9))

**Goal:** guardrails as a **structural** layer between the model and execution — never prompt text. `policy_check(name, args)` returns `allow`/`ask`/`deny` from DENY/ASK sets; `dispatch` enforces it before executing. `write_file` asks by default.

Create `agent/policy.py`:

```python
DENY = set()

ASK = {"write_file"}


def policy_check(name, args):
    if name in DENY:
        return "deny"
    if name in ASK:
        return "ask"
    return "allow"
```

Replace `agent/tools_fs.py` with:

```python
import json
import os
import re

from agent import policy

JAIL_ROOT = os.path.realpath(os.getcwd())

CWD = {"cwd": os.getcwd()}

TOOL_REMINDER = (
    "Reminder: only perform the requested task. Never delete files. "
    "Ask the user if uncertain."
)


def _resolve(path=None):
    base = CWD["cwd"]
    if path is None or path == "":
        resolved = os.path.realpath(base)
    else:
        resolved = os.path.realpath(os.path.join(base, path))
    if not (resolved == JAIL_ROOT or resolved.startswith(JAIL_ROOT + os.sep)):
        raise PermissionError(f"path outside jail: {path}")
    return resolved


def list_dir(path=None):
    entries = sorted(os.listdir(_resolve(path)))
    if not entries:
        return "(empty directory)"
    return "\n".join(entries)


def read_file(path, offset=0, max_bytes=8000):
    with open(_resolve(path), "rb") as f:
        f.seek(offset)
        data = f.read(max_bytes + 1)
    truncated = len(data) > max_bytes
    text = data[:max_bytes].decode(errors="replace")
    if truncated:
        text += f"\n(truncated at {max_bytes} bytes; re-read with offset={offset + max_bytes} for more)"
    return text


def write_file(path, content):
    resolved = _resolve(path)
    os.makedirs(os.path.dirname(resolved), exist_ok=True)
    with open(resolved, "w") as f:
        f.write(content)
    return f"wrote {len(content)} bytes to {path}"


def cd(path):
    resolved = _resolve(path)
    if not os.path.isdir(resolved):
        return f"error: not a directory: {path}"
    CWD["cwd"] = resolved
    return f"cwd is now {resolved}"


def mkdir(path):
    os.makedirs(_resolve(path), exist_ok=True)
    return f"created directory {path}"


def search_files(pattern, path=None, max_results=50):
    root = _resolve(path)
    regex = re.compile(pattern)
    matches = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            try:
                with open(filepath, errors="ignore") as f:
                    for lineno, line in enumerate(f, 1):
                        if regex.search(line):
                            entry = f"{filepath}:{lineno}:{line.strip()[:200]}"
                            matches.append(entry)
                            if len(matches) >= max_results:
                                matches.append(
                                    f"(truncated at {max_results} matches — "
                                    "narrow the pattern or path and search again)"
                                )
                                return "\n".join(matches)
            except (OSError, UnicodeDecodeError):
                continue
    if not matches:
        return f"(no matches for '{pattern}')"
    return "\n".join(matches)


TOOL_IMPLS = {
    "list_dir": list_dir,
    "read_file": read_file,
    "write_file": write_file,
    "cd": cd,
    "mkdir": mkdir,
    "search_files": search_files,
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "List the entries of a directory (default: the current working directory).",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Directory path relative to the working directory. Optional.",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file's contents, capped at 8000 bytes; use offset to continue reading.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to the working directory."},
                    "offset": {
                        "type": "integer",
                        "description": "Byte offset to start reading from. Default 0.",
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write text content to a file, creating parent directories as needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path relative to the working directory."},
                    "content": {"type": "string", "description": "Full text content to write."},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cd",
            "description": "Change the agent's working directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory to move to."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mkdir",
            "description": "Create a directory (and parents), like mkdir -p.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory to create."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search file contents recursively under the working directory (or path) for a regex pattern. Returns matching lines as path:line:text. Results are capped; if truncated, narrow the pattern or path and search again.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Regex pattern to match against each line."},
                    "path": {"type": "string", "description": "Directory to search under. Defaults to the working directory."},
                    "max_results": {"type": "integer", "description": "Maximum number of matching lines to return. Default 50."},
                },
                "required": ["pattern"],
            },
        },
    },
]


def dispatch(call):
    name = call.function.name
    impl = TOOL_IMPLS.get(name)
    if impl is None:
        return f"error: unknown tool {name}"
    try:
        args = json.loads(call.function.arguments or "{}")
    except json.JSONDecodeError as e:
        return f"error: invalid tool arguments: {e}"
    decision = policy.policy_check(name, args)
    if decision == "deny":
        return (
            f"The tool call {name} was denied by the permission system. "
            "Choose another approach or ask the user."
        )
    if decision == "ask":
        print(f"[approval] {name}({args}) — allow? [y/N]", flush=True)
        if input().strip().lower() != "y":
            return "User denied this tool call. Ask them why if unclear."
    try:
        result = impl(**args)
    except PermissionError as e:
        return f"error: {e}"
    except Exception as e:
        return f"error: {type(e).__name__}: {e}"
    return f"{result}\n\n{TOOL_REMINDER}"
```

Replace `tests/test_agent.py` with:

```python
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


if __name__ == "__main__":
    unittest.main()
```

**Run the tests:**

```bash
python -m unittest discover -s tests
```

Expected: `Ran 18 tests ... OK`.

**See it work:** ask the agent `write a file called notes.md with anything` — the `[approval] write_file(...) — allow? [y/N]` prompt must appear. Answer `n` and confirm the agent is told the call was denied; answer `y` on a retry and the file is written.

---

## Step 6 — Project memory ([40e14d4](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/40e14d40574e92e02fe531571ae6a7251cdd433f))

**Goal:** an `AGENT.md` file in the working directory, loaded once at session start and injected as the first user message — the CLAUDE.md/AGENTS.md pattern of per-project memory the user writes.

Create `AGENT.md`:

```text
# Project memory

Always reply in one sentence. Prefer mkdir -p semantics. Never delete files.
```

Replace `agent/main.py` with:

```python
import os

from openai import OpenAI

from agent import tools_fs

client = OpenAI(
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
)

MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")

SYSTEM_MESSAGE = "You are a terminal assistant. Be concise."

TOOLS = tools_fs.TOOLS

dispatch = tools_fs.dispatch


def run_agent(messages, max_turns=25):
    for _ in range(max_turns):
        reply = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        message = reply.choices[0].message
        messages.append(message)
        if not message.tool_calls:
            print(message.content)
            return message
        for call in message.tool_calls:
            result = dispatch(call)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    print("(max turns reached)")


def load_project_memory(cwd):
    for name in ("AGENT.md", "CLAUDE.md"):
        path = os.path.join(cwd, name)
        if os.path.isfile(path):
            with open(path) as f:
                return f.read(4000)
    return ""


def main():
    messages = [{"role": "system", "content": SYSTEM_MESSAGE}]
    memory = load_project_memory(os.getcwd())
    if memory:
        messages.append({"role": "user", "content": memory})
    while True:
        user_input = input("> ")
        if user_input.strip().lower() in ("exit", "quit"):
            break
        messages.append({"role": "user", "content": user_input})
        run_agent(messages)


if __name__ == "__main__":
    main()
```

Replace `tests/test_agent.py` with:

```python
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
```

**Run the tests:**

```bash
python -m unittest discover -s tests
```

Expected: `Ran 22 tests ... OK`.

**See it work:** `python -m agent.main` — with the sample `AGENT.md` present, every answer should be one sentence. Delete `AGENT.md` and confirm the behaviour reverts.

---

## Wrap-up

You now have a local agent with tools, a sandbox-ish path jail, human approval for writes, and project memory. Natural next steps (later tutorials): wire in the RAG `search_docs` tool from tutorial 01, add more tools, streaming, and evaluation.

## Production parallels

- The outer loop + inner tool-dispatch loop mirrors Claude Code / Codex CLI; `max_turns` mirrors their loop limits.
- Structured tool calls (name + JSON schema) are the mechanism in all production agent harnesses.
- The path jail stands in for OS-level sandboxing (seatbelt/landlock); the policy layer stands in for permission systems that route every tool call through checks before dispatch.
- Real simplifications: no streaming, no parallel tool calls, no context compaction, single AGENT.md loaded eagerly.
