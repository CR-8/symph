from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from symph.media.hasher import ContentHasher
from symph.media.mime import detect_mime, is_supported_media
from symph.media.parser import MediaParser, ParsedMedia


@dataclass
class FileScanResult:
    path: Path
    mime_type: str | None
    fast_hash: str
    full_hash: str
    parsed: ParsedMedia | None = None
    error: str | None = None


@dataclass
class ScanResult:
    library_id: str
    library_path: Path
    files_scanned: int = 0
    new_files: int = 0
    updated_files: int = 0
    unchanged_files: int = 0
    errors: int = 0
    results: list[FileScanResult] = field(default_factory=list)


class Scanner:
    def __init__(self, media_parser: MediaParser | None = None) -> None:
        self._parser = media_parser or MediaParser()
        self._hasher = ContentHasher()

    async def scan_directory(
        self,
        library_path: Path,
        library_id: str,
        recursive: bool = True,
    ) -> ScanResult:
        library_path = library_path.expanduser().resolve()
        result = ScanResult(library_id=library_id, library_path=library_path)

        walker = library_path.rglob("*") if recursive else library_path.glob("*")
        for entry in walker:
            if not entry.is_file():
                continue
            if not is_supported_media(entry):
                continue

            result.files_scanned += 1
            scan_result = await self._scan_file(entry)
            result.results.append(scan_result)

            if scan_result.error:
                result.errors += 1
            elif scan_result.parsed is not None:
                result.new_files += 1

        return result

    async def scan_file(self, path: Path) -> FileScanResult:
        return await self._scan_file(path)

    async def _scan_file(self, path: Path) -> FileScanResult:
        try:
            mime_type = detect_mime(path)
            if mime_type is None:
                return FileScanResult(
                    path=path, mime_type=None,
                    fast_hash="", full_hash="",
                    error="Could not detect MIME type",
                )

            fast_hash = self._hasher.fast_hash(path)
            full_hash = await self._hasher.full_hash(path)

            parsed: ParsedMedia | None = None
            parse_error: str | None = None
            try:
                parsed = await self._parser.parse(path, mime_type)
            except Exception as e:
                parse_error = str(e)

            return FileScanResult(
                path=path,
                mime_type=mime_type,
                fast_hash=fast_hash,
                full_hash=full_hash,
                parsed=parsed,
                error=parse_error,
            )
        except Exception as e:
            return FileScanResult(
                path=path,
                mime_type=None,
                fast_hash="",
                full_hash="",
                error=str(e),
            )
