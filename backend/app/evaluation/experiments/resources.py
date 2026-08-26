from __future__ import annotations

import resource
from dataclasses import dataclass
from typing import Any


@dataclass
class ResourceSample:
    max_rss_kb: int | None
    status: str
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_rss_kb": self.max_rss_kb,
            "status": self.status,
            "note": self.note,
        }


def sample_max_rss_kb() -> ResourceSample:
    """Best-effort process max RSS via stdlib resource (Unix)."""
    try:
        usage = resource.getrusage(resource.RUSAGE_SELF)
        # ru_maxrss is kilobytes on Linux, bytes on macOS.
        rss = int(usage.ru_maxrss)
        return ResourceSample(
            max_rss_kb=rss,
            status="measured",
            note="ru_maxrss units are platform-dependent (KB on Linux, bytes on macOS)",
        )
    except Exception as exc:  # noqa: BLE001
        return ResourceSample(
            max_rss_kb=None,
            status="unavailable",
            note=str(exc),
        )
