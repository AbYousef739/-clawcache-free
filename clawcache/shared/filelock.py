"""Cross‑platform file locking – no extra dependencies."""
import os
import sys

def lock_file(f):
    """Acquire exclusive lock on file object f."""
    if sys.platform.startswith('win'):
        try:
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        except (ImportError, OSError):
            pass
    else:
        try:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        except (ImportError, OSError):
            pass

def unlock_file(f):
    """Release lock."""
    if sys.platform.startswith('win'):
        try:
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        except (ImportError, OSError):
            pass
    else:
        try:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        except (ImportError, OSError):
            pass
