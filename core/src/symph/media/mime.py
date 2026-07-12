from __future__ import annotations

from pathlib import Path

import filetype  # type: ignore[import-untyped]

SUPPORTED_AUDIO = frozenset({
    "audio/mpeg",
    "audio/flac",
    "audio/ogg",
    "audio/mp4",
    "audio/x-m4a",
    "audio/wav",
    "audio/wave",
    "audio/x-wav",
    "audio/aiff",
    "audio/x-aiff",
    "audio/aac",
    "audio/x-aac",
    "audio/opus",
    "audio/vorbis",
})

SUPPORTED_VIDEO = frozenset({
    "video/mp4",
    "video/x-matroska",
    "video/webm",
    "video/avi",
    "video/x-msvideo",
    "video/quicktime",
    "video/x-ms-wmv",
})

SUPPORTED_IMAGE = frozenset({
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
    "image/bmp",
    "image/tiff",
    "image/avif",
})

SUPPORTED_ALL = SUPPORTED_AUDIO | SUPPORTED_VIDEO | SUPPORTED_IMAGE

AUDIO_EXTENSIONS = frozenset({
    ".mp3", ".flac", ".ogg", ".m4a", ".wav", ".aiff",
    ".aac", ".opus", ".wma", ".dsf", ".dff",
})

VIDEO_EXTENSIONS = frozenset({
    ".mp4", ".mkv", ".webm", ".avi", ".mov", ".wmv", ".mts", ".m2ts",
})

IMAGE_EXTENSIONS = frozenset({
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff", ".tif",
    ".avif", ".heic", ".heif",
})

ALL_EXTENSIONS = AUDIO_EXTENSIONS | VIDEO_EXTENSIONS | IMAGE_EXTENSIONS


def detect_mime(path: Path) -> str | None:
    ext = path.suffix.lower()
    if ext in _EXTENSION_MAP:
        return _EXTENSION_MAP[ext]
    if path.is_file():
        kind = filetype.guess(str(path))
        if kind is not None:
            return str(kind.mime)
    return None


def is_supported_media(path: Path) -> bool:
    ext = path.suffix.lower()
    return ext in ALL_EXTENSIONS


_EXTENSION_MAP: dict[str, str] = {
    ".mp3": "audio/mpeg",
    ".flac": "audio/flac",
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".opus": "audio/opus",
    ".m4a": "audio/mp4",
    ".wav": "audio/wav",
    ".aiff": "audio/aiff",
    ".aif": "audio/aiff",
    ".aac": "audio/aac",
    ".wma": "audio/x-ms-wma",
    ".dsf": "audio/dsf",
    ".dff": "audio/dff",
    ".mp4": "video/mp4",
    ".mkv": "video/x-matroska",
    ".webm": "video/webm",
    ".avi": "video/x-msvideo",
    ".mov": "video/quicktime",
    ".wmv": "video/x-ms-wmv",
    ".mts": "video/mp2t",
    ".m2ts": "video/mp2t",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
    ".tiff": "image/tiff",
    ".tif": "image/tiff",
    ".avif": "image/avif",
    ".heic": "image/heic",
    ".heif": "image/heif",
}


def is_audio(mime: str) -> bool:
    return mime in SUPPORTED_AUDIO


def is_video(mime: str) -> bool:
    return mime in SUPPORTED_VIDEO


def is_image(mime: str) -> bool:
    return mime in SUPPORTED_IMAGE
