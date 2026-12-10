# Agentic AI Tutorials

A collection of hands-on, build-from-scratch tutorials. Each tutorial lives in its own numbered folder, and the commit history on `main` **is** the tutorial: every commit is one small, self-contained, tested step that the tutorial guide walks through.

## Tutorials

- [01 — Retrieval-Augmented Generation (RAG)](01-rag-tutorial/tutorial.md) (in [`01-rag-tutorial/`](01-rag-tutorial/)) — ingest a PDF, embed its chunks with a local Ollama model, store them in ChromaDB, and search them semantically.
- [02 — Local AI Agent](02-local-ai-agent-tutorial/tutorial.md) (in [`02-local-ai-agent-tutorial/`](02-local-ai-agent-tutorial/)) — chat loop, agent loop with structured tool calls, jailed filesystem tools, grep-style search, a permission layer, and project memory, all against local Ollama.

More tutorials will be added as `03-…`, `04-…`, etc.

## How to work through a tutorial

1. **Read** the tutorial guide on GitHub (or from a clone) — e.g. [`01-rag-tutorial/tutorial.md`](01-rag-tutorial/tutorial.md). You do **not** build inside the cloned repo.
2. **Build in a fresh, empty folder of your own** (e.g. `mkdir my-rag && cd my-rag`) and work through the steps there, creating each file yourself as the guide shows. The clone/repo exists only so you can read the guide and compare against the reference commits.
3. For each step: create the files, run the test command, then run the "see it work" commands. Each step links to its commit on `main` — use it only to check your work or grab code if you get stuck.
