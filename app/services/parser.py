"""Парсер диалогов в формате: Имя: текст. Ремарки *(пауза)*, *(улыбается)* и т.п."""
import re
from dataclasses import dataclass
from typing import Literal

# Роли из заголовка: "Психолог — Анастасия, 33 года" (только em-dash — / en-dash –, не дефис -)
ROLE_HEADER_RE = re.compile(r"^([^—–\n]+?)\s*[—–]\s*([^—–\n]+?)(?:\s*,\s*\d+\s*лет?)?\s*$", re.IGNORECASE)

# Реплика: "Анастасия:" или "Наталья:" в начале строки
REPLICA_HEADER_RE = re.compile(r"^([А-Яа-яA-Za-zёЁ\-\s]+):\s*$")

# Ремарки: *(пауза)*, *(короткая пауза)*, *(улыбается)* и т.д.
REMARQUE_RE = re.compile(r"^\s*\*\(([^)]+)\)\*\s*$")
REMARQUE_INLINE_RE = re.compile(r"\s*\*\([^)]+\)\*\s*")


@dataclass
class ReplicaItem:
    """Реплика персонажа."""
    role: str
    text: str
    order: int


@dataclass
class PauseItem:
    """Пауза по ремарке."""
    duration: float  # секунды
    order: int


def _parse_pause_duration(content: str) -> float | None:
    """Возвращает длительность паузы в секундах или None, если это не пауза."""
    c = content.strip().lower()
    if "пауза" in c and "коротк" in c:
        return 0.3
    if "пауза" in c:
        return 0.5
    return None


def _clean_text(text: str) -> str:
    """Удаляет ремарки из текста, оставляет только озвучиваемый текст."""
    return REMARQUE_INLINE_RE.sub(" ", text).strip()


def parse_dialog(dialog_text: str) -> tuple[list[str], list[ReplicaItem | PauseItem]]:
    """
    Парсит текст диалога.
    
    Returns:
        (roles, items) — список уникальных ролей и упорядоченный список реплик/пауз.
    """
    roles_set: set[str] = set()
    role_to_canonical: dict[str, str] = {}  # "анастасия" -> "Анастасия"
    
    # Извлекаем роли только из заголовка (до первого ---)
    header_done = False
    for line in dialog_text.splitlines():
        if line.strip() == "---" or line.strip().startswith("###"):
            header_done = True
            break
        if header_done:
            break
        m = ROLE_HEADER_RE.match(line.strip())
        if m:
            role_part = m.group(1).strip()
            name = m.group(2).strip()
            # Короткая строка типа "Психолог — Анастасия, 33 года" (< 50 символов)
            if name and len(line) < 60:
                full_name = name.split(",")[0].strip()
                # Используем первое имя для роли: "Наталья Смирнова" -> "Наталья"
                canonical = full_name.split()[0] if full_name else full_name
                roles_set.add(canonical)
                role_to_canonical[canonical.lower()] = canonical
                if full_name != canonical:
                    role_to_canonical[full_name.lower()] = canonical
    
    items: list[ReplicaItem | PauseItem] = []
    current_role: str | None = None
    current_lines: list[str] = []
    order = 0
    
    lines = dialog_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        # Пустая строка внутри реплики — продолжаем собирать текст
        if not stripped:
            if current_role is not None:
                current_lines.append("")
            i += 1
            continue
        
        # Проверка на реплику: "Имя:" (только если это известная роль)
        m = REPLICA_HEADER_RE.match(stripped)
        if m:
            name = m.group(1).strip()
            canonical = role_to_canonical.get(name.lower())
            if canonical is None and roles_set:
                canonical = role_to_canonical.get(name.split()[0].lower() if name else "")
            if canonical is None:
                # Не известная роль — считаем строкой текста (напр. "кто скажет: «...»")
                if current_role is not None:
                    current_lines.append(stripped)
                i += 1
                continue
            # Сохраняем предыдущую реплику
            if current_role is not None and current_lines:
                text = "\n".join(current_lines)
                text = _clean_text(text)
                if text:
                    items.append(ReplicaItem(role=current_role, text=text, order=order))
                    order += 1
            current_role = canonical
            current_lines = []
            i += 1
            continue
        
        # Ремарка на отдельной строке: *(пауза)*, *(короткая пауза)*
        rem = REMARQUE_RE.match(stripped)
        if rem:
            content = rem.group(1)
            duration = _parse_pause_duration(content)
            if duration is not None:
                items.append(PauseItem(duration=duration, order=order))
                order += 1
            # Иначе — ремарка вроде *(улыбается)* — игнорируем
            i += 1
            continue
        
        # Обычная строка текста реплики
        if current_role is not None:
            current_lines.append(stripped)
        i += 1
    
    # Последняя реплика
    if current_role is not None and current_lines:
        text = "\n".join(current_lines)
        text = _clean_text(text)
        if text:
            items.append(ReplicaItem(role=current_role, text=text, order=order))
            if current_role not in roles_set:
                roles_set.add(current_role)
    
    roles = sorted(roles_set, key=lambda r: (r.lower() != "анастасия", r))
    return roles, items
