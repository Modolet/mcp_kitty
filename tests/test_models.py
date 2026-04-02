from mcp_kitty.errors import (
    KittyControlError,
    SessionNotFoundError,
    WindowMatchAmbiguousError,
    WindowNotFoundError,
)
from mcp_kitty.models import SessionRecord, SessionSummary


def test_session_record_defaults():
    record = SessionRecord(
        session_id="sess-1",
        name="router-console",
        kitty_window_id=42,
        source="attach",
    )
    assert record.status == "attached"


def test_session_summary_uses_session_fields():
    record = SessionRecord(
        session_id="sess-2",
        name="device-shell",
        kitty_window_id=7,
        source="spawn",
        status="missing",
    )

    summary = SessionSummary.from_record(record)

    assert summary.session_id == "sess-2"
    assert summary.name == "device-shell"
    assert summary.kitty_window_id == 7
    assert summary.status == "missing"


def test_error_codes_are_stable():
    assert SessionNotFoundError.code == "session_not_found"
    assert WindowNotFoundError.code == "window_not_found"
    assert WindowMatchAmbiguousError.code == "window_match_ambiguous"
    assert KittyControlError.code == "kitty_control_error"
