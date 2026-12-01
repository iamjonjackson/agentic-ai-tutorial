# steps/sq3-ollama.md — Side quest 3: local LLM via Ollama

## Goal
Run the agent against a local model — no API key, no data leaving the machine.

## Do
1. Add the Ollama devcontainer feature: `"ghcr.io/devcontainers/features/ollama:1": {}`.
2. `ollama pull qwen2.5:0.5b` — a small function-calling model verified in pass 1. (Reality note: in the pass-1 sandbox an `hf.co/`-prefixed pull was blocked by network policy, so a registry model was used; the swap procedure is identical — only the model name changes.)
3. The client now defaults to Ollama in `agent/main.py`: `base_url="http://localhost:11434/v1"`, `api_key="ollama"`, model from `OLLAMA_MODEL` (default `qwen2.5:0.5b`). This is the default because hosted providers with a free tier are scarce (Mistral has none) — local is the zero-cost path. To experiment with another model, override `main.client.base_url`/`main.client.api_key` after import and pass the model name via the `create` call, or edit the literals in `main.py`.
4. Stress-test tool calling and add retry/error handling for malformed JSON arguments and hallucinated tool names — small local models fail at structured tool use far earlier than API models.

## Production parallels
GGUF is the quantised single-file format (Q4 ≈ 4 bits/weight, ~2GB for 3B). Honest note: production agents use remote frontier models because tool-calling reliability is the capability most sensitive to model quality. Codespace default machines run 3B at roughly 3-8 tokens/s — fine for verifying the loop, not comfortable conversation.

## Test
The full Stage 0-2 flow works locally: ask it to list files and create a folder; expect occasional tool-call failures and confirm the retry path recovers.
