"""Конфигурация сервиса с автоопределением платформы (CUDA / MPS / CPU)."""
import os
from pathlib import Path

import torch

# Пути
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Модели Qwen3-TTS
VOICE_DESIGN_MODEL = os.environ.get("QWEN_VOICE_DESIGN_MODEL", "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign")
BASE_MODEL = os.environ.get("QWEN_BASE_MODEL", "Qwen/Qwen3-TTS-12Hz-1.7B-Base")
CUSTOM_VOICE_MODEL = os.environ.get("QWEN_CUSTOM_VOICE_MODEL", "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice")

# Референсный текст для Voice Design (нейтральная фраза ~3-5 сек)
DEFAULT_REF_TEXT = "Здравствуйте, давайте поговорим. Я готова вас выслушать."


def get_device_config() -> dict:
    """
    Автоопределение устройства: CUDA, MPS (Apple Silicon), или CPU.
    На Mac M2 не использовать flash_attention_2.
    """
    if torch.cuda.is_available():
        return {
            "device_map": "cuda:0",
            "attn_implementation": "flash_attention_2",
        }
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return {
            "device_map": "mps",
            "attn_implementation": "sdpa",
        }
    return {
        "device_map": "cpu",
        "attn_implementation": "sdpa",
    }


DEVICE_CONFIG = get_device_config()
