"""Shared configuration - SINGLE SOURCE OF TRUTH"""
import os
import sys
from pathlib import Path
from typing import Dict

# Base directories
CLAW_DIR = Path(os.getenv("CLAWCACHE_HOME", "~/.clawcache")).expanduser()
CLAW_DIR.mkdir(parents=True, exist_ok=True)

# File paths
LOG_FILE = CLAW_DIR / "cost.log"
DB_PATH = CLAW_DIR / "cache.db"
CONFIG_FILE = CLAW_DIR / "config.json"

# Pricing constants
DEFAULT_TOKEN_ESTIMATE = 500
COST_PER_1K_TOKENS = 0.003

# Model pricing (per 1M tokens) - February 2026
MODEL_RATES: Dict[str, Dict[str, float]] = {
    "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0},
    "claude-3-5-sonnet-20240620": {"input": 3.0, "output": 15.0},
    "claude-3-opus-20240229": {"input": 15.0, "output": 75.0},
    "claude-3-opus-4.6": {"input": 15.0, "output": 75.0},  # Ready for Opus 4.6
    "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
    "gpt-4o": {"input": 5.0, "output": 15.0},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
    "mistral-large": {"input": 2.0, "output": 6.0},
    "mistral-medium": {"input": 1.0, "output": 3.0},
    "mistral-small": {"input": 0.5, "output": 1.5},
    "llama3.3": {"input": 0.0, "output": 0.0},  # Local = free
    "unknown": {"input": 3.0, "output": 15.0},
}

def safe_log(msg: str, level: str = "INFO") -> None:
    """Thread-safe logging"""
    print(f"[ClawCache] [{level}] {msg}", file=sys.stderr)

def get_file_lock(file):
    """Cross-platform file locking"""
    if os.name == 'nt':  # Windows
        try:
            import msvcrt
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        except ImportError:
            pass  # Windows without msvcrt (rare)
    else:  # Unix/Linux/macOS
        try:
            import fcntl
            fcntl.flock(file.fileno(), fcntl.LOCK_EX)
        except ImportError:
            pass  # No locking available
