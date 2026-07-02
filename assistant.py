"""A stock-price assistant that demonstrates LLM tool calling.

The loop the model runs:
  1. Recognize that the request needs external data (a live stock price).
  2. Emit a structured tool call (name + arguments) instead of an answer.
  3. We execute the tool locally and append the result to the conversation.
  4. The model integrates the tool output into its final natural-language
     reply.

Usage:
    python assistant.py "What is Apple trading at right now?"
    python assistant.py --model qwen3 "Compare the price of MSFT"
    python assistant.py --mock "What is AAPL trading at?"   # offline demo

The default path needs a running Ollama server with a tool-capable model
pulled (e.g. ``ollama pull qwen3``). ``--mock`` uses a scripted model and
canned prices so the control flow can be inspected with no services at all.
"""

import argparse
import json
import re

SYSTEM_PROMPT = (
    "You are a helpful financial assistant. When the user asks about a "
    "stock's current price, call the get_stock_price tool rather than "
    "guessing. Integrate tool results into a concise answer."
)


# --------------------------------------------------------------------- #
# Real path: Ollama + yfinance
# --------------------------------------------------------------------- #
def run_ollama(prompt: str, model: str) -> str:
    import ollama

    from tools import REGISTRY, TOOL_SPECS

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]

    # First pass: the model may answer directly or request tool calls.
    response = ollama.chat(model=model, messages=messages, tools=TOOL_SPECS)
    message = response["message"]
    tool_calls = message.get("tool_calls") or []

    if not tool_calls:
        return message["content"]

    messages.append(message)
    for call in tool_calls:
        name = call["function"]["name"]
        args = call["function"]["arguments"]
        if isinstance(args, str):
            args = json.loads(args)
        print(f"[tool call] {name}({args})")
        try:
            result = REGISTRY[name](**args)
        except Exception as exc:  # surface tool errors to the model
            result = f"tool error: {exc}"
        print(f"[tool result] {result}")
        messages.append({"role": "tool", "name": name, "content": str(result)})

    # Second pass: the model folds the tool output into its reply.
    final = ollama.chat(model=model, messages=messages)
    return final["message"]["content"]


# --------------------------------------------------------------------- #
# Mock path: same control flow, zero external services
# --------------------------------------------------------------------- #
MOCK_PRICES = {"AAPL": 189.12, "MSFT": 421.55, "NVDA": 118.40, "GOOG": 176.33}


def run_mock(prompt: str) -> str:
    candidates = re.findall(r"\b[A-Z]{2,5}\b", prompt)
    ticker = next((t for t in candidates if t in MOCK_PRICES), "AAPL")
    print(f"[mock model] request needs external data -> "
          f"tool call: get_stock_price(ticker='{ticker}')")
    price = MOCK_PRICES[ticker]
    print(f"[tool result] {price}")
    return (f"The latest closing price of {ticker} is ${price:.2f}. "
            f"(mock data — run without --mock for live prices)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", nargs="*",
                        help="Question for the assistant")
    parser.add_argument("--model", default="qwen3",
                        help="Ollama model to use (must support tools)")
    parser.add_argument("--mock", action="store_true",
                        help="Run offline with a scripted model and canned prices")
    args = parser.parse_args()

    prompt = " ".join(args.prompt) or "What is the current stock price of AAPL?"
    print(f"[user] {prompt}")
    answer = run_mock(prompt) if args.mock else run_ollama(prompt, args.model)
    print(f"\n[assistant] {answer}")


if __name__ == "__main__":
    main()
