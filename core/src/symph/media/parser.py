from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from mutagen import File as MutagenFile
from mutagen.flac import FLAC
from mutagen.mp3 import MP3
from mutagen.mp4 import MP4
from mutagen.oggvorbis import OggVorbis

from symph.media.artwork import ArtworkData
from symph.media.mime import is_audio, is_image, is_video


class UnsupportedMediaType(Exception):
    pass


@dataclass
class ParsedMedia:
    title: str
    media_type: str
    size: int
    mime_type: str
    duration: float | None = None
    bitrate: int | None = None
    sample_rate: int | None = None
    track_number: int | None = None
    disc_number: int | None = None
    artist: str | None = None
    album: str | None = None
    album_artist: str | None = None
    genre: str | None = None
    year: int | None = None
    composer: str | None = None
    isrc: str | None = None
    mb_track_id: str | None = None
    mb_album_id: str | None = None
    mb_artist_id: str | None = None
    lyrics: str | None = None
    label: str | None = None
    catalognum: str | None = None
    grouping: str | None = None
    bpm: int | None = None
    width: int | None = None
    height: int | None = None
    codec: str | None = None
    fps: float | None = None
    page_count: int | None = None
    artwork: ArtworkData | None = None
    extra: dict[str, Any] = field(default_factory=dict)


class AudioParser:
    TAG_MAP: dict[str, list[str]] = {
        "title": ["title", "titel"],
        "artist": ["artist", "artist_sort"],
        "album": ["album", "album_sort"],
        "album_artist": ["albumartist", "album_artist"],
        "genre": ["genre"],
        "year": ["date", "year", "originaldate", "originalyear"],
        "track_number": ["tracknumber", "track"],
        "disc_number": ["discnumber", "disc"],
        "total_tracks": ["totaltracks"],
        "composer": ["composer"],
        "bpm": ["bpm"],
        "isrc": ["isrc"],
        "mb_track_id": ["musicbrainz_trackid"],
        "mb_album_id": ["musicbrainz_albumid"],
        "mb_artist_id": ["musicbrainz_artistid"],
        "grouping": ["grouping"],
        "lyrics": ["lyrics", "unsyncedlyrics"],
        "label": ["organization", "label"],
        "catalognum": ["catalognumber"],
    }

    async def parse(self, path: Path) -> ParsedMedia:
        mf = MutagenFile(str(path))
        if mf is None:
            raise UnsupportedMediaType(f"Mutagen could not open {path}")

        tags = self._extract_tags(mf)
        tech = self._extract_technical(mf)
        artwork = self._try_extract_artwork(mf)

        return ParsedMedia(
            media_type="music.track",
            title=tags.get("title", path.stem),
            duration=tech.get("duration"),
            size=path.stat().st_size,
            mime_type=tech.get("mime_type", "audio/unknown"),
            bitrate=tech.get("bitrate"),
            sample_rate=tech.get("sample_rate"),
            track_number=tags.get("track_number"),
            disc_number=tags.get("disc_number"),
            artist=tags.get("artist"),
            album=tags.get("album"),
            album_artist=tags.get("album_artist"),
            genre=tags.get("genre"),
            year=tags.get("year"),
            composer=tags.get("composer"),
            isrc=tags.get("isrc"),
            mb_track_id=tags.get("mb_track_id"),
            mb_album_id=tags.get("mb_album_id"),
            mb_artist_id=tags.get("mb_artist_id"),
            lyrics=tags.get("lyrics"),
            label=tags.get("label"),
            grouping=tags.get("grouping"),
            bpm=tags.get("bpm"),
            artwork=artwork,
            extra=tags.get("_extra", {}),
        )

    def _extract_tags(self, mf: Any) -> dict[str, Any]:
        result: dict[str, Any] = {}
        extra: dict[str, Any] = {}
        seen_keys: set[str] = set()

        for target, candidates in self.TAG_MAP.items():
            for candidate in candidates:
                if candidate in seen_keys:
                    continue
                value = self._get_tag_value(mf, candidate)
                if value is not None:
                    result[target] = value
                    seen_keys.add(candidate)
                    break

        result["_extra"] = extra
        return result

    def _get_tag_value(self, mf: Any, key: str) -> Any:
        if isinstance(mf, MP4):
            return self._get_mp4_tag(mf, key)
        try:
            raw = mf.get(key, None)
            if raw is None:
                return None
            if isinstance(raw, list):
                return str(raw[0]) if raw else None
            return str(raw)
        except Exception:
            return None

    def _get_mp4_tag(self, mf: MP4, key: str) -> Any:
        mapping = {
            "title": "\xa9nam",
            "artist": "\xa9ART",
            "album": "\xa9alb",
            "album_artist": "aART",
            "genre": "\xa9gen",
            "year": "\xa9day",
            "track_number": "trkn",
            "disc_number": "disk",
            "composer": "\xa9wrt",
            "grouping": "\xa9grp",
            "label": "\xa9lab",
            "copyright": "cprt",
            "bpm": "tmpo",
            "isrc": "isrc",
        }
        mp4_key = mapping.get(key, key)
        if mp4_key not in mf:
            return None
        value = mf[mp4_key]
        if isinstance(value, list):
            if not value:
                return None
            val = value[0]
            if isinstance(val, tuple):
                return val[0]
            return val
        return value

    def _extract_technical(self, mf: Any) -> dict[str, Any]:
        info: dict[str, Any] = {}
        if hasattr(mf, "info") and mf.info is not None:
            i = mf.info
            if hasattr(i, "length") and i.length:
                info["duration"] = float(i.length)
            if hasattr(i, "bitrate") and i.bitrate:
                info["bitrate"] = int(i.bitrate)
            if hasattr(i, "sample_rate") and i.sample_rate:
                info["sample_rate"] = int(i.sample_rate)
        if isinstance(mf, MP3):
            info["mime_type"] = "audio/mpeg"
        elif isinstance(mf, FLAC):
            info["mime_type"] = "audio/flac"
            if hasattr(mf.info, "channels"):
                info["channels"] = mf.info.channels
            if hasattr(mf.info, "bits_per_sample"):
                info["bits_per_sample"] = mf.info.bits_per_sample
        elif isinstance(mf, OggVorbis):
            info["mime_type"] = "audio/ogg"
        elif isinstance(mf, MP4):
            info["mime_type"] = "audio/mp4"
        else:
            info["mime_type"] = "audio/unknown"
        return info

    def _try_extract_artwork(self, mf: Any) -> ArtworkData | None:
        try:
            from symph.media.artwork import extract_artwork
            return extract_artwork(mf)
        except Exception:
            return None


class VideoParser:
    async def parse(self, path: Path) -> ParsedMedia:
        probe = await self._ffprobe(path)
        fmt = probe.get("format", {})
        streams = probe.get("streams", [])
        video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

        file_size = self._safe_int(fmt.get("size"))
        if not file_size:
            try:
                file_size = path.stat().st_size
            except (FileNotFoundError, OSError):
                file_size = 0

        return ParsedMedia(
            media_type="video",
            title=fmt.get("tags", {}).get("title", path.stem),
            duration=self._safe_float(fmt.get("duration")),
            size=file_size,
            mime_type=fmt.get("format_name", "video/unknown"),
            width=self._safe_int(video_stream.get("width")) if video_stream else None,
            height=self._safe_int(video_stream.get("height")) if video_stream else None,
            codec=video_stream.get("codec_name") if video_stream else None,
            fps=self._safe_float(video_stream.get("r_frame_rate")) if video_stream else None,
            bitrate=self._safe_int(fmt.get("bit_rate")),
            sample_rate=self._safe_int(audio_stream.get("sample_rate")) if audio_stream else None,
        )

    async def _ffprobe(self, path: Path) -> dict[str, Any]:
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=30,
            )
            if result.returncode != 0:
                return {}
            return cast("dict[str, Any]", json.loads(result.stdout))
        except (subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError):
            return {}

    @staticmethod
    def _safe_float(value: Any) -> float | None:
        if value is None:
            return None
        try:
            result = float(value)
            if "/" in str(value):
                parts = str(value).split("/")
                if len(parts) == 2 and float(parts[1]) != 0:
                    result = float(parts[0]) / float(parts[1])
                else:
                    return None
            return result
        except (ValueError, ZeroDivisionError):
            return None

    @staticmethod
    def _safe_int(value: Any) -> int | None:
        if value is None:
            return None
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return None


class MediaParser:
    def __init__(self) -> None:
        self._audio = AudioParser()
        self._video = VideoParser()

    async def parse(self, path: Path, mime_type: str) -> ParsedMedia:
        if is_audio(mime_type):
            return await self._audio.parse(path)
        if is_video(mime_type):
            return await self._video.parse(path)
        if is_image(mime_type):
            return await self._parse_image(path)
        raise UnsupportedMediaType(f"No parser for {mime_type}")

    async def _parse_image(self, path: Path) -> ParsedMedia:
        try:
            file_size = path.stat().st_size
        except (FileNotFoundError, OSError):
            file_size = 0
        try:
            from PIL import Image as PILImage
            with PILImage.open(path) as img:
                return ParsedMedia(
                    media_type="image",
                    title=path.stem,
                    size=file_size,
                    mime_type=f"image/{img.format.lower()}" if img.format else "image/unknown",
                    width=img.width,
                    height=img.height,
                )
        except Exception:
            return ParsedMedia(
                media_type="image",
                title=path.stem,
                size=file_size,
                mime_type="image/unknown",
            )
