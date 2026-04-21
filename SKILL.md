---
name: clawcache-free
description: "Integrate ClawCache Free into Python projects to track LLM API costs per call and cache exact-match responses in SQLite, reducing redundant API spend. Decorates sync and async LLM functions with monitor_cost or async_monitor_cost, stores responses via BasicCache with composite keys (prompt + model + temperature), and generates daily CLI spending reports. Use when the user wants to add LLM cost tracking, cache LLM responses, reduce OpenAI or Anthropic API costs, view token usage reports, or set up exact-match response caching in a Python project."
license: MIT
metadata:
  version: 0.2.0
  author: ClawCache Team
  category: Developer Tools
---

# ClawCache Free — LLM Cost Tracking & Caching

Add per-call cost tracking and exact-match response caching to any Python project that calls LLM APIs (OpenAI, Anthropic, Mistral, Ollama).

## Workflow

### Step 1: Install the library

```bash
pip install clawcache
```

For accurate token counting, also install tiktoken:

```bash
pip install clawcache[tiktoken]
```

### Step 2: Add cost tracking to LLM calls

Decorate LLM-calling functions with `monitor_cost` (sync) or `async_monitor_cost` (async). The decorator logs every call — model, token counts, and cost in USD — to `~/.clawcache/cost.log`.

```python
from clawcache.free.cost import monitor_cost

@monitor_cost
def ask_llm(messages, model="gpt-4-turbo"):
    import openai
    client = openai.OpenAI()
    return client.chat.completions.create(model=model, messages=messages)

response = ask_llm(messages=[{"role": "user", "content": "Explain caching"}], model="gpt-4-turbo")
```

Async equivalent:

```python
from clawcache.free.cost import async_monitor_cost

@async_monitor_cost
async def ask_llm_async(messages, model="claude-3-5-sonnet-20241022"):
    import anthropic
    client = anthropic.AsyncAnthropic()
    return await client.messages.create(model=model, messages=messages, max_tokens=1024)
```

### Step 3: Add response caching

Use `BasicCache` to store and retrieve exact-match responses. Cached responses cost $0 and are automatically marked as cached in the cost log.

```python
from clawcache.free.cache_basic import BasicCache

cache = BasicCache()

@monitor_cost
def ask_llm_cached(prompt, model="gpt-4-turbo", temperature=0.0):
    import openai
    cached = cache.get(prompt, model=model, temperature=temperature)
    if cached:
        return cached

    client = openai.OpenAI()
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
    )
    cache.set(prompt, response, model=model, temperature=temperature)
    return response
```

Cache keys are SHA-256 hashes of prompt + model + any extra keyword arguments, so the same prompt with different models or temperatures produces separate cache entries.

### Step 4: View the daily cost report

```bash
clawcache --report
```

Output shows amount spent, amount saved via cache hits, total API calls, cache hit count, and cache efficiency percentage for the current day.

### Step 5: Verify caching works

Call the same function twice with identical arguments. The second call should return a `CachedResponse` object and the cost log entry will have `"cached": true` and `"saved_usd"` set to the equivalent cost.

```python
r1 = ask_llm_cached("Summarize quantum computing", model="gpt-4-turbo")
r2 = ask_llm_cached("Summarize quantum computing", model="gpt-4-turbo")
assert hasattr(r2, "_cached") and r2._cached is True
```

## Configuration

Set `CLAWCACHE_HOME` to change the storage directory (default `~/.clawcache`):

```bash
export CLAWCACHE_HOME=/path/to/cache
```

Override model pricing by adding a `config.json` inside the cache directory:

```json
{
  "model_rates": {
    "my-custom-model": {"input": 5.0, "output": 20.0}
  }
}
```

Rates are per 1M tokens. Built-in pricing covers GPT-4 Turbo, GPT-3.5 Turbo, Claude 3.5 Sonnet, Claude 3 Haiku, Mistral Large/Small, and Ollama local models.

## Security notes

- Pickle deserialization is disabled by default. Pass `allow_pickle=True` to `BasicCache()` only if responses contain non-JSON-serializable objects.
- SQLite WAL mode is enabled for safe concurrent access.
- Cost log writes use cross-platform file locking.
