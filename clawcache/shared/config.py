"""Shared configuration - SINGLE SOURCE OF TRUTH for all paths & pricing."""
import os
import json
from pathlib import Path
from typing import Dict, Optional

# ===== Base directories =====
CLAW_DIR = Path(os.getenv("CLAWCACHE_HOME", "~/.clawcache")).expanduser()
CLAW_DIR.mkdir(parents=True, exist_ok=True)

# ===== File paths =====
LOG_FILE = CLAW_DIR / "cost.log"
DB_PATH = CLAW_DIR / "clawcache.db"
CONFIG_FILE = CLAW_DIR / "config.json"
ANALYTICS_DB = CLAW_DIR / "analytics.db"  # Pro version analytics database

# ===== Default pricing (per 1M tokens) – 2026 ready =====
DEFAULT_MODEL_RATES = {
    # Anthropic 2026
    "claude-3-opus-20260211": {"input": 15.0, "output": 75.0},      # Opus 4.6
    "claude-3.5-sonnet-20241022": {"input": 3.0, "output": 15.0},
    "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
    # OpenAI 2026
    "gpt-4.5-turbo": {"input": 10.0, "output": 30.0},
    "gpt-4-turbo": {"input": 30.0, "output": 60.0},
    "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
    # Mistral
    "mistral-large-2412": {"input": 2.0, "output": 6.0},
    "mistral-small-2312": {"input": 0.2, "output": 0.6},
    # Local / free models
    "ollama/llama3": {"input": 0.0, "output": 0.0},
    "ollama/mistral": {"input": 0.0, "output": 0.0},
    "llama2": {"input": 0.0, "output": 0.0},
    # Fallback
    "unknown": {"input": 3.0, "output": 15.0},
}

def load_user_rates() -> Dict[str, Dict[str, float]]:
    """Allow users to override pricing via external JSON."""
    rates = DEFAULT_MODEL_RATES.copy()
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r") as f:
                user = json.load(f).get("model_rates", {})
                rates.update(user)
        except Exception:
            pass
    return rates

MODEL_RATES = load_user_rates()

# ===== Token estimation fallback =====
DEFAULT_TOKEN_ESTIMATE = 500  # tokens per cached response

# ===== Logging helper (cross‑platform safe) =====
def safe_log(msg: str, level: str = "INFO") -> None:
    """Thread‑safe logging to stdout (use real logging for production)."""
    print(f"[ClawCache] [{level}] {msg}")
