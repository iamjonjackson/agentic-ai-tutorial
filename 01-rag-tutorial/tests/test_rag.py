import contextlib
import io
import sys
import types
import unittest
from unittest import mock

_fake_openai = types.ModuleType("openai")
_fake_openai.OpenAI = mock.MagicMock()
sys.modules.setdefault("openai", _fake_openai)


class FakeCollection:
    def __init__(self):
        self.name = "docs"
        self.added = None
        self.count_value = 0
        self.get_result = {"ids": [], "documents": [], "embeddings": []}
        self.query_result = {"documents": [[]]}
        self.query = mock.MagicMock(side_effect=lambda query_embeddings, n_results: self.query_result)

    def add(self, documents, embeddings, ids):
        self.added = {"documents": documents, "embeddings": embeddings, "ids": ids}

    def count(self):
        return self.count_value

    def get(self, limit=3, include=None):
        return self.get_result


class FakeChroma:
    def __init__(self):
        self.col = FakeCollection()

    def get_or_create_collection(self, name):
        return self.col


_fake_chromadb = types.ModuleType("chromadb")
_fake_chromadb.PersistentClient = lambda path: FakeChroma()
sys.modules.setdefault("chromadb", _fake_chromadb)


class FakePage:
    def __init__(self, text):
        self._text = text

    def extract_text(self):
        return self._text


class FakePdfReader:
    pages_text = []

    def __init__(self, path):
        self.path = path
        self.pages = [FakePage(t) for t in FakePdfReader.pages_text]


_fake_pypdf = types.ModuleType("pypdf")
_fake_pypdf.PdfReader = FakePdfReader
sys.modules.setdefault("pypdf", _fake_pypdf)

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


class TestIngest(unittest.TestCase):
    def setUp(self):
        rag.col = FakeCollection()
        rag._embed = mock.MagicMock(side_effect=lambda texts: [[float(i)] for i in range(len(texts))])
        FakePdfReader.pages_text = ["alpha beta", "", "gamma delta"]

    def test_ingest_chunks_embeds_and_stores(self):
        message = rag.ingest("paper.pdf", chunk_size=1000)
        added = rag.col.added
        self.assertEqual(added["documents"], ["alpha beta", "gamma delta"])
        self.assertEqual(added["embeddings"], [[0.0], [1.0]])
        self.assertEqual(added["ids"], ["paper.pdf-0", "paper.pdf-1"])
        self.assertEqual(message, "ingested 2 chunks from paper.pdf")

    def test_ingest_respects_chunk_size(self):
        FakePdfReader.pages_text = ["aaaa\n\nbbbb\n\ncccc"]
        message = rag.ingest("paper.pdf", chunk_size=6)
        self.assertEqual(rag.col.added["documents"], ["aaaa", "bbbb", "cccc"])
        self.assertEqual(rag.col.added["ids"], ["paper.pdf-0", "paper.pdf-1", "paper.pdf-2"])
        self.assertEqual(message, "ingested 3 chunks from paper.pdf")


class TestSearch(unittest.TestCase):
    def setUp(self):
        rag.col = FakeCollection()
        rag._embed = mock.MagicMock(return_value=[[0.5, 0.5]])

    def test_search_joins_top_k_documents(self):
        rag.col.query_result = {"documents": [["chunk one", "chunk two"]]}
        result = rag.search("a question", k=2)
        rag.col.query.assert_called_once_with(query_embeddings=[[0.5, 0.5]], n_results=2)
        rag._embed.assert_called_once_with(["a question"])
        self.assertEqual(result, "chunk one\n---\nchunk two")

    def test_search_with_empty_store(self):
        rag.col.query_result = {"documents": [[]]}
        self.assertEqual(rag.search("anything"), "(no documents ingested)")

    def test_search_docs_tool_is_registered(self):
        self.assertEqual(rag.RAG_TOOL_IMPLS["search_docs"], rag.search_docs)
        self.assertEqual(rag.RAG_TOOLS[0]["function"]["name"], "search_docs")
        self.assertEqual(rag.RAG_TOOLS[0]["function"]["parameters"]["required"], ["query"])


class TestCli(unittest.TestCase):
    def test_main_ingests_pdf_with_default_chunk_size(self):
        with mock.patch.object(rag, "ingest", return_value="ingested 2 chunks from paper.pdf") as ingest:
            rag.main(["paper.pdf"])
        ingest.assert_called_once_with("paper.pdf", chunk_size=1000)

    def test_main_passes_chunk_size_and_requires_pdf(self):
        with mock.patch.object(rag, "ingest", return_value="ok") as ingest:
            rag.main(["paper.pdf", "500"])
            ingest.assert_called_once_with("paper.pdf", chunk_size=500)
        with self.assertRaises(SystemExit):
            rag.main([])


class TestCliCommands(unittest.TestCase):
    def setUp(self):
        rag.col = FakeCollection()

    def test_count_command(self):
        rag.col.count_value = 7
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rag.main(["count"])
        self.assertIn("7 chunks", buf.getvalue())
        self.assertIn("docs", buf.getvalue())

    def test_peek_command_shows_chunk_and_embedding_dim(self):
        rag.col.get_result = {
            "ids": ["paper.pdf-0"],
            "documents": ["hello world"],
            "embeddings": [[0.1] * 768],
        }
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rag.main(["peek", "1"])
        out = buf.getvalue()
        self.assertIn("paper.pdf-0", out)
        self.assertIn("embedding dim 768", out)
        self.assertIn("hello world", out)

    def test_search_command_calls_search_with_query_and_k(self):
        with mock.patch.object(rag, "search", return_value="chunk one\n---\nchunk two") as search:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rag.main(["search", "what is rag", "2"])
        search.assert_called_once_with("what is rag", k=2)
        self.assertIn("chunk one", buf.getvalue())

    def test_search_command_requires_query(self):
        with self.assertRaises(SystemExit):
            rag.main(["search"])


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
