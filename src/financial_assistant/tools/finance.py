from financial_assistant.services.eodhd import (
    get_stock_price,
    get_stock_history,
)


def stock_price(symbol: str) -> dict:
    """
    Get the latest stock price from EODHD.
    """
    return get_stock_price(symbol)


def stock_history(
    symbol: str,
    period: str = "1m",
) -> dict:
    """
    Get historical stock data from EODHD.

    Supported periods:
    - 1d
    - 5d
    - 1m
    - 3m
    - 6m
    - 1y
    """
    return get_stock_history(
        symbol,
        period,
    )