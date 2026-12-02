# Agentic AI Tutorials

A collection of hands-on, build-from-scratch tutorials. Each tutorial lives in its own numbered folder, and the commit history on `main` **is** the tutorial: every commit is one small, self-contained, tested step that the tutorial guide walks through.

## Tutorials

- [01 — Retrieval-Augmented Generation (RAG)](01-rag-tutorial/tutorial.md) (in [`01-rag-tutorial/`](01-rag-tutorial/)) — ingest a PDF, embed its chunks with a local Ollama model, store them in ChromaDB, and search them semantically.

More tutorials (agentic loops, tools, policy, memory) will be added as `02-…`, `03-…`, etc.

## How to work through a tutorial

1. Clone the repo and open the tutorial guide (e.g. `01-rag-tutorial/tutorial.md`).
2. `cd` into the tutorial's folder (e.g. `cd 01-rag-tutorial`) — all commands run from there.
3. For each step, create the files exactly as shown, run the test command, then run the "see it work" commands. Each step links to its commit on `main` in case you want to inspect or check out that exact code.
