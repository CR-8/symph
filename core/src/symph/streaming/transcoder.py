from __future__ import annotations

import asyncio
import hashlib
import os
from pathlib import Path

from symph.api.errors import ServiceUnavailableError

TRANSCODE_FORMATS: dict[str, str] = {
    "mp3": "audio/mpeg",
    "opus": "audio/ogg",
}

NATIVE_AUDIO_FORMATS: set[str] = {
    "audio/mpeg",
    "audio/ogg",
    "audio/wav",
    "audio/x-wav",
    "audio/flac",
    "audio/aac",
    "audio/mp4",
    "audio/x-m4a",
    "audio/x-aiff",
    "audio/x-ms-wma",
}


def needs_transcoding(mime_type: str, target_format: str | None) -> bool:
    if target_format is None:
        return False
    if target_format not in TRANSCODE_FORMATS:
        return False
    expected_mime = TRANSCODE_FORMATS[target_format]
    if mime_type == expected_mime:
        return False
    if mime_type in NATIVE_AUDIO_FORMATS and target_format is None:
        return False
    return True


def cache_key(file_path: str, target_format: str) -> str:
    raw = f"{file_path}:{target_format}"
    return hashlib.sha256(raw.encode()).hexdigest()


def output_path(cache_dir: Path, key: str, target_format: str) -> Path:
    return cache_dir / f"{key}.{target_format}"


async def transcode_file(
    input_path: str,
    target_format: str,
    cache_dir: Path,
    ffmpeg_path: str = "ffmpeg",
    bitrate: str = "128k",
) -> Path:
    key = cache_key(input_path, target_format)
    out = output_path(cache_dir, key, target_format)

    if out.exists():
        return out

    cache_dir.mkdir(parents=True, exist_ok=True)

    codec = _codec_for_format(target_format)
    proc = await asyncio.create_subprocess_exec(
        ffmpeg_path,
        "-y",
        "-i", input_path,
        "-c:a", codec,
        "-b:a", bitrate,
        "-vn",
        str(out),
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    rc = await proc.wait()
    if rc != 0:
        if out.exists():
            out.unlink(missing_ok=True)
        msg = f"FFmpeg transcoding failed (exit code {rc})"
        raise ServiceUnavailableError(msg)
    return out


def _codec_for_format(fmt: str) -> str:
    if fmt == "mp3":
        return "libmp3lame"
    if fmt == "opus":
        return "libopus"
    msg = f"Unsupported target format: {fmt}"
    raise ValueError(msg)


def cleanup_cache(cache_dir: Path, max_size_mb: int = 1024) -> None:
    if not cache_dir.exists():
        return
    files = sorted(cache_dir.iterdir(), key=os.path.getmtime)
    total_size = sum(f.stat().st_size for f in files if f.is_file())
    max_bytes = max_size_mb * 1024 * 1024
    for f in files:
        if total_size <= max_bytes:
            break
        if f.is_file():
            sz = f.stat().st_size
            f.unlink()
            total_size -= sz
