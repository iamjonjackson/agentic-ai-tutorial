# steps/sq4-voice.md — Side quest 4: voice input/output via ElevenLabs

## Goal
Speech as an input/output modality on the same agent loop, using ElevenLabs Scribe (STT) and TTS. ElevenLabs has a free tier; the previously used Mistral/Voxtral audio API did not, so the voice path moved here.

## Do
1. On a local machine (codespaces have no microphone passthrough): install sox, set `ELEVENLABS_API_KEY` (free tier at elevenlabs.io).
2. `transcribe()`: record with `sox -d out.wav`, POST to `https://api.elevenlabs.io/v1/speech-to-text` (header `xi-api-key`, multipart `file`, form fields `model_id="scribe_v1"`, `language_code="en"`); the JSON response's `text` field is the transcript.
3. `speak(text)`: POST to `https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128` (header `xi-api-key`, JSON body `{"model_id": "eleven_multilingual_v2", "text": ...}`); the response body is binary MP3 — write it to disk and play with `sox reply.mp3 -d` (install `libsox-fmt-mp3` if sox lacks mp3 support). The voice comes from the `ELEVENLABS_VOICE_ID` environment variable, defaulting to the preset voice "Rachel" (`21m00Tcm4TlvDq8ikWAM`); list your account's voices with `GET /v1/voices`.
4. Add a typed/voice input mode toggle (`python -m agent.main --voice`), and optionally route final answers through `speak()` in voice mode.

## Production parallels
Multiple interfaces (CLI, IDE, SDK) feeding one shared agent loop — the loop is modality-agnostic, which is the point. Simplifications: no VAD, barge-in, streaming partial transcripts, or prompted transcription.

## Test
Say "list the files in this directory" — the tool loop must run from spoken input. Confirm the codespace-hosted core path is unaffected.
