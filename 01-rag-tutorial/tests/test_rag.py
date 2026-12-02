import sys
import types
import unittest
from unittest import mock

_fake_openai = types.ModuleType("openai")
_fake_openai.OpenAI = mock.MagicMock()
sys.modules.setdefault("openai", _fake_openai)

from agent import rag
from agent.rag import _chunk


class TestEmbed(unittest.TestCase):
    def test_embed_uses_configured_model_and_returns_vectors(self):
        reply = types.SimpleNamespace(
            data=[types.SimpleNamespace(embedding=[0.1, 0.2]), types.SimpleNamespace(embedding=[0.3, 0.4])]
        )
        rag.client = mock.MagicMock()
        rag.client.embeddings.create.return_value = reply
        result = rag._embed(["hello", "world"])
        rag.client.embeddings.create.assert_called_once_with(model=rag.EMBED_MODEL, input=["hello", "world"])
        self.assertEqual(result, [[0.1, 0.2], [0.3, 0.4]])

    def test_default_embed_model_is_nomic(self):
        self.assertEqual(rag.EMBED_MODEL, "nomic-embed-text")


class TestChunk(unittest.TestCase):
    def test_prefers_delimiter_inside_window(self):
        text = "aaaa\n\nbbbb\n\ncccc"
        chunks = _chunk(text, chunk_size=11, delimiter="\n\n")
        self.assertEqual(chunks, ["aaaa", "bbbb", "cccc"])

    def test_hard_cut_when_no_delimiter(self):
        text = "abcdefghij"
        chunks = _chunk(text, chunk_size=4, delimiter="\n\n")
        self.assertEqual(chunks, ["abcd", "efgh", "ij"])

    def test_empty_text_gives_no_chunks(self):
        self.assertEqual(_chunk("", chunk_size=10), [])
        self.assertEqual(_chunk("   \n\n  ", chunk_size=10), [])

    def test_exact_multiple_of_chunk_size(self):
        text = "x" * 8
        chunks = _chunk(text, chunk_size=4, delimiter="\n\n")
        self.assertEqual(chunks, ["xxxx", "xxxx"])


if __name__ == "__main__":
    unittest.main()
