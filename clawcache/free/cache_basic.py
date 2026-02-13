"""Exact-match cache with robust serialisation & async support."""
import sqlite3
import hashlib
import json
import pickle
import base64
import time
import asyncio
from typing import Optional, Any, Union
from pathlib import Path
from ..shared.config import DB_PATH, safe_log

class CachedResponse:
    """Wrapper for cached responses to mark them as cached."""
    def __init__(self, content: Any):
        self.content = content
        self._cached = True
    
    def __repr__(self):
        return f"CachedResponse(cached=True)"

def _serialize(obj: Any) -> str:
    """Attempt JSON, fallback to pickle+base64."""
    try:
        return json.dumps(obj)
    except (TypeError, ValueError):
        # Fallback: pickle + base64
        pickled = pickle.dumps(obj)
        encoded = base64.b64encode(pickled).decode('ascii')
        # Store with marker to detect pickle during deserialization
        return f"__PICKLE__:{encoded}"

def _deserialize(data: str) -> Any:
    if data.startswith("__PICKLE__:"):
        encoded = data[len("__PICKLE__:"):]
        pickled = base64.b64decode(encoded.encode('ascii'))
        return pickle.loads(pickled)
    else:
        return json.loads(data)

class BasicCache:
    """
    Exact-match cache with SHA-256 hashing.
    Supports both sync and async operations.
    """
    
    def __init__(self, db_path: Optional[str] = None, allow_pickle: bool = False):
        self.db_path = db_path or str(DB_PATH)
        self.allow_pickle = allow_pickle
        self._init_db()
    
    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_db(self) -> None:
        try:
            with self._get_conn() as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS cache (
                        query_hash TEXT PRIMARY KEY,
                        response TEXT NOT NULL,
                        timestamp REAL NOT NULL,
                        access_count INTEGER DEFAULT 0
                    )
                """)
                conn.execute("CREATE INDEX IF NOT EXISTS idx_cache_hash ON cache(query_hash)")
        except Exception as e:
            safe_log(f"DB init failed: {e}", "ERROR")
    
    def _hash(self, text: str, **kwargs) -> str:
        # Improve key specificity: include kwargs in hash if provided
        if kwargs:
            # Sort keys for deterministic hash
            key_str = text + json.dumps(kwargs, sort_keys=True)
        else:
            key_str = text
        return hashlib.sha256(key_str.encode("utf-8")).hexdigest()
    
    # ---------- Sync API ----------
    def get(self, query: str, **kwargs) -> Optional[CachedResponse]:
        h = self._hash(query, **kwargs)
        try:
            with self._get_conn() as conn:
                with conn:
                    row = conn.execute(
                        "SELECT response FROM cache WHERE query_hash = ?", (h,)
                    ).fetchone()
                    if row:
                        conn.execute(
                            "UPDATE cache SET access_count = access_count + 1, timestamp = ? WHERE query_hash = ?",
                            (time.time(), h)
                        )
                        data = row[0]
                        # Check for pickle marker
                        if data.startswith("__PICKLE__:") and not self.allow_pickle:
                            safe_log("Refusing to deserialize pickled data without allow_pickle=True", "WARNING")
                            return None
                        return CachedResponse(_deserialize(data))
        except Exception as e:
            safe_log(f"Cache get failed: {e}", "ERROR")
        return None
    
    def set(self, query: str, response: Any, **kwargs) -> None:
        h = self._hash(query, **kwargs)
        content = getattr(response, "content", response)
        try:
            # Check if serialization requires pickle
            try:
                serialized = json.dumps(content)
            except (TypeError, ValueError):
                 if not self.allow_pickle:
                     safe_log("Content requires pickle but allow_pickle=False. Skipping cache.", "WARNING")
                     return
                 serialized = _serialize(content)
            
            with self._get_conn() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO cache (query_hash, response, timestamp, access_count) VALUES (?, ?, ?, 0)",
                    (h, serialized, time.time())
                )
        except Exception as e:
            safe_log(f"Cache set failed: {e}", "ERROR")
    
    def get_stats(self) -> dict:
        try:
            with self._get_conn() as conn:
                row = conn.execute("SELECT SUM(access_count), COUNT(*) FROM cache").fetchone()
                return {"hits": row[0] or 0, "entries": row[1] or 0}
        except Exception as e:
            safe_log(f"Stats failed: {e}", "ERROR")
            return {"hits": 0, "entries": 0}
    
    # ---------- Async API ----------
    async def aget(self, query: str, **kwargs) -> Optional[CachedResponse]:
        """Async version of get()."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: self.get(query, **kwargs))
    
    async def aset(self, query: str, response: Any, **kwargs) -> None:
        """Async version of set()."""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: self.set(query, response, **kwargs))
    
    async def aget_stats(self) -> dict:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.get_stats)
