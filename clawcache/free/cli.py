"""Command-line interface for ClawCache Free."""
import argparse
import json
import datetime
from pathlib import Path
from ..shared.config import LOG_FILE

def load_logs() -> list:
    if not LOG_FILE.exists():
        return []
    logs = []
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    # Skip entries without timestamp or zero timestamp
                    if entry.get("timestamp", 0) == 0:
                        continue
                    logs.append(entry)
                except json.JSONDecodeError:
                    print(f"Warning: Skipping malformed log line {line_num}")
    except Exception as e:
        print(f"Error reading log file: {e}")
    return logs

def show_report() -> None:
    logs = load_logs()
    # Get today's date in local time
    now_local = datetime.datetime.now().astimezone()
    today_local = now_local.date()
    
    today_logs = []
    for entry in logs:
        ts = entry.get("timestamp")
        if ts and ts > 0:
            try:
                # Convert UTC timestamp to local time
                dt_local = datetime.datetime.fromtimestamp(ts).astimezone()
                if dt_local.date() == today_local:
                    today_logs.append(entry)
            except (ValueError, OSError):
                continue
    
    spent = sum(e.get("cost_usd", 0) for e in today_logs if not e.get("cached"))
    saved = sum(e.get("saved_usd", 0) for e in today_logs)
    total_calls = len(today_logs)
    cached_calls = sum(1 for e in today_logs if e.get("cached"))
    
    print("=" * 50)
    print(f"📊 ClawCache Daily Report ({today_local})")
    print("=" * 50)
    print(f"💰 Spent Today:       ${spent:.4f}")
    print(f"🛡️ Saved via Cache:   ${saved:.4f}")
    print(f"📈 Total API Calls:    {total_calls}")
    print(f"⚡ Cache Hits:         {cached_calls}")
    if total_calls > 0:
        efficiency = (cached_calls / total_calls) * 100
        print(f"🎯 Cache Efficiency:   {efficiency:.1f}%")
    print("-" * 50)
    print("Upgrade to Pro for semantic caching & advanced analytics:")
    print("👉 https://www.clawcache.com/pro")

def main():
    parser = argparse.ArgumentParser(description="ClawCache - LLM Cost Tracker & Cache", prog="clawcache")
    parser.add_argument("--report", action="store_true", help="Show today's spending report")
    parser.add_argument("--version", action="store_true", help="Show version information")
    args = parser.parse_args()
    
    if args.version:
        print("ClawCache Free v0.2.0 (2026 edition)")
        print("License: MIT")
        print("https://www.clawcache.com")
    elif args.report:
        show_report()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
