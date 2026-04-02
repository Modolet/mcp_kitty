import json
import subprocess
from dataclasses import asdict

import pytest

from mcp_kitty.kitty_client import KittyAtClient, KittyWindowMatch
from mcp_kitty.errors import KittyControlError


def test_window_match_model():
    match = KittyWindowMatch(window_id=5, tab_id=1, title="router")
    assert match.window_id == 5


def test_list_windows_flattens_tree(monkeypatch):
    captured_commands: list[list[str]] = []
    payload = [
        {
            "id": 1,
            "tabs": [
                {
                    "id": 11,
                    "title": "main",
                    "windows": [
                        {"id": 101, "title": "router"},
                        {"id": 102, "title": "console"},
                    ],
                }
            ],
        }
    ]

    def fake_run(command, check, capture_output, text, input=None):
        captured_commands.append(command)

        class Result:
            stdout = json.dumps(payload)

        return Result()

    monkeypatch.setattr("mcp_kitty.kitty_client.subprocess.run", fake_run)

    client = KittyAtClient()
    windows = client.list_windows()

    assert captured_commands == [["kitty", "@", "ls"]]
    assert [asdict(window) for window in windows] == [
        {"window_id": 101, "tab_id": 11, "title": "router"},
        {"window_id": 102, "tab_id": 11, "title": "console"},
    ]


def test_launch_and_window_commands_use_expected_kitty_match(monkeypatch):
    captured_commands: list[list[str]] = []
    payload = [{"id": 1, "tabs": [{"id": 11, "windows": [{"id": 42, "title": "router"}]}]}]

    def fake_run(command, check, capture_output, text, input=None):
        captured_commands.append(command)

        if command[:3] == ["kitty", "@", "ls"]:
            class Result:
                stdout = json.dumps(payload)

            return Result()

        class Result:
            stdout = "42\n"

        return Result()

    monkeypatch.setattr("mcp_kitty.kitty_client.subprocess.run", fake_run)

    client = KittyAtClient()
    window_id = client.launch(
        "bash",
        title="router",
        cwd="/tmp",
        keep_focus=True,
    )
    client.send_text(42, "hello")
    client.send_key(42, "enter")
    client.capture(42)
    client.focus(42)
    client.close_window(42)

    assert window_id == 42
    assert captured_commands[0] == [
        "kitty",
        "@",
        "launch",
        "--window-title",
        "router",
        "--cwd",
        "/tmp",
        "--keep-focus",
        "bash",
    ]
    assert captured_commands[1] == [
        "kitty",
        "@",
        "ls",
    ]
    assert captured_commands[2] == [
        "kitty",
        "@",
        "send-text",
        "--match",
        "id:42",
        "hello",
    ]
    assert captured_commands[3] == [
        "kitty",
        "@",
        "send-key",
        "--match",
        "id:42",
        "enter",
    ]
    assert captured_commands[4] == [
        "kitty",
        "@",
        "get-text",
        "--match",
        "id:42",
        "--extent",
        "screen",
    ]
    assert captured_commands[5] == [
        "kitty",
        "@",
        "focus-window",
        "--match",
        "id:42",
    ]
    assert captured_commands[6] == [
        "kitty",
        "@",
        "close-window",
        "--match",
        "id:42",
    ]


def test_send_text_checks_window_exists(monkeypatch):
    captured_commands: list[list[str]] = []
    payload = [{"id": 1, "tabs": []}]

    def fake_run(command, check, capture_output, text, input=None):
        captured_commands.append(command)

        class Result:
            stdout = json.dumps(payload)

        return Result()

    monkeypatch.setattr("mcp_kitty.kitty_client.subprocess.run", fake_run)

    client = KittyAtClient()

    with pytest.raises(KittyControlError, match="window 42 not found"):
        client.send_text(42, "hello")

    assert captured_commands == [["kitty", "@", "ls"]]


def test_run_wraps_missing_binary(monkeypatch):
    def fake_run(command, check, capture_output, text, input=None):
        raise FileNotFoundError("kitty not found")

    monkeypatch.setattr("mcp_kitty.kitty_client.subprocess.run", fake_run)

    client = KittyAtClient()

    with pytest.raises(KittyControlError, match=r"kitty @ launch.*kitty not found"):
        client.launch("bash")


def test_run_includes_stderr_context(monkeypatch):
    def fake_run(command, check, capture_output, text, input=None):
        raise subprocess.CalledProcessError(
            returncode=1,
            cmd=command,
            output="",
            stderr="window not found",
        )

    monkeypatch.setattr("mcp_kitty.kitty_client.subprocess.run", fake_run)

    client = KittyAtClient()

    with pytest.raises(KittyControlError, match=r"kitty @ send-key.*window not found"):
        client.send_key(42, "enter")


def test_client_uses_explicit_to_address(monkeypatch):
    captured_commands: list[list[str]] = []
    payload = [{"id": 1, "tabs": [{"id": 11, "windows": [{"id": 42, "title": "router"}]}]}]

    def fake_run(command, check, capture_output, text, input=None):
        captured_commands.append(command)

        class Result:
            stdout = json.dumps(payload)

        return Result()

    monkeypatch.setattr("mcp_kitty.kitty_client.subprocess.run", fake_run)

    client = KittyAtClient(to="unix:/tmp/kitty.sock")
    client.list_windows()

    assert captured_commands == [["kitty", "@", "--to", "unix:/tmp/kitty.sock", "ls"]]
