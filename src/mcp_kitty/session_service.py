from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from mcp_kitty.audit_log import AuditLogger
from mcp_kitty.errors import (
    SessionNotFoundError,
    WindowMatchAmbiguousError,
    WindowNotFoundError,
)
from mcp_kitty.kitty_client import KittyClient
from mcp_kitty.models import SessionRecord, SessionSummary
from mcp_kitty.session_store import SessionStore


class SessionService:
    def __init__(
        self,
        kitty_client: KittyClient,
        store_path: Path,
        audit_path: Path,
    ) -> None:
        self.kitty_client = kitty_client
        self.store = SessionStore(Path(store_path))
        self.audit_log = AuditLogger(Path(audit_path))

    def list_sessions(self) -> list[SessionSummary]:
        return [SessionSummary.from_record(record) for record in self.store.list_sessions()]

    def attach_session(self, name: str, title: str | None = None) -> SessionSummary:
        matches = self._match_windows(title)
        if not matches:
            raise WindowNotFoundError(f"no kitty window matches {title!r}")
        if len(matches) > 1:
            raise WindowMatchAmbiguousError(f"multiple kitty windows match {title!r}")

        window = matches[0]
        record = SessionRecord(
            session_id=self._new_session_id(),
            name=name,
            kitty_window_id=window.window_id,
            source="attach",
        )
        self.store.upsert(record)
        self.audit_log.write(
            "session_attach",
            session_id=record.session_id,
            name=name,
            window_id=window.window_id,
        )
        return SessionSummary.from_record(record)

    def spawn_session(
        self,
        name: str,
        *command: str,
        title: str | None = None,
        cwd: str | None = None,
        keep_focus: bool = False,
        launch_type: str = "window",
    ) -> SessionSummary:
        window_id = self.kitty_client.launch(
            *command,
            title=title or name,
            cwd=cwd,
            keep_focus=keep_focus,
            launch_type=launch_type,
        )
        record = SessionRecord(
            session_id=self._new_session_id(),
            name=name,
            kitty_window_id=window_id,
            source="spawn",
        )
        self.store.upsert(record)
        self.audit_log.write(
            "session_spawn",
            session_id=record.session_id,
            name=name,
            window_id=window_id,
            command=list(command),
        )
        return SessionSummary.from_record(record)

    def send_text(self, session_id: str, text: str) -> None:
        record = self._require_open_session(session_id)
        window_id = self._require_window(record)
        self.kitty_client.send_text(window_id, text)
        self.audit_log.write(
            "session_send_text",
            session_id=session_id,
            window_id=window_id,
            text_len=len(text),
        )

    def send_key(self, session_id: str, key: str) -> None:
        record = self._require_open_session(session_id)
        window_id = self._require_window(record)
        self.kitty_client.send_key(window_id, key)
        self.audit_log.write(
            "session_send_key",
            session_id=session_id,
            window_id=window_id,
            key=key,
        )

    def capture(self, session_id: str, lines: int = 50) -> str:
        record = self._require_open_session(session_id)
        window_id = self._require_window(record)
        output = self.kitty_client.capture(window_id, extent="screen")
        self.audit_log.write(
            "session_capture",
            session_id=session_id,
            window_id=window_id,
            lines=lines,
        )
        return output

    def focus(self, session_id: str) -> None:
        record = self._require_open_session(session_id)
        window_id = self._require_window(record)
        self.kitty_client.focus(window_id)
        self.audit_log.write(
            "session_focus",
            session_id=session_id,
            window_id=window_id,
        )

    def close_session(self, session_id: str, terminate: bool = False) -> None:
        record = self._require_session(session_id)
        if terminate:
            window_id = self._require_window(record)
            self.kitty_client.close_window(window_id)
            self.audit_log.write(
                "session_close",
                session_id=session_id,
                window_id=window_id,
                terminate=True,
            )
        else:
            self.audit_log.write(
                "session_close",
                session_id=session_id,
                window_id=record.kitty_window_id,
                terminate=False,
            )
        self.store.mark_closed(session_id)

    def _require_session(self, session_id: str) -> SessionRecord:
        record = self.store.get(session_id)
        if record.status == "closed":
            raise SessionNotFoundError(f"session {session_id} is closed")
        return record

    def _require_open_session(self, session_id: str) -> SessionRecord:
        return self._require_session(session_id)

    def _require_window(self, record: SessionRecord) -> int:
        window_id = record.kitty_window_id
        if not any(match.window_id == window_id for match in self.kitty_client.list_windows()):
            self.store.mark_missing(record.session_id)
            raise WindowNotFoundError(
                f"kitty window {window_id} for session {record.session_id} not found"
            )
        return window_id

    def _match_windows(self, title: str | None) -> list:
        windows = self.kitty_client.list_windows()
        if title is None:
            return windows
        return [window for window in windows if title in window.title or window.title in title]

    def _new_session_id(self) -> str:
        return f"sess-{uuid4().hex}"
