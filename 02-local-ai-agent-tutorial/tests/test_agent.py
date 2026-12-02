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
