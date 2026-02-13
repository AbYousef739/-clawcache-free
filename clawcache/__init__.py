"""ClawCache Free – LLM cost tracking & exact‑match caching."""
from pkgutil import extend_path
__path__ = extend_path(__path__, __name__)

from .free.cost import monitor_cost, async_monitor_cost
from .free.cache_basic import BasicCache, CachedResponse

__version__ = "0.2.0-free"
__tier__ = "free"

__all__ = [
    "monitor_cost",
    "async_monitor_cost",
    "BasicCache",
    "CachedResponse",
    "__version__",
    "__tier__",
]
