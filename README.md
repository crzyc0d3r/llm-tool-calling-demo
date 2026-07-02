# llm-tool-calling-demo

A minimal, end-to-end demonstration of **tool calling**: a local LLM
(served by [Ollama](https://github.com/ollama/ollama)) that recognizes when
a question needs live data, emits a structured call to a
`get_stock_price` tool (backed by
[yfinance](https://github.com/ranaroussi/yfinance)), and then folds the
tool's output into its final answer.

Tool calling is what turns a text generator into a coordinator: the model
delegates the parts it cannot do (fetching a real-time price) to a
specialized function, and keeps the parts it is good at (understanding the
request, composing the reply).

## The round trip

1. The user asks: *"What is Apple trading at right now?"*
2. The model, given the tool's JSON spec, replies not with prose but with a
   structured call: `get_stock_price(ticker="AAPL")`.
3. The host code executes the function and appends the result to the
   conversation as a `tool` message.
4. A second model pass produces the natural-language answer grounded in the
   tool result.

## Code map

| File | Responsibility |
|------|----------------|
| `tools.py` | `get_stock_price` (yfinance latest close) + its JSON-schema spec + the name→function registry |
| `assistant.py` | The tool-calling loop: first model pass, tool-call detection/execution, second pass for the final answer; `--mock` runs the identical control flow offline |
| `requirements.txt` | ollama, yfinance |

## Run it

Offline first (no services needed — scripted model, canned prices):

```bash
pip install -r requirements.txt
python assistant.py --mock "What is AAPL trading at?"
```

Live path (needs Ollama running and a tool-capable model):

```bash
ollama pull qwen3
python assistant.py "What is the current stock price of NVDA?"
python assistant.py --model llama3.1 "How much does one MSFT share cost?"
```

Sample output:

```
[user] What is the current stock price of NVDA?
[tool call] get_stock_price({'ticker': 'NVDA'})
[tool result] 118.4
[assistant] NVIDIA (NVDA) last closed at $118.40 per share.
```

## Notes

- The tool spec in `tools.py` follows the OpenAI-style function schema that
  Ollama's chat API accepts; any model with tool support works
  (`qwen3`, `llama3.1`, `mistral-nemo`, ...).
- Tool errors (unknown ticker, no network) are passed back to the model as
  the tool result instead of crashing, so it can explain the failure.
- This is the primitive that protocols like MCP standardize at scale —
  same idea, formalized transport and discovery.
