from mcp_kitty.main import create_server


def test_create_server():
    server = create_server()
    assert server is not None
