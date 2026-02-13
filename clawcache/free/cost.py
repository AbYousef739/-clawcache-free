"""Cost tracking with automatic logging - FREE TIER"""
import time
import json
import os
from functools import wraps
from typing import Callable, Any, Dict
from ..shared.config import LOG_FILE, safe_log, MODEL_RATES, get_file_lock

def _estimate_tokens(text: str) -> int:
    """Rough token estimation (~1.3 tokens per word)"""
    try:
        return max(1, int(len(str(text).split()) * 1.3))
    except Exception:
        return 1

def _get_model_rates(model: str) -> Dict[str, float]:
    """Get pricing rates for a model"""
    model = model.lower() if model else "unknown"
    for key in MODEL_RATES:
        if key in model:
            return MODEL_RATES[key]
    return MODEL_RATES["unknown"]

def monitor_cost(func: Callable) -> Callable:
    """Decorator to monitor LLM API costs - works with all providers"""
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        model = kwargs.get("model", "unknown")
        rates = _get_model_rates(model)
        
        # Extract prompt from various API formats
        prompt = ""
        try:
            if "messages" in kwargs and kwargs["messages"]:
                last_msg = kwargs["messages"][-1]
                prompt = str(last_msg.get("content", "") if isinstance(last_msg, dict) else last_msg)
            elif "prompt" in kwargs:
                prompt = str(kwargs["prompt"])
            elif args:
                prompt = str(args[0])
        except Exception:
            pass
        
        input_tokens = _estimate_tokens(prompt)
        
        # Execute LLM call
        try:
            response = func(*args, **kwargs)
        except Exception as e:
            safe_log(f"LLM call failed: {e}", "ERROR")
            raise
        
        # Extract response text (handle streaming)
        if hasattr(response, "__iter__") and not isinstance(response, (str, bytes)):
            chunks = []
            full_text = ""
            for chunk in response:
                chunks.append(chunk)
                full_text += str(getattr(chunk, "content", "") or "")
            response_text = full_text
            response = (c for c in chunks)  # Re-yield
        else:
            response_text = str(getattr(response, "content", str(response)))
        
        output_tokens = _estimate_tokens(response_text)
        
        # Use exact token counts if available
        exact = False
        if hasattr(response, "usage") and response.usage:
            u = response.usage
            if hasattr(u, "input_tokens"):
                input_tokens, output_tokens = u.input_tokens, u.output_tokens
                exact = True
            elif hasattr(u, "prompt_tokens"):
                input_tokens, output_tokens = u.prompt_tokens, u.completion_tokens
                exact = True
        
        # Calculate cost
        cost_usd = (input_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000
        
        # Log entry
        entry = {
            "timestamp": time.time(),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": round(cost_usd, 6),
            "exact": exact,
            "cached": getattr(response, "_cached", False),
        }
        
        # Thread-safe logging with cross-platform lock
        try:
            with open(LOG_FILE, "a") as f:
                get_file_lock(f)
                f.write(json.dumps(entry) + "\n")
                get_file_lock(f)  # Unlock (Unix only, no-op on Windows)
        except Exception as e:
            safe_log(f"Failed to log cost: {e}", "ERROR")
        
        return response
    
    return wrapper
