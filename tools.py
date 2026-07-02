"""Tool functions the assistant can call, plus their JSON specs.

The single tool here fetches the latest closing price for a stock ticker
via yfinance — a capability the language model does not have on its own.
"""

import yfinance as yf


def get_stock_price(ticker: str) -> float:
    """Fetch the latest closing price for a stock ticker symbol."""
    data = yf.Ticker(ticker).history(period="1d")
    if data.empty:
        raise ValueError(f"No price data found for ticker {ticker!r}")
    return round(float(data["Close"].iloc[-1]), 2)


# JSON-schema description handed to the model so it knows the tool exists,
# what it does, and what arguments it takes.
GET_STOCK_PRICE_SPEC = {
    "type": "function",
    "function": {
        "name": "get_stock_price",
        "description": "Get the latest closing price for a stock ticker "
                       "symbol (e.g. AAPL, MSFT, NVDA).",
        "parameters": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "The stock ticker symbol, e.g. 'AAPL'.",
                },
            },
            "required": ["ticker"],
        },
    },
}

REGISTRY = {"get_stock_price": get_stock_price}
TOOL_SPECS = [GET_STOCK_PRICE_SPEC]
