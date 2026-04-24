"""Работа с аудио через ffmpeg: слияние файлов, паузы, конвертация."""
import subprocess
import tempfile
from pathlib import Path


def create_silence(duration_sec: float, sample_rate: int = 24000, output_path: Path | str | None = None) -> Path:
    """
    Генерирует WAV с тишиной заданной длительности.
    
    Returns:
        Путь к созданному файлу.
    """
    if output_path is None:
        fd, output_path = tempfile.mkstemp(suffix=".wav")
        Path(output_path).touch()
    path = Path(output_path)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f", "lavfi",
            "-i", f"anullsrc=r={sample_rate}:cl=mono",
            "-t", str(duration_sec),
            str(path),
        ],
        check=True,
        capture_output=True,
    )
    return path


def concat_wav_files(file_paths: list[Path | str], output_path: Path | str) -> Path:
    """
    Объединяет WAV-файлы в один через concat demuxer (без перекодирования).
    Все файлы должны иметь одинаковый sample rate и каналы.
    """
    output_path = Path(output_path)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        for p in file_paths:
            p = Path(p).resolve()
            f.write(f"file '{p}'\n")
        list_path = f.name

    try:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", list_path,
                "-c", "copy",
                str(output_path),
            ],
            check=True,
            capture_output=True,
        )
    finally:
        Path(list_path).unlink(missing_ok=True)

    return output_path


def convert_to_mp3(wav_path: Path | str, mp3_path: Path | str | None = None) -> Path:
    """Конвертирует WAV в MP3."""
    wav_path = Path(wav_path)
    if mp3_path is None:
        mp3_path = wav_path.with_suffix(".mp3")
    else:
        mp3_path = Path(mp3_path)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i", str(wav_path),
            "-acodec", "libmp3lame",
            "-q:a", "2",
            str(mp3_path),
        ],
        check=True,
        capture_output=True,
    )
    return mp3_path
