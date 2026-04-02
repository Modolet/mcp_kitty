from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from tempfile import gettempdir

from mcp.server.fastmcp import FastMCP

from mcp_kitty.kitty_client import KittyAtClient
from mcp_kitty.session_service import SessionService


@dataclass(frozen=True, slots=True)
class _ToolSpec:
    name: str


def _default_service() -> SessionService:
    runtime_dir = Path(gettempdir()) / "mcp-kitty"
    return SessionService(
        kitty_client=KittyAtClient(),
        store_path=runtime_dir / "sessions.json",
        audit_path=runtime_dir / "audit.log",
    )


def create_server(session_service: SessionService | None = None) -> FastMCP:
    service = session_service or _default_service()
    server = FastMCP("mcp-kitty")

    @server.tool(name="session_list")
    def session_list() -> list[dict[str, object]]:
        return [summary.model_dump() for summary in service.list_sessions()]

    @server.tool(name="session_attach")
    def session_attach(name: str, title: str | None = None) -> dict[str, object]:
        return service.attach_session(name=name, title=title).model_dump()

    @server.tool(name="session_spawn")
    def session_spawn(
        name: str,
        command: list[str] | None = None,
        title: str | None = None,
        cwd: str | None = None,
        keep_focus: bool = False,
        launch_type: str = "window",
    ) -> dict[str, object]:
        return service.spawn_session(
            name,
            *(command or ()),
            title=title,
            cwd=cwd,
            keep_focus=keep_focus,
            launch_type=launch_type,
        ).model_dump()

    @server.tool(name="session_send_text")
    def session_send_text(session_id: str, text: str) -> dict[str, object]:
        service.send_text(session_id, text)
        return {"session_id": session_id, "action": "session_send_text"}

    @server.tool(name="session_send_key")
    def session_send_key(session_id: str, key: str) -> dict[str, object]:
        service.send_key(session_id, key)
        return {"session_id": session_id, "action": "session_send_key"}

    @server.tool(name="session_capture")
    def session_capture(session_id: str) -> dict[str, object]:
        return {
            "session_id": session_id,
            "output": service.capture(session_id),
        }

    @server.tool(name="session_focus")
    def session_focus(session_id: str) -> dict[str, object]:
        service.focus(session_id)
        return {"session_id": session_id, "action": "session_focus"}

    @server.tool(name="session_close")
    def session_close(session_id: str, terminate: bool = False) -> dict[str, object]:
        service.close_session(session_id, terminate=terminate)
        return {
            "session_id": session_id,
            "action": "session_close",
            "terminate": terminate,
        }

    tool_names = [
        "session_list",
        "session_attach",
        "session_spawn",
        "session_send_text",
        "session_send_key",
        "session_capture",
        "session_focus",
        "session_close",
    ]
    server._tools = {name: _ToolSpec(name=name) for name in tool_names}
    return server
