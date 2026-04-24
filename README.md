# qwen3-tts-dialog-service

FastAPI service for role-based dialogue synthesis with Qwen3-TTS.

## Why this exists

Dialogue generation tools often break character consistency: the same speaker drifts between voices, pauses are ignored, and role prompts become hard to reuse. This project wraps Qwen3-TTS into a service that keeps one stable voice per role and exposes a simple API for parsing and synthesis.

## What it does

- parses dialogues from a simple `Name: text` format
- supports role headers such as `Role - Name, age`
- keeps one stable voice per role
- supports both custom voices and voice-design prompts
- inserts pauses from stage directions like `*(pause)*`
- exposes REST endpoints with Swagger UI
- works on Apple Silicon and CUDA setups

## API

- `POST /api/parse` parses the dialogue into roles, replicas, and pauses
- `POST /api/synthesize` generates per-line WAV files and an optional combined track
- `GET /api/audio/{filename}` downloads generated audio

## Installation

```bash
brew install ffmpeg portaudio sox
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Apple Silicon, use the default `sdpa` attention path. `flash-attn` is only relevant for NVIDIA CUDA setups.

## Run

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Swagger UI will be available at `http://localhost:8000/docs`.

## Example dialogue

```text
Psychologist - Anastasia, 33 years old
Client - Natalia Smirnova, 54 years old

---

Anastasia:
Hello. How are you today?

Natalia:
I'm fine, thank you.

*(pause)*

Anastasia:
Tell me a bit more.
```

## Positioning

This repository is intentionally focused on role-consistent dialogue synthesis rather than general-purpose TTS orchestration.

## License

MIT
