import json
from typing import Any

from anthropic import Anthropic
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from financial_assistant.config import ANTHROPIC_API_KEY


client = Anthropic(api_key=ANTHROPIC_API_KEY)

server_params = StdioServerParameters(
    command="python",
    args=["src/financial_assistant/server.py"],
)

MODEL = "claude-sonnet-5"


def mcp_to_claude_tools(mcp_tools) -> list[dict[str, Any]]:
    return [
        {
            "name": tool.name,
            "description": tool.description or "",
            "input_schema": tool.input_schema,
        }
        for tool in mcp_tools.tools
    ]


def extract_text(response) -> str:
    return "\n".join(
        block.text
        for block in response.content
        if getattr(block, "type", None) == "text"
    ).strip()


def build_messages(user_message, conversation=None):
    messages = []

    if conversation:
        for item in conversation:
            if item.get("role") in ("user", "assistant"):
                messages.append(
                    {
                        "role": item["role"],
                        "content": item["content"],
                    }
                )

    messages.append(
        {
            "role": "user",
            "content": user_message,
        }
    )

    return messages


async def chat(
    user_message: str,
    conversation=None,
) -> dict:

    if not user_message.strip():
        return {
            "success": False,
            "answer": "Please enter a question.",
            "stock_data": None,
        }

    async with stdio_client(server_params) as (
        read_stream,
        write_stream,
    ):

        async with ClientSession(
            read_stream,
            write_stream,
        ) as session:

            await session.initialize()

            mcp_tools = await session.list_tools()

            claude_tools = mcp_to_claude_tools(
                mcp_tools
            )

            messages = build_messages(
                user_message,
                conversation,
            )

            response = client.messages.create(
                model=MODEL,
                max_tokens=1200,
                system="""
You are a professional financial market assistant.

You have access to live financial tools through a local MCP
server connected to EODHD.

Rules:

- Use MCP tools for current or historical market data.
- Never invent stock prices.
- Identify the correct ticker automatically.
- Use get_stock_price for current/latest prices.
- Use get_stock_history for historical performance.
- After receiving tool data, explain it clearly.
- Keep financial answers concise but useful.
""",
                messages=messages,
                tools=claude_tools,
            )

            stock_data = None

            while response.stop_reason == "tool_use":

                tool_results = []

                for block in response.content:

                    if block.type != "tool_use":
                        continue

                    print()
                    print("=" * 60)
                    print("Claude requested tool:", block.name)
                    print("Tool input:", block.input)

                    try:

                        result = await session.call_tool(
                            block.name,
                            block.input,
                        )

                        text_parts = []

                        for content in result.content:

                            if getattr(
                                content,
                                "type",
                                None,
                            ) == "text":

                                text_parts.append(
                                    content.text
                                )

                        tool_output = "\n".join(
                            text_parts
                        )

                        print("\nMCP Result:")
                        print(tool_output)

                        # ------------------------------------
                        # Capture stock data for Gradio
                        # ------------------------------------

                        try:
                            parsed = json.loads(
                                tool_output
                            )

                            if (
                                isinstance(parsed, dict)
                                and parsed.get("success")
                            ):
                                stock_data = parsed

                        except json.JSONDecodeError:
                            pass

                        tool_results.append(
                            {
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": tool_output,
                            }
                        )

                    except Exception as e:

                        error = (
                            f"Tool error: "
                            f"{type(e).__name__}: {e}"
                        )

                        tool_results.append(
                            {
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": error,
                                "is_error": True,
                            }
                        )

                messages.append(
                    {
                        "role": "assistant",
                        "content": response.content,
                    }
                )

                messages.append(
                    {
                        "role": "user",
                        "content": tool_results,
                    }
                )

                response = client.messages.create(
                    model=MODEL,
                    max_tokens=1200,
                    system="""
Answer using the financial data returned by the MCP tools.

Do not invent values.

Mention the relevant symbol and price/performance.
If historical data was provided, summarize the trend.
""",
                    messages=messages,
                    tools=claude_tools,
                )

            return {
                "success": True,
                "answer": extract_text(response),
                "stock_data": stock_data,
            }


async def main():

    print("=" * 60)
    print("Financial Assistant")
    print("Type 'exit' to quit.")
    print("=" * 60)

    conversation = []

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ("exit", "quit"):
            break

        if not question:
            continue

        try:

            result = await chat(
                question,
                conversation,
            )

            print("\nAssistant:")
            print(result["answer"])

            conversation.extend(
                [
                    {
                        "role": "user",
                        "content": question,
                    },
                    {
                        "role": "assistant",
                        "content": result["answer"],
                    },
                ]
            )

        except Exception as e:

            print(
                f"\nERROR: {type(e).__name__}: {e}"
            )


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())