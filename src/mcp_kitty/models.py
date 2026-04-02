from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

SessionStatus = Literal["attached", "missing", "closed"]
SessionSource = Literal["attach", "spawn"]


class SessionRecord(BaseModel):
    session_id: str
    name: str
    kitty_window_id: int
    source: SessionSource
    status: SessionStatus = "attached"


class SessionSummary(BaseModel):
    session_id: str
    name: str
    kitty_window_id: int
    source: SessionSource
    status: SessionStatus

    @classmethod
    def from_record(cls, record: SessionRecord) -> "SessionSummary":
        return cls(
            session_id=record.session_id,
            name=record.name,
            kitty_window_id=record.kitty_window_id,
            source=record.source,
            status=record.status,
        )
