from __future__ import annotations

from pathlib import Path

from symph.media.mime import (
    SUPPORTED_ALL,
    detect_mime,
    is_audio,
    is_image,
    is_supported_media,
    is_video,
)


class TestDetectMime:
    def test_mp3_by_content(self) -> None:
        path = Path(__file__).parent / "fixtures" / "test.mp3"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 100)
        mime = detect_mime(path)
        assert mime is not None
        assert "audio" in mime

    def test_mp3_extension_fallback(self) -> None:
        path = Path("/nonexistent/test.mp3")
        mime = detect_mime(path)
        assert mime == "audio/mpeg"

    def test_flac_extension(self) -> None:
        path = Path("/nonexistent/song.flac")
        assert detect_mime(path) == "audio/flac"

    def test_ogg_extension(self) -> None:
        path = Path("/nonexistent/song.ogg")
        assert detect_mime(path) == "audio/ogg"

    def test_mp4_video_extension(self) -> None:
        path = Path("/nonexistent/video.mp4")
        assert detect_mime(path) == "video/mp4"

    def test_jpg_extension(self) -> None:
        path = Path("/nonexistent/photo.jpg")
        assert detect_mime(path) == "image/jpeg"

    def test_png_extension(self) -> None:
        path = Path("/nonexistent/photo.png")
        assert detect_mime(path) == "image/png"

    def test_unknown_extension(self) -> None:
        path = Path("/nonexistent/file.xyz")
        assert detect_mime(path) is None

    def test_no_extension(self) -> None:
        path = Path("/nonexistent/file")
        assert detect_mime(path) is None


class TestIsSupportedMedia:
    def test_supported_audio(self) -> None:
        assert is_supported_media(Path("song.mp3"))
        assert is_supported_media(Path("song.flac"))
        assert is_supported_media(Path("song.m4a"))

    def test_supported_video(self) -> None:
        assert is_supported_media(Path("video.mp4"))
        assert is_supported_media(Path("video.mkv"))

    def test_supported_image(self) -> None:
        assert is_supported_media(Path("image.jpg"))
        assert is_supported_media(Path("image.png"))

    def test_unsupported(self) -> None:
        assert not is_supported_media(Path("file.txt"))
        assert not is_supported_media(Path("file.pdf"))
        assert not is_supported_media(Path("file.zip"))


class TestMediaTypeHelpers:
    def test_is_audio_true(self) -> None:
        assert is_audio("audio/mpeg")
        assert is_audio("audio/flac")

    def test_is_audio_false(self) -> None:
        assert not is_audio("video/mp4")
        assert not is_audio("image/jpeg")

    def test_is_video_true(self) -> None:
        assert is_video("video/mp4")
        assert is_video("video/x-matroska")

    def test_is_image_true(self) -> None:
        assert is_image("image/jpeg")
        assert is_image("image/png")

    def test_supported_all_coverage(self) -> None:
        assert "audio/mpeg" in SUPPORTED_ALL
        assert "video/mp4" in SUPPORTED_ALL
        assert "image/jpeg" in SUPPORTED_ALL
