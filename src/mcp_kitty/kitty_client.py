from __future__ import annotations

import json
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from mcp_kitty.errors import KittyControlError


@dataclass(frozen=True, slots=True)
class KittyWindowMatch:
    window_id: int
    tab_id: int | None
    title: str


class KittyClient(ABC):
    @abstractmethod
    def list_windows(self) -> list[KittyWindowMatch]:
        raise NotImplementedError

    @abstractmethod
    def launch(
        self,
        *command: str,
        title: str | None = None,
        cwd: str | None = None,
        keep_focus: bool = False,
        launch_type: str = "window",
    ) -> int:
        raise NotImplementedError

    @abstractmethod
    def send_text(self, window_id: int, text: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def send_key(self, window_id: int, key: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def capture(self, window_id: int, extent: str = "screen") -> str:
        raise NotImplementedError

    @abstractmethod
    def focus(self, window_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def close_window(self, window_id: int) -> None:
        raise NotImplementedError


class KittyAtClient(KittyClient):
    def __init__(self, executable: str = "kitty", to: str | None = None) -> None:
        self.executable = executable
        self.to = to

    def list_windows(self) -> list[KittyWindowMatch]:
        payload = self._run("ls")
        try:
            data = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise KittyControlError("kitty ls returned invalid JSON") from exc
        return list(self._iter_windows(data))

    def launch(
        self,
        *command: str,
        title: str | None = None,
        cwd: str | None = None,
        keep_focus: bool = False,
        launch_type: str = "window",
    ) -> int:
        args = ["launch"]
        if launch_type != "window":
            args.extend(["--type", launch_type])
        if title is not None:
            args.extend(["--window-title", title])
        if cwd is not None:
            args.extend(["--cwd", cwd])
        if keep_focus:
            args.append("--keep-focus")
        args.extend(command)
        output = self._run(*args).strip()
        try:
            return int(output)
        except ValueError as exc:
            raise KittyControlError("kitty launch returned an invalid window id") from exc

    def send_text(self, window_id: int, text: str) -> None:
        self._require_window(window_id)
        self._run("send-text", "--match", self._window_match(window_id), text)

    def send_key(self, window_id: int, key: str) -> None:
        self._run("send-key", "--match", self._window_match(window_id), key)

    def capture(self, window_id: int, extent: str = "screen") -> str:
        return self._run(
            "get-text",
            "--match",
            self._window_match(window_id),
            "--extent",
            extent,
        )

    def focus(self, window_id: int) -> None:
        self._run("focus-window", "--match", self._window_match(window_id))

    def close_window(self, window_id: int) -> None:
        self._run("close-window", "--match", self._window_match(window_id))

    def _run(self, *args: str) -> str:
        command = [self.executable, "@"]
        if self.to:
            command.extend(["--to", self.to])
        command.extend(args)
        try:
            completed = subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
            )
        except FileNotFoundError as exc:
            raise KittyControlError(
                f"{self._format_command(command)} failed: {exc}"
            ) from exc
        except subprocess.CalledProcessError as exc:
            stderr = (exc.stderr or exc.output or "").strip()
            detail = f": {stderr}" if stderr else ""
            raise KittyControlError(
                f"{self._format_command(command)} failed{detail}"
            ) from exc
        return completed.stdout

    def _window_match(self, window_id: int) -> str:
        return f"id:{window_id}"

    def _require_window(self, window_id: int) -> None:
        if not any(match.window_id == window_id for match in self.list_windows()):
            raise KittyControlError(
                f"{self._format_command([self.executable, '@', 'send-text'])} "
                f"target window {window_id} not found"
            )

    def _format_command(self, command: list[str]) -> str:
        return " ".join(command)

    def _iter_windows(self, payload: Any, tab_id: int | None = None):
        if isinstance(payload, list):
            for item in payload:
                yield from self._iter_windows(item, tab_id=tab_id)
            return

        if not isinstance(payload, dict):
            return

        if "tabs" in payload and isinstance(payload["tabs"], list):
            for tab in payload["tabs"]:
                yield from self._iter_windows(tab)
            return

        if "windows" in payload and isinstance(payload["windows"], list):
            next_tab_id = payload.get("id") if isinstance(payload.get("id"), int) else tab_id
            for window in payload["windows"]:
                yield from self._iter_windows(window, tab_id=next_tab_id)
            return

        window_id = payload.get("id")
        if isinstance(window_id, int):
            title = payload.get("title")
            if not isinstance(title, str):
                title = ""
            yield KittyWindowMatch(window_id=window_id, tab_id=tab_id, title=title)
