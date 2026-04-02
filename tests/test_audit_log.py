from mcp_kitty.audit_log import AuditLogger


def test_append_audit_event(tmp_path):
    logger = AuditLogger(tmp_path / "audit.log")
    logger.write("session_attach", session_id="sess-1")

    content = (tmp_path / "audit.log").read_text()
    assert "session_attach" in content
    assert '"timestamp"' in content
