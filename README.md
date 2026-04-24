# qwen3-tts-dialog-service

FastAPI service for role-based dialogue synthesis with Qwen3-TTS.

## Why this exists

Dialogue generation tools often break character consistency: the same speaker drifts between voices, pauses are ignored, and role prompts become hard to reuse. This project wraps Qwen3-TTS into a service that keeps one stable voice per role and exposes a predictable API for parsing and synthesis.

## What it does

- parses dialogues from a simple `Name: text` format
- supports role headers such as `Role - Name, age`
- keeps one stable voice per role
- supports both custom voices and voice-design prompts
- inserts pauses from stage directions like `*(pause)*`
- exposes REST endpoints with Swagger UI
- works on Apple Silicon and CUDA setups

## Installation

```bash
brew install ffmpeg portaudio sox
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

On Apple Silicon, use the default `sdpa` attention path. `flash-attn` is only relevant for NVIDIA CUDA setups.

## Run

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Swagger UI will be available at `http://localhost:8000/docs`.

## API example

Parse a dialogue:

```bash
curl -X POST http://localhost:8000/api/parse \
  -H 'Content-Type: application/json' \
  -d '{"dialog_text":"Host - Anna\nGuest - Max\n\n---\n\nAnna:\nHello.\n\n*(pause)*\n\nMax:\nHi."}'
```

Synthesize a dialogue:

```bash
curl -X POST http://localhost:8000/api/synthesize \
  -H 'Content-Type: application/json' \
  -d '{
    "dialog_text": "Host - Anna\nGuest - Max\n\n---\n\nAnna:\nHello.\n\nMax:\nHi.",
    "role_configs": [
      {"name": "Anna", "speaker": "Serena", "description": ""},
      {"name": "Max", "speaker": "Dylan", "description": ""}
    ],
    "language": "English",
    "output_format": "both",
    "clear_output": true
  }'
```

## Utility scripts

- `scripts/test_parse.py` checks parser behaviour on a local sample
- `scripts/run_synthesize.py` sends a synthesis request to a running local API

## Positioning

This repository is intentionally focused on role-consistent dialogue synthesis rather than general-purpose TTS orchestration.

## License

MIT
