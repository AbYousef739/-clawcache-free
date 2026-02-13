"""Basic exact-match caching with SQLite - FREE TIER"""
import sqlite3
import hashlib
import json
import time
from typing import Optional, Any
from ..shared.config import DB_PATH, safe_log

class CachedResponse:
    """Wrapper for cached responses"""
    def __init__(self, content: Any):
        self.content = content
        self._cached = True
    
    def __repr__(self):
        return f"CachedResponse(cached=True, content={type(self.content).__name__})"

class BasicCache:
    """Simple exact-match cache using SHA-256 hashing"""
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or str(DB_PATH)
        self._init_db()
    
    def _init_db(self) -> None:
        """Initialize database with proper schema"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS cache (
                        query_hash TEXT PRIMARY KEY,
                        response TEXT NOT NULL,
                        timestamp REAL NOT NULL,
                        access_count INTEGER DEFAULT 0
                    )
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_cache_hash 
                    ON cache(query_hash)
                """)
        except Exception as e:
            safe_log(f"Database initialization failed: {e}", "ERROR")
    
    def _hash(self, text: str) -> str:
        """Generate SHA-256 hash of text"""
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    
    def get(self, query: str) -> Optional[CachedResponse]:
        """Retrieve cached response"""
        h = self._hash(query)
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                with conn:
                    row = conn.execute(
                        "SELECT response FROM cache WHERE query_hash = ?",
                        (h,)
                    ).fetchone()
                    
                    if row:
                        conn.execute(
                            """UPDATE cache 
                               SET access_count = access_count + 1, timestamp = ?
                               WHERE query_hash = ?""",
                            (time.time(), h)
                        )
                        return CachedResponse(json.loads(row[0]))
        except Exception as e:
            safe_log(f"Cache retrieval failed: {e}", "ERROR")
        
        return None
    
    def set(self, query: str, response: Any) -> None:
        """Store response in cache"""
        h = self._hash(query)
        
        content = response.content if hasattr(response, "content") else response
        
        try:
            serialized = json.dumps(content)
        except (TypeError, ValueError) as e:
            safe_log(f"Failed to serialize response: {e}", "ERROR")
            return
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """INSERT OR REPLACE INTO cache 
                       (query_hash, response, timestamp, access_count) 
                       VALUES (?, ?, ?, 0)""",
                    (h, serialized, time.time())
                )
        except Exception as e:
            safe_log(f"Cache storage failed: {e}", "ERROR")
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                row = conn.execute(
                    "SELECT COALESCE(SUM(access_count), 0), COUNT(*) FROM cache"
                ).fetchone()
                return {"hits": row[0] or 0, "entries": row[1] or 0, "tier": "free"}
        except Exception as e:
            safe_log(f"Failed to get stats: {e}", "ERROR")
            return {"hits": 0, "entries": 0, "tier": "free"}
