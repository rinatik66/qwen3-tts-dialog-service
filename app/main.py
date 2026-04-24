"""FastAPI приложение для сервиса озвучивания диалогов Qwen3-TTS."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Qwen3-TTS Dialog Service",
    description="Сервис озвучивания диалогов по ролям на основе Qwen3-TTS. "
    "Парсинг диалогов, описание ролей, генерация стабильного голоса на каждую роль.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    return {"service": "Qwen3-TTS Dialog", "docs": "/docs"}


def run():
    """Запуск через uvicorn (для pyproject script)."""
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
