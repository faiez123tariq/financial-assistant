from mcp.server import MCPServer

from financial_assistant.tools.finance import (
    stock_price,
    stock_history,
)


mcp = MCPServer(
    "Financial-Assistant"
)


@mcp.tool()
def get_stock_price(
    symbol: str,
) -> dict:
    """
    Get the latest stock price.

    Examples:
    AAPL.US
    TSLA.US
    MSFT.US
    NVDA.US
    """

    return stock_price(
        symbol
    )


@mcp.tool()
def get_stock_history(
    symbol: str,
    period: str = "1m",
) -> dict:
    """
    Get historical stock prices.

    Period examples:
    1d
    5d
    1m
    3m
    6m
    1y
    """

    return stock_history(
        symbol,
        period,
    )


if __name__ == "__main__":

    mcp.run()