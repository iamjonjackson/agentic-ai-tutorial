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
