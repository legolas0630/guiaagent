from guiaagent.tools import execute_tool


def test_write_requires_approval(tmp_path):
    blocked = execute_tool(
        "guia_write_file",
        {"path": "notes.txt", "content": "hello"},
        workspace_root=tmp_path,
    )
    assert blocked["ok"] is False
    assert "approval" in blocked["error"].lower()

    allowed = execute_tool(
        "guia_write_file",
        {"path": "notes.txt", "content": "hello"},
        workspace_root=tmp_path,
        approved=True,
    )
    assert allowed["ok"] is True
    assert (tmp_path / "notes.txt").read_text(encoding="utf-8") == "hello"


def test_write_file_returns_diff(tmp_path):
    created = execute_tool(
        "guia_write_file",
        {"path": "notes.txt", "content": "hello\nworld"},
        workspace_root=tmp_path,
        approved=True,
    )
    assert created["ok"] is True
    write = created["result"]
    assert write["created"] is True
    assert "+hello" in write["diff"]
    assert "+world" in write["diff"]

    updated = execute_tool(
        "guia_write_file",
        {"path": "notes.txt", "content": "hello\nthere"},
        workspace_root=tmp_path,
        approved=True,
    )
    assert updated["ok"] is True
    write = updated["result"]
    assert write["created"] is False
    assert "-world" in write["diff"]
    assert "+there" in write["diff"]