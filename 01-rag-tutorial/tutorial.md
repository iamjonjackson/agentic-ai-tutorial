# Tutorial 01 — Retrieval-Augmented Generation (RAG)

Build RAG from scratch and **see it work at every step**: ingest a PDF, split it into chunks, generate real embeddings with a local model, store them in a vector database, and retrieve relevant passages with semantic search.

## How to use this guide

- **Start clean.** Do not build inside a clone of this repo. Create a brand-new empty folder of your own and work there, e.g.:

  ```bash
  mkdir my-rag && cd my-rag
  ```

  All commands below run from that folder. (This repo on GitHub exists only so you can read this guide and use the commit links as a reference.)
- The tutorial is a sequence of **6 steps, each one a commit on `main`**. For every step: create the files exactly as shown (each code block is the complete file, ready to copy-paste), run the tests, then run the "see it work" commands and check the output matches.
- Stuck? Each step links to its commit on `main` — open it to compare against your code or grab the exact file. Optionally, `git init` in your own folder and commit after each step to mirror the reference history.

## Tutorial map

| Step | What you build | Commit |
| --- | --- | --- |
| 1 | Project scaffold + delimiter-aware chunking | [c2f36c7](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/c2f36c72ca3854c83053e2e7f66168e73ae6d4e3) |
| 2 | Ollama embedding client (real embeddings) | [e86efcd](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/e86efcde944c63dc82e16d5ee1f116d0af52a7ed) |
| 3 | Ingest a PDF into ChromaDB (embeddings generated and stored) | [ce07665](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/dc438d6e4ad2d82955e1542b2e7e7d35ef71d52f) |
| 4 | Semantic search + `search_docs` tool registration | [5d8eaed](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/d7e1301058360a09feab8d903491f42a223569ed) |
| 5 | CLI entrypoint for ingestion | [c8f7135](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/d8c26caa2d560fb54a73a1774e2a4a0888aa541c) |
| 6 | CLI commands to inspect and query the store (`count`, `peek`, `search`) | [f5b1eea](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/c10f88fbc78b37394b63c09fa4da4f05564012de) |

## Setup (do this once, before step 1)

1. **Install python3 3.10+** if you don't have it yet — download it from [python.org/downloads](https://www.python.org/downloads/) — then check with `python3 --version`.
2. **Install Ollama** from [ollama.com](https://ollama.com) (macOS / Windows / Linux). Ollama runs the embedding model locally — no API key needed.
3. **Start Ollama and pull the embedding model:**

   ```bash
   ollama serve          # or just open the Ollama app; it runs in the background
   ollama pull nomic-embed-text
   ```

4. **Verify Ollama is up and the model is available** (both talk only to your local machine):

   ```bash
   ollama list
   python3 -c "import json, urllib.request; print([m['name'] for m in json.load(urllib.request.urlopen('http://localhost:11434/api/tags'))['models']])"
   ```

   Both should show `nomic-embed-text`.

Note: the unit tests stub out Ollama, ChromaDB, and pypdf, so `python3 -m unittest discover -s tests` always runs. The "see it work" commands from step 2 onward need Ollama running.

---

## Step 1 — Scaffold and chunking ([c2f36c7](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/c2f36c72ca3854c83053e2e7f66168e73ae6d4e3))

**Goal:** a package skeleton plus `_chunk`, which splits text into `chunk_size` windows, preferring to cut at the last `delimiter` (a blank line) inside each window instead of mid-sentence.

Create these files:

`requirements.txt`:

```text
openai
pypdf
chromadb
```

Install the dependencies right after creating it. First create a local virtual environment so the packages are installed inside your project folder (`.venv/`) instead of your global Python:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # macOS/Linux — Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

   All later `python3` and `pip` commands assume this environment is activated. **Tip:** if `pip` is not recognised, run `python3 -m pip install -r requirements.txt` instead — it invokes pip through python3 directly, so it works even when the `pip` command is not on your PATH.

`agent/__init__.py` — an empty file:

```bash
mkdir -p agent tests && touch agent/__init__.py
```

`agent/rag.py` — defines `_chunk`, which splits text into windows of `chunk_size` characters (default 1000), cutting at the last blank line (`delimiter`, default `"\n\n"`) inside each window when possible so chunks break at paragraph boundaries instead of mid-sentence:

```python
def _chunk(text, chunk_size=1000, delimiter="\n\n"):
    chunks = []
    start = 0
    while start < len(text):
        window = text[start : start + chunk_size]
        cut = window.rfind(delimiter)
        if cut > 0 and cut < len(window):
            end = start + cut + len(delimiter)
        else:
            end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
    return chunks
```

`tests/test_rag.py` — automated checks for `_chunk` that run with `python3 -m unittest discover -s tests` (no Ollama or network needed), so you can verify the chunking logic is correct before building on it:

```python
import unittest

from agent.rag import _chunk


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
```

**Run the tests:**

```bash
python3 -m unittest discover -s tests
```

Expected: `Ran 4 tests ... OK`.

**See it work** — chunk a small text and watch it split at the blank lines:

```bash
python3 -c "from agent.rag import _chunk; print(_chunk('aaaa\n\nbbbb\n\ncccc', chunk_size=11))"
```

Expected: `['aaaa', 'bbbb', 'cccc']`.

**If using git:** commit your changes so far (`git add -A && git commit -m "step 1"`).

---

## Step 2 — Generate real embeddings with Ollama ([e86efcd](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/e86efcde944c63dc82e16d5ee1f116d0af52a7ed))

**Goal:** an OpenAI-compatible client pointed at local Ollama and `_embed(texts)`, which turns texts into embedding vectors. The model is configurable via `OLLAMA_EMBED_MODEL` (default `nomic-embed-text`) — the same model must be used at ingest and query time, or retrieval returns garbage.

Replace `agent/rag.py` with (new: an Ollama-backed `_embed` that turns texts into real 768-dimensional embedding vectors — the chunking code is unchanged):

```python
import os

from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
)

EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")


def _embed(texts):
    reply = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in reply.data]


def _chunk(text, chunk_size=1000, delimiter="\n\n"):
    chunks = []
    start = 0
    while start < len(text):
        window = text[start : start + chunk_size]
        cut = window.rfind(delimiter)
        if cut > 0 and cut < len(window):
            end = start + cut + len(delimiter)
        else:
            end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
    return chunks
```

Replace `tests/test_rag.py` with (new: a `TestEmbed` class that stubs the Ollama client, so the embedding tests still run without Ollama):

```python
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
```

**Run the tests:**

```bash
python3 -m unittest discover -s tests
```

Expected: `Ran 6 tests ... OK`.

**See it work** — generate an actual embedding (Ollama must be running) and inspect the vector:

```bash
python3 -c "from agent.rag import _embed; v = _embed(['RAG grounds answers in documents'])[0]; print('dim:', len(v)); print([round(x, 4) for x in v[:5]])"
```

Expected: `dim: 768` followed by 5 floats (e.g. `[0.0123, -0.0456, ...]`) — a real 768-dimensional vector from `nomic-embed-text`.

**If using git:** commit your changes so far (`git add -A && git commit -m "step 2"`).

---

## Step 3 — Ingest a PDF: generate and store embeddings ([ce07665](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/dc438d6e4ad2d82955e1542b2e7e7d35ef71d52f))

**Goal:** a persistent ChromaDB collection (stored under `.rag/`) and `ingest(pdf_path)`, which extracts PDF text with pypdf, chunks it, embeds every chunk in one batch, and stores chunks + embeddings + stable ids. This step ships `data/sample.pdf`, a 5-paragraph sample document.

Replace `agent/rag.py` with (new: `ingest(pdf_path)`, which extracts PDF text with pypdf, chunks it, embeds every chunk in one batch, and stores chunks + embeddings + stable ids in a persistent ChromaDB collection under `.rag/`, plus a hard-coded `if __name__ == "__main__":` block that ingests `data/sample.pdf` when you run `python3 -m agent.rag`):

```python
import os

import chromadb
from openai import OpenAI
from pypdf import PdfReader

client = OpenAI(
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
)

EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")

chroma = chromadb.PersistentClient(path=".rag")
col = chroma.get_or_create_collection("docs")


def _embed(texts):
    reply = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in reply.data]


def _chunk(text, chunk_size=1000, delimiter="\n\n"):
    chunks = []
    start = 0
    while start < len(text):
        window = text[start : start + chunk_size]
        cut = window.rfind(delimiter)
        if cut > 0 and cut < len(window):
            end = start + cut + len(delimiter)
        else:
            end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
    return chunks


def ingest(pdf_path, chunk_size=1000, delimiter="\n\n"):
    reader = PdfReader(pdf_path)
    text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
    chunks = _chunk(text, chunk_size, delimiter)
    embeddings = _embed(chunks)
    ids = [f"{pdf_path}-{i}" for i in range(len(chunks))]
    col.add(documents=chunks, embeddings=embeddings, ids=ids)
    return f"ingested {len(chunks)} chunks from {pdf_path}"


if __name__ == "__main__":
    print(ingest("data/sample.pdf", chunk_size=400))
```

Replace `tests/test_rag.py` with (new: a `TestIngest` class; fake `chromadb`/`pypdf` modules are injected before import and `_embed` is stubbed, so ingestion is tested without a real PDF, database, or Ollama):

```python
import sys
import types
import unittest
from unittest import mock

_fake_openai = types.ModuleType("openai")
_fake_openai.OpenAI = mock.MagicMock()
sys.modules.setdefault("openai", _fake_openai)


class FakeCollection:
    def __init__(self):
        self.added = None
        self.query_result = {"documents": [[]]}

    def add(self, documents, embeddings, ids):
        self.added = {"documents": documents, "embeddings": embeddings, "ids": ids}

    def query(self, query_embeddings, n_results):
        return self.query_result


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
```

**Run the tests:**

```bash
python3 -m unittest discover -s tests
```

Expected: `Ran 8 tests ... OK`.

**See it work** — ingest the sample PDF. This generates a real embedding for every chunk and stores them. First put the sample PDF in your project — [download `data/sample.pdf`](https://github.com/iamjonjackson/agentic-ai-tutorial/blob/main/01-rag-tutorial/data/sample.pdf) from the reference repo, or use any PDF of your own:

```bash
mkdir -p data
curl -L -o data/sample.pdf https://raw.githubusercontent.com/iamjonjackson/agentic-ai-tutorial/main/01-rag-tutorial/data/sample.pdf
```

Then ingest (no arguments needed — the sample PDF is hard-coded in the `__main__` block):

```bash
python3 -m agent.rag
```

Expected: `ingested 5 chunks from data/sample.pdf` (one chunk per paragraph). The `.rag/` directory now exists on disk — that is the persisted vector store.

**Verify the embeddings were really stored:**

```bash
python3 -c "from agent.rag import col; print('chunks stored:', col.count()); r = col.get(limit=1, include=['documents', 'embeddings']); print('embedding dim:', len(r['embeddings'][0])); print(r['documents'][0][:80])"
```

Expected: `chunks stored: 5`, then `embedding dim: 768`, then the start of the first paragraph.

**If using git:** commit your changes so far (`git add -A && git commit -m "step 3"`).

---

## Step 4 — Semantic search and the `search_docs` tool ([5d8eaed](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/d7e1301058360a09feab8d903491f42a223569ed))

**Goal:** `search(query, k=3)` — embed the query, run a nearest-neighbor query against the collection, and join the top-k passages. Also register `search_docs` in `RAG_TOOLS`/`RAG_TOOL_IMPLS` so an agent loop can later call retrieval as just another tool.

Replace `agent/rag.py` with (new: `search(query, k)`, which embeds the query, fetches the k nearest chunks from the collection, and joins them — plus `search_docs` registered in `RAG_TOOLS`/`RAG_TOOL_IMPLS`):

```python
import os

import chromadb
from openai import OpenAI
from pypdf import PdfReader

client = OpenAI(
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
)

EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")

chroma = chromadb.PersistentClient(path=".rag")
col = chroma.get_or_create_collection("docs")


def _embed(texts):
    reply = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in reply.data]


def _chunk(text, chunk_size=1000, delimiter="\n\n"):
    chunks = []
    start = 0
    while start < len(text):
        window = text[start : start + chunk_size]
        cut = window.rfind(delimiter)
        if cut > 0 and cut < len(window):
            end = start + cut + len(delimiter)
        else:
            end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
    return chunks


def ingest(pdf_path, chunk_size=1000, delimiter="\n\n"):
    reader = PdfReader(pdf_path)
    text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
    chunks = _chunk(text, chunk_size, delimiter)
    embeddings = _embed(chunks)
    ids = [f"{pdf_path}-{i}" for i in range(len(chunks))]
    col.add(documents=chunks, embeddings=embeddings, ids=ids)
    return f"ingested {len(chunks)} chunks from {pdf_path}"


def search(query, k=3):
    query_embedding = _embed([query])[0]
    result = col.query(query_embeddings=[query_embedding], n_results=k)
    docs = result["documents"][0]
    if not docs:
        return "(no documents ingested)"
    return "\n---\n".join(docs)


def search_docs(query):
    return search(query)


RAG_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_docs",
            "description": "Search the ingested PDF documents for relevant passages.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "What to look for in the documents.",
                    },
                },
                "required": ["query"],
            },
        },
    },
]

RAG_TOOL_IMPLS = {
    "search_docs": search_docs,
}
```

Replace `tests/test_rag.py` with (new: a `TestSearch` class that verifies search joins the top-k chunks and that `search_docs` is registered as a tool):

```python
import sys
import types
import unittest
from unittest import mock

_fake_openai = types.ModuleType("openai")
_fake_openai.OpenAI = mock.MagicMock()
sys.modules.setdefault("openai", _fake_openai)


class FakeCollection:
    def __init__(self):
        self.added = None
        self.query_result = {"documents": [[]]}
        self.query = mock.MagicMock(side_effect=lambda query_embeddings, n_results: self.query_result)

    def add(self, documents, embeddings, ids):
        self.added = {"documents": documents, "embeddings": embeddings, "ids": ids}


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
```

**Run the tests:**

```bash
python3 -m unittest discover -s tests
```

Expected: `Ran 11 tests ... OK`.

**See it work** — ask a question whose answer is in the ingested PDF (from step 3):

```bash
python3 -c "from agent.rag import search_docs; print(search_docs('how many dimensions does nomic-embed-text produce?'))"
```

Expected: the top passages, led by the paragraph beginning "Embeddings are dense vector representations of text..." which states the 768-dimensional detail.

**If using git:** commit your changes so far (`git add -A && git commit -m "step 4"`).

---

## Step 5 — CLI entrypoint for ingestion ([c8f7135](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/d8c26caa2d560fb54a73a1774e2a4a0888aa541c))

**Goal:** ingest any PDF from the command line without editing code — step 3 hard-coded the sample PDF, here a `main()` parses `<pdf> [chunk_size]` arguments and is covered by tests.

Replace `agent/rag.py` with (new: a `main()` entrypoint that parses `<pdf> [chunk_size]` arguments — replacing step 3's hard-coded sample-PDF run — so any PDF can be ingested with `python3 -m agent.rag <pdf> [chunk_size]` without editing code):

```python
import os
import sys

import chromadb
from openai import OpenAI
from pypdf import PdfReader

client = OpenAI(
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
)

EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")

chroma = chromadb.PersistentClient(path=".rag")
col = chroma.get_or_create_collection("docs")


def _embed(texts):
    reply = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in reply.data]


def _chunk(text, chunk_size=1000, delimiter="\n\n"):
    chunks = []
    start = 0
    while start < len(text):
        window = text[start : start + chunk_size]
        cut = window.rfind(delimiter)
        if cut > 0 and cut < len(window):
            end = start + cut + len(delimiter)
        else:
            end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
    return chunks


def ingest(pdf_path, chunk_size=1000, delimiter="\n\n"):
    reader = PdfReader(pdf_path)
    text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
    chunks = _chunk(text, chunk_size, delimiter)
    embeddings = _embed(chunks)
    ids = [f"{pdf_path}-{i}" for i in range(len(chunks))]
    col.add(documents=chunks, embeddings=embeddings, ids=ids)
    return f"ingested {len(chunks)} chunks from {pdf_path}"


def search(query, k=3):
    query_embedding = _embed([query])[0]
    result = col.query(query_embeddings=[query_embedding], n_results=k)
    docs = result["documents"][0]
    if not docs:
        return "(no documents ingested)"
    return "\n---\n".join(docs)


def search_docs(query):
    return search(query)


RAG_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_docs",
            "description": "Search the ingested PDF documents for relevant passages.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "What to look for in the documents.",
                    },
                },
                "required": ["query"],
            },
        },
    },
]

RAG_TOOL_IMPLS = {
    "search_docs": search_docs,
}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("usage: python3 -m agent.rag <pdf> [chunk_size]")
        sys.exit(1)
    pdf = argv[0]
    size = int(argv[1]) if len(argv) > 1 else 1000
    print(ingest(pdf, chunk_size=size))


if __name__ == "__main__":
    main()
```

Replace `tests/test_rag.py` with (new: a `TestCli` class that verifies the command-line arguments are passed to `ingest` correctly):

```python
import sys
import types
import unittest
from unittest import mock

_fake_openai = types.ModuleType("openai")
_fake_openai.OpenAI = mock.MagicMock()
sys.modules.setdefault("openai", _fake_openai)


class FakeCollection:
    def __init__(self):
        self.added = None
        self.query_result = {"documents": [[]]}
        self.query = mock.MagicMock(side_effect=lambda query_embeddings, n_results: self.query_result)

    def add(self, documents, embeddings, ids):
        self.added = {"documents": documents, "embeddings": embeddings, "ids": ids}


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
```

**Run the tests:**

```bash
python3 -m unittest discover -s tests
```

Expected: `Ran 13 tests ... OK`.

**See it work:**

```bash
python3 -m agent.rag data/sample.pdf 400   # re-ingest: same chunks, same ids
python3 -m agent.rag                        # no args -> usage message, exit code 1
```

**If using git:** commit your changes so far (`git add -A && git commit -m "step 5"`).

---

## Step 6 — CLI commands to inspect and query the store ([f5b1eea](https://github.com/iamjonjackson/agentic-ai-tutorial/commit/c10f88fbc78b37394b63c09fa4da4f05564012de))

**Goal:** make progress visible from the command line: `count`, `peek`, and `search` subcommands alongside ingestion.

Replace `agent/rag.py` with (new: `count`, `peek`, and `search` subcommands in `main()` so you can inspect the store and query it entirely from the command line):

```python
import os
import sys

import chromadb
from openai import OpenAI
from pypdf import PdfReader

client = OpenAI(
    api_key=os.environ.get("OLLAMA_API_KEY", "ollama"),
    base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
)

EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")

chroma = chromadb.PersistentClient(path=".rag")
col = chroma.get_or_create_collection("docs")


def _embed(texts):
    reply = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in reply.data]


def _chunk(text, chunk_size=1000, delimiter="\n\n"):
    chunks = []
    start = 0
    while start < len(text):
        window = text[start : start + chunk_size]
        cut = window.rfind(delimiter)
        if cut > 0 and cut < len(window):
            end = start + cut + len(delimiter)
        else:
            end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
    return chunks


def ingest(pdf_path, chunk_size=1000, delimiter="\n\n"):
    reader = PdfReader(pdf_path)
    text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
    chunks = _chunk(text, chunk_size, delimiter)
    embeddings = _embed(chunks)
    ids = [f"{pdf_path}-{i}" for i in range(len(chunks))]
    col.add(documents=chunks, embeddings=embeddings, ids=ids)
    return f"ingested {len(chunks)} chunks from {pdf_path}"


def search(query, k=3):
    query_embedding = _embed([query])[0]
    result = col.query(query_embeddings=[query_embedding], n_results=k)
    docs = result["documents"][0]
    if not docs:
        return "(no documents ingested)"
    return "\n---\n".join(docs)


def search_docs(query):
    return search(query)


RAG_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_docs",
            "description": "Search the ingested PDF documents for relevant passages.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "What to look for in the documents.",
                    },
                },
                "required": ["query"],
            },
        },
    },
]

RAG_TOOL_IMPLS = {
    "search_docs": search_docs,
}


USAGE = "usage: python3 -m agent.rag <pdf> [chunk_size] | count | peek [n] | search <query> [k]"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(USAGE)
        sys.exit(1)
    cmd = argv[0]
    if cmd == "count":
        print(f"{col.count()} chunks stored in collection '{col.name}'")
    elif cmd == "peek":
        n = int(argv[1]) if len(argv) > 1 else 3
        result = col.get(limit=n, include=["documents", "embeddings"])
        for doc_id, doc, emb in zip(result["ids"], result["documents"], result["embeddings"]):
            print(f"--- {doc_id} (embedding dim {len(emb)})")
            print(doc[:200])
    elif cmd == "search":
        if len(argv) < 2:
            print("usage: python3 -m agent.rag search <query> [k]")
            sys.exit(1)
        k = int(argv[2]) if len(argv) > 2 else 3
        print(search(argv[1], k=k))
    else:
        pdf = cmd
        size = int(argv[1]) if len(argv) > 1 else 1000
        print(ingest(pdf, chunk_size=size))


if __name__ == "__main__":
    main()
```

Replace `tests/test_rag.py` with (new: a `TestCliCommands` class covering the `count`, `peek`, and `search` subcommands):

```python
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
```

**Run the tests:**

```bash
python3 -m unittest discover -s tests
```

Expected: `Ran 17 tests ... OK`.

**See it work** — inspect the store and run retrieval entirely from the CLI:

```bash
python3 -m agent.rag count
python3 -m agent.rag peek 2
python3 -m agent.rag search "what makes an agent different from a fixed pipeline?" 1
```

Expected: `count` prints the number of stored chunks; `peek 2` prints the first two chunks each with `embedding dim 768`; `search ... 1` prints the single most relevant passage — the paragraph about agents looping and calling tools.

**If using git:** commit your changes so far (`git add -A && git commit -m "step 6"`).

---

## Wrap-up exercise

Re-ingest with different chunk sizes and watch retrieval change. The vector store persists in `.rag/`, and chunk ids are derived from the file path — so delete the old embeddings store before re-ingesting with a new chunk size, or the new chunks collide with the old ones:

```bash
python3 -m agent.rag data/sample.pdf 100
python3 -m agent.rag search "what happens when a chunk boundary splits a fact?" 2
rm -rf .rag    # delete the old embeddings store before re-ingesting
python3 -m agent.rag data/sample.pdf 2000
python3 -m agent.rag search "what happens when a chunk boundary splits a fact?" 2
```

With tiny chunks the answer is precise but may miss context; with one giant chunk everything is retrieved but noisy. Then ask a question whose answer spans a paragraph boundary and watch retrieval miss it — this motivates adding **chunk overlap**, a good next exercise.

## Production parallels

Retrieval as a tool the model chooses to call — identical to how production agents answer document questions without stuffing whole files into the context window. Real-world simplifications here: no chunk overlap, no metadata filters, no hybrid keyword+vector search, no re-ranking, no provenance.

## What's next

Agentic tutorials (agent loops, tools, policy, memory) will be added to this repo as `tutorial/02-*.md` and matching commits on `main`, in the same step-per-commit manner.
