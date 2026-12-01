import os
import subprocess
import sys

import requests

API_BASE = "https://api.elevenlabs.io/v1"
STT_MODEL = "scribe_v1"
TTS_MODEL = "eleven_multilingual_v2"
VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")


def _api_key():
    return os.environ["ELEVENLABS_API_KEY"]


def record(out_path="out.wav"):
    subprocess.run(["sox", "-d", out_path], check=True)
    return out_path


def transcribe(audio_path="out.wav", language="en"):
    with open(audio_path, "rb") as f:
        reply = requests.post(
            f"{API_BASE}/speech-to-text",
            headers={"xi-api-key": _api_key()},
            files={"file": (audio_path, f, "audio/wav")},
            data={"model_id": STT_MODEL, "language_code": language},
        )
    reply.raise_for_status()
    return reply.json()["text"]


def speak(text, out_path="reply.mp3"):
    reply = requests.post(
        f"{API_BASE}/text-to-speech/{VOICE_ID}",
        headers={"xi-api-key": _api_key(), "Content-Type": "application/json"},
        params={"output_format": "mp3_44100_128"},
        json={"model_id": TTS_MODEL, "text": text},
    )
    reply.raise_for_status()
    with open(out_path, "wb") as f:
        f.write(reply.content)
    subprocess.run(["sox", out_path, "-d"], check=True)
    return out_path


def run_voice_mode():
    from agent import main

    print("(voice mode: speak after each beep; say 'exit' to quit)")
    while True:
        audio = record()
        text = transcribe(audio)
        print(f"(heard) {text}")
        if text.strip().lower() in ("exit", "quit"):
            break
        messages = [{"role": "system", "content": main.SYSTEM_MESSAGE}]
        messages.append({"role": "user", "content": text})
        import io

        captured = io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = captured
        try:
            main.run_agent(messages, max_turns=25)
        finally:
            sys.stdout = old_stdout
        speak(captured.getvalue().strip() or "(no reply)")


if __name__ == "__main__":
    run_voice_mode()
