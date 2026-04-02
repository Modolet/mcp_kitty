from mcp_kitty.main import create_server


def test_server_registers_expected_tools():
    server = create_server()
    tool_names = {tool.name for tool in server._tools.values()}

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
