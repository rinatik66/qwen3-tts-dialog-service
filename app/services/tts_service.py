"""Сервис TTS на базе Qwen3-TTS: Voice Design + Voice Clone или CustomVoice (фикс. спикеры)."""
import logging
from pathlib import Path

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

from app.config import (
    BASE_MODEL,
    CUSTOM_VOICE_MODEL,
    DEFAULT_REF_TEXT,
    DEVICE_CONFIG,
    OUTPUT_DIR,
    VOICE_DESIGN_MODEL,
)
from app.services.parser import PauseItem, ReplicaItem

logger = logging.getLogger(__name__)

# Референсный текст должен быть ~3–5 сек; короткие фразы для каждой роли
REF_TEXTS_BY_LANG = {
    "Russian": "Здравствуйте, давайте поговорим. Я готова вас выслушать.",
    "English": "Hello, let's talk. I'm ready to listen.",
    "Chinese": "你好，我们来聊聊吧。我准备好听你说。",
}


def get_ref_text(language: str) -> str:
    return REF_TEXTS_BY_LANG.get(language, DEFAULT_REF_TEXT)


class TTSService:
    """Один голос на роль: CustomVoice (фиксир. спикеры) или Voice Design -> Voice Clone."""

    def __init__(self):
        self._design_model = None
        self._clone_model = None
        self._custom_model = None

    def _ensure_models(self, use_custom: bool = False, use_design: bool = False):
        if use_custom and self._custom_model is None:
            logger.info("Загрузка CustomVoice модели...")
            self._custom_model = Qwen3TTSModel.from_pretrained(
                CUSTOM_VOICE_MODEL,
                dtype=torch.bfloat16,
                **DEVICE_CONFIG,
            )
        if use_design:
            if self._design_model is None:
                logger.info("Загрузка Voice Design модели...")
                self._design_model = Qwen3TTSModel.from_pretrained(
                    VOICE_DESIGN_MODEL,
                    dtype=torch.bfloat16,
                    **DEVICE_CONFIG,
                )
            if self._clone_model is None:
                logger.info("Загрузка Base (Clone) модели...")
                self._clone_model = Qwen3TTSModel.from_pretrained(
                    BASE_MODEL,
                    dtype=torch.bfloat16,
                    **DEVICE_CONFIG,
                )

    def create_role_reference(self, role: str, description: str, language: str = "Russian") -> tuple:
        """
        Создаёт референсный аудиоклип для роли через Voice Design.
        
        Returns:
            (wav_array, sample_rate) для передачи в create_voice_clone_prompt.
        """
        self._ensure_models(use_design=True)
        ref_text = get_ref_text(language)
        wavs, sr = self._design_model.generate_voice_design(
            text=ref_text,
            language=language,
            instruct=description,
        )
        return wavs[0], sr

    def synthesize_dialog(
        self,
        role_configs: dict[str, dict],
        items: list[ReplicaItem | PauseItem],
        language: str = "Russian",
        output_dir: Path | None = None,
        combined: bool = False,
    ) -> tuple[list[Path], int, Path | None]:
        """
        role_configs: {role_name: {"speaker": str|None, "description": str}}
        Если speaker задан — CustomVoice (женские: Serena, Vivian, Sohee, Ono_Anna).
        Иначе — Voice Design + Clone по description.
        """
        use_custom = any(c.get("speaker") for c in role_configs.values())
        use_design = any(c.get("description") and not c.get("speaker") for c in role_configs.values())
        logger.info("Загрузка моделей: CustomVoice=%s, VoiceDesign=%s", use_custom, use_design)
        self._ensure_models(use_custom=use_custom, use_design=use_design)
        logger.info("Модели загружены")

        out = output_dir or OUTPUT_DIR
        out = Path(out)

        role_speakers: dict[str, str] = {}
        role_instruct: dict[str, str | None] = {}
        role_prompts: dict[str, object] = {}
        sample_rate = 24000
        # Без instruct — голоса Serena/Sohee/etc звучат естественно и различаются.
        # Длинный instruct на англ. может вызывать артефакты (тарабарщина в начале).
        # Опционально: короткие инструкции на русском для различения ролей.

        for role, cfg in role_configs.items():
            speaker = cfg.get("speaker")
            desc = (cfg.get("description") or "").strip()
            if speaker:
                role_speakers[role] = speaker
                role_instruct[role] = desc if desc else None
            elif desc:
                ref_wav, sr = self.create_role_reference(role, desc, language)
                prompt = self._clone_model.create_voice_clone_prompt(
                    ref_audio=(ref_wav, sr),
                    ref_text=get_ref_text(language),
                )
                role_prompts[role] = (prompt, sr)
                sample_rate = sr
            else:
                raise ValueError(f"Роль '{role}': укажите speaker или description")

        if role_speakers and not role_prompts:
            wavs, sr = self._custom_model.generate_custom_voice(
                text="Тест",
                language=language,
                speaker=next(iter(role_speakers.values())),
            )
            sample_rate = sr

        paths: list[Path] = []
        replica_idx = 0
        total_replicas = sum(1 for i in items if isinstance(i, ReplicaItem))

        for item in items:
            if isinstance(item, PauseItem):
                silence_path = out / f"pause_{item.order:.0f}.wav"
                from app.services.audio_service import create_silence

                create_silence(item.duration, sample_rate, silence_path)
                paths.append(silence_path)
                continue

            if isinstance(item, ReplicaItem):
                short = (item.text[:40] + "…") if len(item.text) > 40 else item.text
                logger.info("[%d/%d] %s: %s", replica_idx + 1, total_replicas, item.role, short)
                speaker = role_speakers.get(item.role)
                if speaker:
                    instruct = role_instruct.get(item.role)
                    wavs, sr = self._custom_model.generate_custom_voice(
                        text=item.text,
                        language=language,
                        speaker=speaker,
                        instruct=instruct,
                    )
                else:
                    prompt, sr = role_prompts.get(item.role, (None, sample_rate))
                    if prompt is None:
                        raise ValueError(f"Нет конфига для роли: {item.role}")
                    wavs, _ = self._clone_model.generate_voice_clone(
                        text=item.text,
                        language=language,
                        voice_clone_prompt=prompt,
                    )
                fp = out / f"replica_{replica_idx:04d}.wav"
                sf.write(str(fp), wavs[0], sr)
                paths.append(fp)
                replica_idx += 1

        logger.info("Синтез завершён: %d реплик, %d файлов", replica_idx, len(paths))
        combined_path: Path | None = None
        if combined and paths:
            from app.services.audio_service import concat_wav_files

            combined_path = out / "dialog_combined.wav"
            concat_wav_files(paths, combined_path)

        return paths, sample_rate, combined_path
