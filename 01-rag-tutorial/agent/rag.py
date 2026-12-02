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
