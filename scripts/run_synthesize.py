#!/usr/bin/env python3
"""Запуск синтеза диалога через API."""
import json
import sys
from pathlib import Path

import requests

BASE = Path(__file__).resolve().parent.parent
DIALOG_PATH = BASE / "пример диалога.md"
API_URL = "http://localhost:8000/api/synthesize"

# CustomVoice: Serena и Vivian — разные тембры. Без instruct = меньше артефактов, голоса естественно различаются.
# Опционально: короткие instruct на русском для характера роли (description необязателен).
ROLE_CONFIGS = [
    {"name": "Анастасия", "speaker": "Serena", "description": ""},
    {"name": "Наталья", "speaker": "Vivian", "description": ""},
]


def main():
    if not DIALOG_PATH.exists():
        print(f"Файл не найден: {DIALOG_PATH}")
        sys.exit(1)

    dialog_text = DIALOG_PATH.read_text(encoding="utf-8")
    payload = {
        "dialog_text": dialog_text,
        "role_configs": ROLE_CONFIGS,
        "language": "Russian",
        "output_format": "both",
        "clear_output": True,
    }

    print("Запуск синтеза... (может занять 15–40 минут на M2, первый раз — загрузка моделей)")
    print("Роли:", [r["name"] for r in ROLE_CONFIGS])

    try:
        r = requests.post(API_URL, json=payload, timeout=3600)
        r.raise_for_status()
        data = r.json()
        print("\nГотово!")
        prefix = data.get("separate_files", [""])[0].split("/")[0] if data.get("separate_files") else ""
        out_dir = BASE / "output" / (prefix or "")
        print("Папка с результатами:", out_dir)
        print("Отдельные файлы:", data.get("separate_files", []))
        print("Объединённый:", data.get("combined_file"))
        print("Sample rate:", data.get("sample_rate"))
    except requests.exceptions.Timeout:
        print("Таймаут. Сервер мог упасть — проверьте логи.")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"Ошибка: {e}")
        if hasattr(e, "response") and e.response is not None:
            print("Ответ:", e.response.text[:500])
        sys.exit(1)


if __name__ == "__main__":
    main()
