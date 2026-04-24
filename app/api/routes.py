"""Эндпоинты API: парсинг диалога и синтез речи."""
import logging
import shutil
import threading
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

logger = logging.getLogger(__name__)

from app.api.models import (
    DialogParseRequest,
    DialogParseResponse,
    ReplicaInfo,
    PauseInfo,
    RoleConfig,
    SynthesizeRequest,
    SynthesizeResponse,
)
from app.config import OUTPUT_DIR
from app.services.parser import parse_dialog, PauseItem, ReplicaItem
from app.services.tts_service import TTSService

router = APIRouter(prefix="/api", tags=["Dialog TTS"])
_tts_service: TTSService | None = None
_synthesis_lock = threading.Lock()


def get_tts_service() -> TTSService:
    global _tts_service
    if _tts_service is None:
        _tts_service = TTSService()
    return _tts_service


@router.post("/parse", response_model=DialogParseResponse)
def parse_dialog_endpoint(req: DialogParseRequest) -> DialogParseResponse:
    """Парсит диалог и возвращает роли, реплики и паузы."""
    roles, items = parse_dialog(req.dialog_text)
    replicas: list[ReplicaInfo] = []
    pauses: list[PauseInfo] = []
    for item in items:
        if isinstance(item, ReplicaItem):
            replicas.append(ReplicaInfo(role=item.role, text=item.text, order=item.order))
        elif isinstance(item, PauseItem):
            pauses.append(PauseInfo(duration=item.duration, order=item.order))
    return DialogParseResponse(roles=roles, replicas=replicas, pauses=pauses)


@router.post("/synthesize", response_model=SynthesizeResponse)
def synthesize_endpoint(req: SynthesizeRequest) -> SynthesizeResponse:
    """
    Озвучивает диалог: парсит текст, создаёт референсы для ролей, генерирует реплики.
    Долгая операция для длинных диалогов.
    """
    roles, items = parse_dialog(req.dialog_text)
    role_configs_map = {rc.name: rc for rc in req.role_configs}

    for role in roles:
        if role not in role_configs_map:
            raise HTTPException(
                status_code=400,
                detail=f"Нет конфига для роли '{role}'. Укажите role_configs для всех ролей.",
            )
        rc = role_configs_map[role]
        if not rc.speaker and not rc.description:
            raise HTTPException(
                status_code=400,
                detail=f"Роль '{role}': укажите speaker (CustomVoice) или description (Voice Design).",
            )

    if not _synthesis_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="Синтез уже выполняется. Дождитесь завершения текущего запроса.",
        )
    try:
        if req.clear_output:
            for p in OUTPUT_DIR.iterdir():
                if p.is_dir() and p.name.startswith("run_"):
                    shutil.rmtree(p, ignore_errors=True)
                    logger.info("Удалён старый run: %s", p.name)

        run_id = uuid.uuid4().hex[:12]
        run_dir = OUTPUT_DIR / f"run_{run_id}"
        run_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Синтез запущен: run_id=%s, реплик=%d", run_id, sum(1 for i in items if isinstance(i, ReplicaItem)))

        combined = req.output_format in ("combined", "both")
        role_cfg = {
            name: {"speaker": rc.speaker, "description": rc.description or ""}
            for name, rc in role_configs_map.items()
        }
        try:
            paths, sample_rate, combined_path = get_tts_service().synthesize_dialog(
                role_configs=role_cfg,
                items=items,
                language=req.language,
                output_dir=run_dir,
                combined=combined,
            )
        except Exception as e:
            logger.exception("Ошибка синтеза: %s", e)
            raise

        prefix = f"run_{run_id}"
        separate = [f"{prefix}/{p.name}" for p in paths]
        combined_str = f"{prefix}/{combined_path.name}" if combined_path else None

        logger.info("Синтез завершён: run_id=%s", run_id)
        return SynthesizeResponse(
            separate_files=separate,
            combined_file=combined_str,
            sample_rate=sample_rate,
            message=f"Озвучивание завершено. Run: {run_id}. GET /api/audio/run_{run_id}/filename",
        )
    finally:
        _synthesis_lock.release()


@router.get("/audio/{filename:path}")
def download_audio(filename: str):
    """Скачивание аудиофайла по имени (путь относительно output)."""
    path = (Path(OUTPUT_DIR) / filename).resolve()
    output_resolved = OUTPUT_DIR.resolve()
    if not path.is_file() or not path.is_relative_to(output_resolved):
        raise HTTPException(status_code=404, detail="Файл не найден")
    return FileResponse(path, media_type="audio/wav")
