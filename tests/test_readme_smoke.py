from pathlib import Path


def test_readme_mentions_session_tools():
    content = Path("README.md").read_text(encoding="utf-8")
    assert "session_attach" in content
