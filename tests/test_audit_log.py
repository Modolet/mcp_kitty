import json

import pytest

from mcp_kitty.audit_log import AuditLogger


def test_append_audit_event(tmp_path):
    logger = AuditLogger(tmp_path / "audit.log")
    logger.write("session_attach", session_id="sess-1")

    content = (tmp_path / "audit.log").read_text().strip()
    entry = json.loads(content)
    assert entry["event"] == "session_attach"
    assert entry["session_id"] == "sess-1"
    assert "timestamp" in entry


def test_reserved_fields_are_rejected(tmp_path):
    logger = AuditLogger(tmp_path / "audit.log")

    with pytest.raises(ValueError, match="reserved"):
        logger.write("session_attach", event="override", timestamp="override")
