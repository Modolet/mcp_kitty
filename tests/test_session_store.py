from pathlib import Path

import pytest

from mcp_kitty.models import SessionRecord
from mcp_kitty.session_store import CorruptedSessionStoreError, SessionStore


def test_save_and_load_sessions(tmp_path: Path):
    store = SessionStore(tmp_path / "sessions.json")
    record = SessionRecord(
        session_id="sess-1",
        name="device-shell",
        kitty_window_id=7,
        source="spawn",
    )
    store.upsert(record)
    loaded = store.get("sess-1")
    assert loaded.kitty_window_id == 7


def test_list_sessions(tmp_path: Path):
    store = SessionStore(tmp_path / "sessions.json")
    store.upsert(
        SessionRecord(
            session_id="sess-1",
            name="device-shell",
            kitty_window_id=7,
            source="spawn",
        )
    )

    sessions = store.list_sessions()

    assert [session.session_id for session in sessions] == ["sess-1"]


def test_mark_missing_and_closed(tmp_path: Path):
    store = SessionStore(tmp_path / "sessions.json")
    store.upsert(
        SessionRecord(
            session_id="sess-1",
            name="device-shell",
            kitty_window_id=7,
            source="spawn",
        )
    )

    store.mark_missing("sess-1")
    assert store.get("sess-1").status == "missing"

    store.mark_closed("sess-1")
    assert store.get("sess-1").status == "closed"


def test_corrupted_store_raises_clear_error(tmp_path: Path):
    path = tmp_path / "sessions.json"
    path.write_text("not-json", encoding="utf-8")

    with pytest.raises(CorruptedSessionStoreError):
        SessionStore(path)


def test_invalid_session_payload_raises_clear_error(tmp_path: Path):
    path = tmp_path / "sessions.json"
    path.write_text(
        '{"sessions":[{"session_id":"sess-1","name":"device-shell"}]}',
        encoding="utf-8",
    )

    with pytest.raises(CorruptedSessionStoreError):
        SessionStore(path)


def test_duplicate_session_ids_raise_clear_error(tmp_path: Path):
    path = tmp_path / "sessions.json"
    path.write_text(
        '{"sessions":['
        '{"session_id":"sess-1","name":"device-shell","kitty_window_id":7,"source":"spawn"},'
        '{"session_id":"sess-1","name":"device-shell-2","kitty_window_id":8,"source":"spawn"}'
        "]}",
        encoding="utf-8",
    )

    with pytest.raises(CorruptedSessionStoreError):
        SessionStore(path)


def test_upsert_writes_atomically(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    path = tmp_path / "sessions.json"
    store = SessionStore(path)
    record = SessionRecord(
        session_id="sess-1",
        name="device-shell",
        kitty_window_id=7,
        source="spawn",
    )

    original_write_text = Path.write_text
    original_replace = Path.replace
    writes: list[Path] = []
    replaces: list[tuple[Path, Path]] = []

    def write_text_spy(self: Path, *args, **kwargs):
        writes.append(self)
        if self == path:
            raise AssertionError("target file must not be written directly")
        return original_write_text(self, *args, **kwargs)

    def replace_spy(self: Path, target: Path):
        replaces.append((self, target))
        return original_replace(self, target)

    monkeypatch.setattr(Path, "write_text", write_text_spy)
    monkeypatch.setattr(Path, "replace", replace_spy)

    store.upsert(record)

    assert path.exists()
    assert store.get("sess-1").kitty_window_id == 7
    assert writes[0] != path
    assert replaces
