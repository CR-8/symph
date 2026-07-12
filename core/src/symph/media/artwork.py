from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Any

from mutagen.flac import FLAC
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4
from mutagen.oggvorbis import OggVorbis
from PIL import Image


@dataclass
class ArtworkData:
    data: bytes
    mime_type: str
    width: int | None = None
    height: int | None = None
    checksum: str | None = None


def extract_artwork(mf: Any) -> ArtworkData | None:
    if isinstance(mf, MP3):
        return _extract_mp3_artwork(mf)
    if isinstance(mf, FLAC):
        return _extract_flac_artwork(mf)
    if isinstance(mf, OggVorbis):
        return _extract_vorbis_artwork(mf)
    if isinstance(mf, MP4):
        return _extract_mp4_artwork(mf)
    return None


def _extract_mp3_artwork(mf: MP3) -> ArtworkData | None:
    if mf.tags is None:
        return None
    for tag in mf.tags.values():
        if hasattr(tag, "data"):
            data = tag.data
            mime = getattr(tag, "mime", "image/jpeg") or "image/jpeg"
            return _make_artwork(data, mime)
        if hasattr(tag, "picture"):
            pic = tag.picture
            if pic and pic.data:
                return _make_artwork(pic.data, pic.mime or "image/jpeg")
    return None


def _extract_flac_artwork(mf: FLAC) -> ArtworkData | None:
    if mf.pictures:
        pic = mf.pictures[0]
        return _make_artwork(pic.data, pic.mime or "image/jpeg")
    return None


def _extract_vorbis_artwork(mf: OggVorbis) -> ArtworkData | None:
    pics = getattr(mf, "pictures", None)
    if pics:
        pic = pics[0]
        return _make_artwork(pic.data, pic.mime or "image/jpeg")
    return None


def _extract_mp4_artwork(mf: MP4) -> ArtworkData | None:
    if "covr" in mf and mf["covr"]:
        cover = mf["covr"][0]
        if isinstance(cover, bytes):
            data = bytes(cover)
            mime = _detect_image_mime(data)
            return _make_artwork(data, mime)
    return None


def _make_artwork(data: bytes, mime_type: str) -> ArtworkData | None:
    if not data:
        return None
    try:
        img = Image.open(io.BytesIO(data))
        width, height = img.size
    except Exception:
        width, height = None, None
    return ArtworkData(
        data=data,
        mime_type=mime_type,
        width=width,
        height=height,
    )


def _detect_image_mime(data: bytes) -> str:
    if data[:2] == b"\xff\xd8":
        return "image/jpeg"
    if data[:4] == b"\x89PNG":
        return "image/png"
    if data[:4] == b"RIFF":
        return "image/webp"
    return "image/jpeg"



