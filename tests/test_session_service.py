from pathlib import Path

import pytest

from mcp_kitty.errors import WindowMatchAmbiguousError, WindowNotFoundError
from mcp_kitty.kitty_client import KittyWindowMatch
from mcp_kitty.models import SessionRecord
from mcp_kitty.session_service import SessionService


class FakeKittyClient:
    def __init__(
        self,
        windows: list[KittyWindowMatch] | None = None,
        launch_window_id: int = 42,
    ) -> None:
        self.windows = windows or []
        self.launch_window_id = launch_window_id
        self.sent_text: list[tuple[int, str]] = []
        self.sent_keys: list[tuple[int, str]] = []
        self.captured: list[tuple[int, str]] = []
        self.focused: list[int] = []
        self.closed: list[int] = []
        self.launched: list[tuple[tuple[str, ...], dict[str, object]]] = []

    def list_windows(self) -> list[KittyWindowMatch]:
        return list(self.windows)

    def launch(self, *command: str, **kwargs: object) -> int:
        self.launched.append((command, kwargs))
        return self.launch_window_id

    def send_text(self, window_id: int, text: str) -> None:
        self.sent_text.append((window_id, text))

    def send_key(self, window_id: int, key: str) -> None:
        self.sent_keys.append((window_id, key))

    def capture(self, window_id: int, extent: str = "screen") -> str:
        self.captured.append((window_id, extent))
        return f"captured:{window_id}:{extent}"

    def focus(self, window_id: int) -> None:
        self.focused.append(window_id)

    def close_window(self, window_id: int) -> None:
        self.closed.append(window_id)


def test_list_sessions_empty(tmp_path: Path):
    service = SessionService(
        kitty_client=FakeKittyClient(),
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )
    assert service.list_sessions() == []


def test_attach_session_requires_unique_match(tmp_path: Path):
    service = SessionService(
        kitty_client=FakeKittyClient(
            windows=[
                KittyWindowMatch(window_id=1, tab_id=1, title="router"),
                KittyWindowMatch(window_id=2, tab_id=1, title="router"),
            ]
        ),
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )

    with pytest.raises(WindowMatchAmbiguousError):
        service.attach_session(name="router", title="router")


def test_attach_session_requires_exact_title_match(tmp_path: Path):
    service = SessionService(
        kitty_client=FakeKittyClient(
            windows=[KittyWindowMatch(window_id=1, tab_id=1, title="router-1")]
        ),
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )

    with pytest.raises(WindowNotFoundError):
        service.attach_session(name="router", title="router")


def test_attach_session_rejects_empty_title_match(tmp_path: Path):
    service = SessionService(
        kitty_client=FakeKittyClient(
            windows=[KittyWindowMatch(window_id=1, tab_id=1, title="router")]
        ),
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )

    with pytest.raises(WindowNotFoundError):
        service.attach_session(name="router", title="")


def test_attach_session_registers_unique_match(tmp_path: Path):
    kitty_client = FakeKittyClient(
        windows=[KittyWindowMatch(window_id=7, tab_id=1, title="router")]
    )
    service = SessionService(
        kitty_client=kitty_client,
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )

    summary = service.attach_session(name="router", title="router")

    assert summary.kitty_window_id == 7
    assert summary.status == "attached"
    assert service.store.get(summary.session_id).name == "router"


def test_spawn_session_registers_launch(tmp_path: Path):
    kitty_client = FakeKittyClient()
    service = SessionService(
        kitty_client=kitty_client,
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )

    summary = service.spawn_session("device-shell", "adb", "shell", title="device-shell")

    assert summary.kitty_window_id == kitty_client.launch_window_id
    assert kitty_client.launched[0][0] == ("adb", "shell")
    assert service.store.get(summary.session_id).source == "spawn"


def test_session_actions_delegate_to_kitty_client(tmp_path: Path):
    kitty_client = FakeKittyClient(
        windows=[KittyWindowMatch(window_id=7, tab_id=1, title="device-shell")]
    )
    service = SessionService(
        kitty_client=kitty_client,
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )
    record = SessionRecord(
        session_id="sess-1",
        name="device-shell",
        kitty_window_id=7,
        source="spawn",
    )
    service.store.upsert(record)

    assert service.send_text("sess-1", "status") is None
    assert service.send_key("sess-1", "Enter") is None
    assert service.capture("sess-1") == "captured:7:screen"
    assert service.focus("sess-1") is None
    assert kitty_client.sent_text == [(7, "status")]
    assert kitty_client.sent_keys == [(7, "Enter")]
    assert kitty_client.captured == [(7, "screen")]
    assert kitty_client.focused == [7]


def test_send_text_marks_missing_window(tmp_path: Path):
    service = SessionService(
        kitty_client=FakeKittyClient(),
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )
    record = SessionRecord(
        session_id="sess-1",
        name="device-shell",
        kitty_window_id=7,
        source="spawn",
    )
    service.store.upsert(record)

    with pytest.raises(WindowNotFoundError):
        service.send_text("sess-1", "status")

    assert service.store.get("sess-1").status == "missing"


def test_close_session_can_terminate_window(tmp_path: Path):
    kitty_client = FakeKittyClient(
        windows=[KittyWindowMatch(window_id=7, tab_id=1, title="device-shell")]
    )
    service = SessionService(
        kitty_client=kitty_client,
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )
    record = SessionRecord(
        session_id="sess-1",
        name="device-shell",
        kitty_window_id=7,
        source="spawn",
    )
    service.store.upsert(record)

    service.close_session("sess-1", terminate=True)

    assert kitty_client.closed == [7]
    assert service.store.get("sess-1").status == "closed"
