
"""
Laboratory Work No. 5.2
MCP Protocol Client

Connects to the marketing MCP server,
discovers tools, and executes tool calls.
"""

import asyncio
import json
import sys
import os

from pathlib import Path
from contextlib import asynccontextmanager



from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


BASE_DIR = Path(__file__).resolve().parent

SERVER_PATH = BASE_DIR / "mcp_server.py"


# ==================================================
# MCP Session Management
# ==================================================

@asynccontextmanager
async def connect_to_server():

    server_parameters = StdioServerParameters(
    command=sys.executable,
    args=[str(SERVER_PATH)],
    env={
        "DB_HOST": os.environ["DB_HOST"],
        "DB_PORT": os.environ["DB_PORT"],
        "DB_NAME": os.environ["DB_NAME"],
        "DB_USER": os.environ["DB_USER"],
        "DB_PASSWORD": os.environ["DB_PASSWORD"]
    }
)

    async with stdio_client(
        server_parameters
    ) as (read_stream, write_stream):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            yield session


# ==================================================
# Tool Discovery
# ==================================================

async def discover_tools(session):

    response = await session.list_tools()

    return [
        {
            "name": tool.name,
            "description": tool.description,
            "input_schema": tool.inputSchema
        }
        for tool in response.tools
    ]


# ==================================================
# Tool Execution
# ==================================================

async def execute_tool(
    session,
    tool_name,
    arguments=None
):

    response = await session.call_tool(
        tool_name,
        arguments=arguments or {}
    )

    if response.isError:

        errors = [
            item.text
            for item in response.content
            if hasattr(item, "text")
        ]

        raise RuntimeError(
            "\n".join(errors)
            or "MCP tool execution failed."
        )

    structured_content = getattr(
        response,
        "structuredContent",
        None
    )

    if structured_content is not None:
        return structured_content

    results = []

    for item in response.content:

        if hasattr(item, "text"):

            try:

                results.append(
                    json.loads(item.text)
                )

            except json.JSONDecodeError:

                results.append(item.text)

    if len(results) == 1:
        return results[0]

    return results


# ==================================================
# Demonstration
# ==================================================

async def main():

    print("=" * 65)
    print("AI MARKETING ASSISTANT")
    print("MCP PROTOCOL CLIENT")
    print("=" * 65)

    async with connect_to_server() as session:

        print("\nMCP connection established.")

        tools = await discover_tools(session)

        print("\nDISCOVERED TOOLS")
        print("-" * 65)

        for index, tool in enumerate(
            tools,
            start=1
        ):

            print(
                f"{index:02d}. {tool['name']}"
            )

        print(f"\nTotal tools: {len(tools)}")

        demonstrations = [
            (
                "list_campaigns",
                {}
            ),
            (
                "search_customers",
                {
                    "min_history": 500,
                    "channel": "Web",
                    "limit": 3
                }
            ),
            (
                "get_customer_details",
                {
                    "customer_id": 1
                }
            ),
            (
                "get_campaign_statistics",
                {
                    "campaign_id": 2
                }
            ),
            (
                "compare_campaigns",
                {
                    "sort_by": "visit_rate_pct"
                }
            ),
            (
                "get_top_segments",
                {
                    "group_by": "channel",
                    "campaign_id": 2
                }
            )
        ]

        output = []

        for tool_name, arguments in demonstrations:

            print("\n" + "=" * 65)

            print(f"TOOL: {tool_name}")

            print(
                f"Arguments: {json.dumps(arguments)}"
            )

            result = await execute_tool(
                session,
                tool_name,
                arguments
            )

            print(
                json.dumps(
                    result,
                    indent=4,
                    ensure_ascii=False
                )
            )

            output.append({
                "tool": tool_name,
                "arguments": arguments,
                "result": result
            })

        results_dir = BASE_DIR / "results"

        results_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            results_dir / "mcp_demo_results.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                output,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("\n" + "=" * 65)
        print("MCP PROTOCOL DEMONSTRATION COMPLETED")
        print("=" * 65)


if __name__ == "__main__":

    asyncio.run(main())
