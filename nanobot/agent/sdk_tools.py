"""SDK MCP tool wrappers for nanobot-specific tools.

Wraps nanobot Tool instances as in-process SDK MCP servers so they can be
used by the Claude Agent SDK alongside Claude Code's built-in tools.
"""

from typing import Any

from claude_agent_sdk import SdkMcpTool, create_sdk_mcp_server, McpSdkServerConfig

from nanobot.agent.tools.base import Tool


def wrap_tool(nanobot_tool: Tool) -> SdkMcpTool:
    """Wrap a nanobot Tool as an SdkMcpTool."""
    t = nanobot_tool  # capture for closure

    async def handler(args: dict[str, Any]) -> dict[str, Any]:
        result = await t.execute(**args)
        return {"content": [{"type": "text", "text": str(result)}]}

    return SdkMcpTool(
        name=t.name,
        description=t.description,
        input_schema=t.parameters,
        handler=handler,
    )


def create_nanobot_mcp_server(*tools: Tool | None) -> McpSdkServerConfig:
    """Create an in-process MCP server from nanobot tools.

    Args:
        *tools: Nanobot Tool instances to expose. None values are filtered out.

    Returns:
        SDK MCP server config ready for ClaudeAgentOptions.mcp_servers.
    """
    sdk_tools = [wrap_tool(t) for t in tools if t is not None]
    return create_sdk_mcp_server("nanobot", tools=sdk_tools)
