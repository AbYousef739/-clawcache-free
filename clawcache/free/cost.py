"""Cost tracking with accurate token counting & cross‑platform logging."""
import time
import json
import asyncio
from functools import wraps
from typing import Callable, Any, Dict, Optional, Union, AsyncGenerator, Generator
from ..shared.config import LOG_FILE, MODEL_RATES, safe_log
from ..shared.filelock import lock_file, unlock_file

# Optional advanced tokenizers – best effort
_TOKENIZER_CACHE = {}

try:
    import tiktoken
    def _count_tokens(text: str, model: str = "gpt-4") -> int:
        try:
            enc = _TOKENIZER_CACHE.get(model)
            if enc is None:
                try:
                    enc = tiktoken.encoding_for_model(model)
                    _TOKENIZER_CACHE[model] = enc
                except KeyError:
                     # Fallback for new/unknown models
                     if not _TOKENIZER_CACHE.get("warned_fallback"):
                         safe_log(f"Tiktoken encoding not found for {model}. Falling back to approximation.", "WARNING")
                         _TOKENIZER_CACHE["warned_fallback"] = True
                     return _estimate_tokens_fallback(text)
            return len(enc.encode(text))
        except Exception:
            return _estimate_tokens_fallback(text)
except ImportError:
    def _count_tokens(text: str, model: str = "gpt-4") -> int:
        if not _TOKENIZER_CACHE.get("warned_import"):
             safe_log("Tiktoken not installed. Using fallback token estimation (accuracy reduced).", "WARNING")
             _TOKENIZER_CACHE["warned_import"] = True
        return _estimate_tokens_fallback(text)

def _estimate_tokens_fallback(text: str) -> int:
    """Rough word‑based fallback."""
    try:
        return max(1, int(len(str(text).split()) * 1.3))
    except Exception:
        return 1

def _get_model_rates(model: str) -> Dict[str, float]:
    return MODEL_RATES.get(model, MODEL_RATES["unknown"])

def _extract_prompt(kwargs: dict) -> str:
    """Concatenate all messages, not just last."""
    try:
        if "messages" in kwargs:
            messages = kwargs["messages"]
            if isinstance(messages, list):
                texts = []
                for msg in messages:
                    if isinstance(msg, dict):
                        content = msg.get("content", "")
                    else:
                        content = str(msg)
                    texts.append(str(content))
                return "\n".join(texts)
        elif "prompt" in kwargs:
            return str(kwargs["prompt"])
        elif kwargs and "content" in kwargs:
            return str(kwargs["content"])
        elif kwargs and "text" in kwargs:
            return str(kwargs["text"])
    except Exception:
        pass
    return ""

def _extract_response_text(response: Any) -> str:
    """Unified response text extractor for all providers."""
    # Anthropic style (list of TextBlock) - Check this BEFORE standard content
    if hasattr(response, "content") and isinstance(response.content, list):
        texts = []
        for block in response.content:
            if hasattr(block, "text"):
                texts.append(block.text)
            else:
                texts.append(str(block))
        return "\n".join(texts)
    # OpenAI / Mistral style
    if hasattr(response, "content"):
        return str(response.content)
    # Ollama / raw dict
    if isinstance(response, dict):
        return response.get("response", response.get("text", json.dumps(response)))
    # Plain string
    if isinstance(response, str):
        return response
    # Fallback
    return str(response)

def _get_usage_stats(response: Any) -> tuple:
    """Extract (input_tokens, output_tokens) from provider response."""
    if hasattr(response, "usage") and response.usage:
        u = response.usage
        in_tok = getattr(u, "prompt_tokens", 
                getattr(u, "input_tokens", None))
        out_tok = getattr(u, "completion_tokens", 
                 getattr(u, "output_tokens", None))
        return in_tok, out_tok
    return None, None

def monitor_cost(func: Callable) -> Callable:
    """Sync decorator – supports all provider response types."""
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        model = kwargs.get("model", "unknown")
        rates = _get_model_rates(model)
        prompt = _extract_prompt(kwargs)
        input_tokens = _count_tokens(prompt, model)
        
        # Execute LLM call
        try:
            response = func(*args, **kwargs)
        except Exception as e:
            safe_log(f"LLM call failed: {e}", "ERROR")
            raise
        
        # Extract response text and usage
        resp_text = _extract_response_text(response)
        usage_in, usage_out = _get_usage_stats(response)
        if usage_in is not None:
            input_tokens = usage_in
        output_tokens = usage_out if usage_out is not None else _count_tokens(resp_text, model)
        
        cost_usd = (input_tokens * rates["input"] + 
                   output_tokens * rates["output"]) / 1_000_000
        
        # Detect cache hit (if response has _cached attribute)
        cached = getattr(response, "_cached", False)
        
        # Log entry (thread‑safe, cross‑platform)
        entry = {
            "timestamp": time.time(),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": round(cost_usd, 6),
            "cached": cached,
            "saved_usd": round(cost_usd, 6) if cached else 0.0
        }
        try:
            with open(LOG_FILE, "a") as f:
                lock_file(f)
                f.write(json.dumps(entry) + "\n")
                unlock_file(f)
        except Exception as e:
            safe_log(f"Failed to log cost: {e}", "ERROR")
        
        return response
    
    return wrapper

def async_monitor_cost(func: Callable) -> Callable:
    """Async decorator for async LLM calls."""
    @wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        model = kwargs.get("model", "unknown")
        rates = _get_model_rates(model)
        prompt = _extract_prompt(kwargs)
        input_tokens = _count_tokens(prompt, model)
        
        try:
            response = await func(*args, **kwargs)
        except Exception as e:
            safe_log(f"Async LLM call failed: {e}", "ERROR")
            raise
        
        resp_text = _extract_response_text(response)
        usage_in, usage_out = _get_usage_stats(response)
        if usage_in is not None:
            input_tokens = usage_in
        output_tokens = usage_out if usage_out is not None else _count_tokens(resp_text, model)
        
        cost_usd = (input_tokens * rates["input"] + 
                   output_tokens * rates["output"]) / 1_000_000
        cached = getattr(response, "_cached", False)
        
        entry = {
            "timestamp": time.time(),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": round(cost_usd, 6),
            "cached": cached,
            "saved_usd": round(cost_usd, 6) if cached else 0.0
        }
        try:
            # Run file I/O in thread pool to not block event loop
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: _append_log_sync(entry))
        except Exception as e:
            safe_log(f"Failed to log async cost: {e}", "ERROR")
        
        return response
    
    return wrapper

def _append_log_sync(entry: dict) -> None:
    """Synchronous log writer (used by async decorator)."""
    with open(LOG_FILE, "a") as f:
        lock_file(f)
        f.write(json.dumps(entry) + "\n")
        unlock_file(f)
