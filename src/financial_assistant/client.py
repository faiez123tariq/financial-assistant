import asyncio
import json
from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters


server_params = StdioServerParameters(
    command="python",
    args=["src/financial_assistant/server.py"],
)


async def main():
    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            tools = await session.list_tools()

            print("\nAvailable Tools:")
            for tool in tools.tools:
                print("=" * 60)
                print(tool)
                print("=" * 60)
                print("Name:", tool.name)
                print("Description:", tool.description)
                print("Input Schema:", tool.input_schema)


            result = await session.call_tool(
                "get_stock_price",
                {
                    "symbol": "AAPL.US",
                },
            )
            data = json.loads(result.content[0].text)

            print("\nStock Information")
            print("------------------")
            print(f"Symbol   : {data['symbol']}")
            print(f"Price    : {data['price']}")
            print(f"Currency : {data['currency']}")
            print(f"Exchange : {data['exchange']}")





if __name__ == "__main__":
    asyncio.run(main())