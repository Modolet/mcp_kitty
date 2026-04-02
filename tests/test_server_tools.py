import asyncio

from mcp_kitty.main import create_server
from mcp_kitty.server import _default_service


def test_server_registers_expected_tools():
    server = create_server()
    tool_names = {tool.name for tool in asyncio.run(server.list_tools())}

    assert tool_names == {
        "session_list",
        "session_attach",
        "session_spawn",
        "session_send_text",
        "session_send_key",
        "session_capture",
        "session_focus",
        "session_close",
    }


def test_default_service_uses_explicit_remote_address(monkeypatch, tmp_path):
    monkeypatch.setenv("MCP_KITTY_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("MCP_KITTY_TO", "unix:/tmp/kitty.sock")

    service = _default_service()

    assert service.kitty_client.to == "unix:/tmp/kitty.sock"
