import httpx
from datetime import datetime, timedelta, timezone

from financial_assistant.config import EODHD_API_KEY


BASE_URL = "https://eodhd.com/api"


def get_stock_price(symbol: str) -> dict:
    """
    Get the latest stock price from EODHD.
    """

    try:
        response = httpx.get(
            f"{BASE_URL}/real-time/{symbol}",
            params={
                "api_token": EODHD_API_KEY,
                "fmt": "json",
            },
            timeout=10,
        )

        response.raise_for_status()

        data = response.json()

        return {
            "success": True,
            "symbol": data.get("code"),
            "price": data.get("close"),
            "currency": data.get("currency"),
            "exchange": data.get("exchange"),
            "timestamp": data.get("timestamp"),
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }


def get_stock_history(
    symbol: str,
    period: str = "1m",
) -> dict:
    """
    Get historical daily stock prices from EODHD.

    Supported periods:
        1d
        5d
        1m
        3m
        6m
        1y
    """

    period_days = {
        "1d": 1,
        "5d": 5,
        "1m": 30,
        "3m": 90,
        "6m": 180,
        "1y": 365,
    }

    if period not in period_days:
        return {
            "success": False,
            "error": (
                f"Invalid period '{period}'. "
                "Use: 1d, 5d, 1m, 3m, 6m, 1y."
            ),
        }

    try:
        # Use UTC date so the API request is deterministic.
        end_date = datetime.now(timezone.utc).date()

        start_date = (
            end_date
            - timedelta(
                days=period_days[period]
            )
        )

        response = httpx.get(
            f"{BASE_URL}/eod/{symbol}",
            params={
                "api_token": EODHD_API_KEY,
                "fmt": "json",
                "from": start_date.isoformat(),
                "to": end_date.isoformat(),
                "period": "d",
                "order": "a",
            },
            timeout=15,
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, list):
            return {
                "success": False,
                "error": "Invalid historical data returned by EODHD.",
            }

        history = []

        for item in data:
            history.append(
                {
                    "date": item.get("date"),
                    "open": item.get("open"),
                    "high": item.get("high"),
                    "low": item.get("low"),
                    "close": item.get("close"),
                    "adjusted_close": item.get(
                        "adjusted_close"
                    ),
                    "volume": item.get("volume"),
                }
            )

        return {
            "success": True,
            "symbol": symbol,
            "period": period,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "count": len(history),
            "data": history,
        }

    except httpx.HTTPStatusError as e:
        return {
            "success": False,
            "error": (
                f"EODHD API error: "
                f"{e.response.status_code}"
            ),
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }