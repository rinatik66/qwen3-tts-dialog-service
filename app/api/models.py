"""Pydantic-модели для API."""
from typing import Literal

from pydantic import BaseModel, Field


class RoleConfig(BaseModel):
    """Описание роли: имя, описание голоса (Voice Design) или speaker (CustomVoice)."""
    name: str = Field(..., description="Имя роли (например, Анастасия, Наталья)")
    description: str = Field(
        default="",
        description="Описание голоса для Voice Design (игнорируется если задан speaker)",
    )
    speaker: str | None = Field(
        default=None,
        description="Фиксированный спикер CustomVoice: Serena, Vivian (жен.), Sohee, Ono_Anna, Ryan, Aiden, Uncle_Fu, Dylan, Eric (муж.). Гарантирует стабильный женский/мужской голос.",
    )


class DialogParseRequest(BaseModel):
    """Запрос на парсинг диалога."""
    dialog_text: str = Field(..., description="Текст диалога в формате Имя: текст")


class ReplicaInfo(BaseModel):
    """Информация о реплике."""
    role: str
    text: str
    order: int


class PauseInfo(BaseModel):
    """Информация о паузе."""
    duration: float
    order: int


class DialogParseResponse(BaseModel):
    """Результат парсинга диалога."""
    roles: list[str] = Field(..., description="Список ролей")
    replicas: list[ReplicaInfo] = Field(..., description="Реплики с текстом")
    pauses: list[PauseInfo] = Field(default_factory=list, description="Паузы по ремаркам")


class SynthesizeRequest(BaseModel):
    """Запрос на озвучивание диалога."""
    dialog_text: str = Field(..., description="Текст диалога")
    role_configs: list[RoleConfig] = Field(
        ...,
        description="Описания ролей: имя и описание голоса для каждой",
    )
    language: str = Field(default="Russian", description="Язык текста (Russian, English и др.)")
    output_format: Literal["separate", "combined", "both"] = Field(
        default="both",
        description="Формат вывода: только отдельные файлы, только объединённый, или оба",
    )
    clear_output: bool = Field(
        default=True,
        description="Очистить output перед синтезом (каждый раз с начала)",
    )


class SynthesizeResponse(BaseModel):
    """Результат озвучивания."""
    separate_files: list[str] = Field(default_factory=list, description="Пути к отдельным WAV-файлам")
    combined_file: str | None = Field(None, description="Путь к объединённому WAV")
    sample_rate: int = Field(..., description="Частота дискретизации")
    message: str = Field(default="Озвучивание завершено")
