from pathlib import Path

from guiaagent.mcp import MCPClient


def test_stdio_mcp_list_and_call():
    server = {
        "command": "python",
        "args": [str(Path(__file__).with_name("fake_mcp_server.py"))],
        "env": {},
        "url": None,
        "enabled": True,
    }
    client = MCPClient(server)
    try:
        tools = client.list_tools()
        assert [tool["name"] for tool in tools] == ["echo"]
        result = client.call_tool("echo", {"text": "hola"})
        assert result["content"] == "hola"
    finally:
        client.close()