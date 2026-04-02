from mcp.server.fastmcp import FastMCP

from mcp_kitty.main import create_server


def test_create_server():
    server = create_server()
    assert isinstance(server, FastMCP)
    assert server.name == "mcp-kitty"
