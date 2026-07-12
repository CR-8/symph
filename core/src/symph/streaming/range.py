from __future__ import annotations

import re
from collections.abc import Sequence

_RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


class Range:
    def __init__(self, start: int | None, end: int | None) -> None:
        self.start = start
        self.end = end

    def __repr__(self) -> str:
        return f"Range({self.start}, {self.end})"

    def _resolve(self, total: int) -> tuple[int, int]:
        if self.start is None and self.end is not None:
            s = total - self.end
            e = total - 1
        elif self.start is not None and self.end is None:
            s = self.start
            e = total - 1
        elif self.start is not None and self.end is not None:
            s = self.start
            e = self.end
        else:
            s = 0
            e = total - 1
        return s, e

    def to_content_range(self, total: int) -> str:
        s, e = self._resolve(total)
        return f"bytes {s}-{e}/{total}"

    def length(self, total: int) -> int:
        s, e = self._resolve(total)
        return e - s + 1


def parse_range_header(header: str | None, total: int) -> Sequence[Range] | None:
    if not header:
        return None
    m = _RANGE_RE.match(header)
    if not m:
        return None
    raw_start, raw_end = m.group(1), m.group(2)
    start = int(raw_start) if raw_start else None
    end = int(raw_end) if raw_end else None

    if start is not None and end is not None:
        if start > end or start >= total:
            return []

    if start is not None and start >= total:
        return []

    return [Range(start, end)]


def is_range_not_satisfiable(ranges: Sequence[Range] | None) -> bool:
    return ranges is not None and len(ranges) == 0
