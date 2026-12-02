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
