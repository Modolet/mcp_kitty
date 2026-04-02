from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path


class AuditLogger:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, action: str, **fields: object) -> None:
        reserved = {"event", "timestamp"}
        conflict = sorted(reserved.intersection(fields))
        if conflict:
            raise ValueError(f"reserved audit fields: {', '.join(conflict)}")

        entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event": action,
            **fields,
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False))
            handle.write("\n")
