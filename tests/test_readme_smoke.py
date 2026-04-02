from pathlib import Path


def test_readme_mentions_session_tools():
    content = Path("README.md").read_text(encoding="utf-8")
    assert "session_attach" in content
    assert "session_send_text" in content


def test_readme_describes_current_limits():
    content = Path("README.md").read_text(encoding="utf-8")
    assert "不会自动回车" in content
    assert "session_send_key" in content
    assert "Enter" in content
    assert "MCP_KITTY_STATE_DIR" in content
    assert "~/.local/state/mcp-kitty" in content
    assert "MCP_KITTY_TO" in content
    assert "可用 TTY" in content
    assert "显式 socket" in content
    assert "CLI 能导入并退出" in content
    assert "工具定义可枚举" in content
    assert "fastfetch" in content
    assert "输出" in content
