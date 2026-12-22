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