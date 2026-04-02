from mcp.server.fastmcp import FastMCP


def create_server() -> FastMCP:
    return FastMCP("mcp-kitty")


def main() -> None:
    create_server().run()
