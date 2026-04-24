#!/usr/bin/env python3
"""Тест парсера диалога (без TTS)."""
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.parser import parse_dialog, ReplicaItem, PauseItem

DIALOG = """Психолог — Анастасия, 33 года
Клиент — Наталья Смирнова, 54 года

---

### Начало

Анастасия:
Здравствуйте. Как вы сегодня?

Наталья:
Нормально, немного устала.

*(пауза)*

Анастасия:
Рабочий день был напряжённый?
"""


def main():
    roles, items = parse_dialog(DIALOG)
    print(f"Roles: {roles}")
    print(f"Items: {len(items)}")
    for i, item in enumerate(items[:8]):
        if isinstance(item, ReplicaItem):
            print(f"  {i}: REPLICA {item.role}: {item.text[:50]}...")
        elif isinstance(item, PauseItem):
            print(f"  {i}: PAUSE {item.duration}s")
    print("OK")


if __name__ == "__main__":
    main()
