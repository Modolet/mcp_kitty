import json
from dataclasses import asdict

from mcp_kitty.kitty_client import KittyAtClient, KittyWindowMatch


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

    def fake_run(command, check, capture_output, text, input=None):
        captured_commands.append(command)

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
        "send-text",
        "--match",
        "id:42",
        "hello",
    ]
    assert captured_commands[2] == [
        "kitty",
        "@",
        "send-key",
        "--match",
        "id:42",
        "enter",
    ]
    assert captured_commands[3] == [
        "kitty",
        "@",
        "get-text",
        "--match",
        "id:42",
        "--extent",
        "screen",
    ]
    assert captured_commands[4] == [
        "kitty",
        "@",
        "focus-window",
        "--match",
        "id:42",
    ]
    assert captured_commands[5] == [
        "kitty",
        "@",
        "close-window",
        "--match",
        "id:42",
    ]
