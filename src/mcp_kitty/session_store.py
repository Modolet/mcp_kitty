from __future__ import annotations

import json
import tempfile
from pathlib import Path

from mcp_kitty.errors import SessionNotFoundError
from mcp_kitty.models import SessionRecord
from pydantic import ValidationError


class CorruptedSessionStoreError(Exception):
    pass


class SessionStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            self._load()

    def list_sessions(self) -> list[SessionRecord]:
        return list(self._load().values())

    def get(self, session_id: str) -> SessionRecord:
        sessions = self._load()
        try:
            return sessions[session_id]
        except KeyError as exc:
            raise SessionNotFoundError from exc

    def upsert(self, record: SessionRecord) -> None:
        sessions = self._load()
        sessions[record.session_id] = record
        self._save(sessions)

    def mark_missing(self, session_id: str) -> None:
        self._update_status(session_id, "missing")

    def mark_closed(self, session_id: str) -> None:
        self._update_status(session_id, "closed")

    def _update_status(self, session_id: str, status: str) -> None:
        sessions = self._load()
        try:
            record = sessions[session_id]
        except KeyError as exc:
            raise SessionNotFoundError from exc
        sessions[session_id] = record.model_copy(update={"status": status})
        self._save(sessions)

    def _load(self) -> dict[str, SessionRecord]:
        if not self.path.exists():
            return {}

        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CorruptedSessionStoreError("Session store JSON is invalid") from exc

        if not isinstance(raw, dict):
            raise CorruptedSessionStoreError("Session store root must be a JSON object")

        sessions_data = raw.get("sessions", [])
        if not isinstance(sessions_data, list):
            raise CorruptedSessionStoreError("Session store sessions must be a list")

        sessions: dict[str, SessionRecord] = {}
        for item in sessions_data:
            if not isinstance(item, dict):
                raise CorruptedSessionStoreError("Session store entry must be a JSON object")
            try:
                record = SessionRecord.model_validate(item)
            except ValidationError as exc:
                raise CorruptedSessionStoreError("Session store entry is invalid") from exc
            if record.session_id in sessions:
                raise CorruptedSessionStoreError("Session store contains duplicate session_id")
            sessions[record.session_id] = record
        return sessions

    def _save(self, sessions: dict[str, SessionRecord]) -> None:
        payload = {"sessions": [record.model_dump() for record in sessions.values()]}
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=self.path.parent,
            prefix=f".{self.path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            temp_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

        try:
            temp_path.replace(self.path)
        finally:
            if temp_path.exists() and temp_path != self.path:
                temp_path.unlink()
