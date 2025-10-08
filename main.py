"""
Simple Daily Quote CLI.

Behavior:
- By default prints a deterministic "quote of the day" chosen from a cached quotes file (quotes.json).
- --refresh : fetches quotes from a remote API and updates the local cache.
- --all     : prints all cached quotes.
Cache file: ./quotes.json
Remote source used: https://type.fit/api/quotes (no external deps)
"""
import argparse
import json
import os
import sys
import urllib.request
from datetime import date
from typing import List, Dict, Optional

CACHE_FILE = os.path.join(os.path.dirname(__file__), "quotes.json")
REMOTE_URL = "https://type.fit/api/quotes"


def load_local_quotes(path: str = CACHE_FILE) -> List[Dict[str, Optional[str]]]:
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return [normalize_quote(q) for q in data]
    except Exception:
        pass
    return []


def normalize_quote(q) -> Dict[str, Optional[str]]:
    if isinstance(q, dict):
        return {"text": q.get("text") or "", "author": q.get("author") or None}
    if isinstance(q, str):
        return {"text": q.strip(), "author": None}
    return {"text": "", "author": None}


def save_quotes(quotes: List[Dict[str, Optional[str]]], path: str = CACHE_FILE) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(quotes, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Failed to save cache: {e}", file=sys.stderr)


def fetch_remote_quotes(url: str = REMOTE_URL) -> List[Dict[str, Optional[str]]]:
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            raw = resp.read().decode("utf-8")
            data = json.loads(raw)
            if isinstance(data, list):
                return [normalize_quote(item) for item in data if (isinstance(item, dict) and item.get("text"))]
    except Exception as e:
        print(f"Failed to fetch remote quotes: {e}", file=sys.stderr)
    return []


def get_daily_quote(quotes: List[Dict[str, Optional[str]]], for_date: Optional[date] = None) -> Optional[Dict[str, Optional[str]]]:
    if not quotes:
        return None
    d = for_date or date.today()
    index = d.toordinal() % len(quotes)
    return quotes[index]


def format_quote(q: Dict[str, Optional[str]]) -> str:
    author = q.get("author") or "Unknown"
    text = q.get("text") or ""
    return f"\"{text}\"\n  — {author}"


def parse_args():
    p = argparse.ArgumentParser(description="Daily Quote CLI")
    p.add_argument("--refresh", "-r", action="store_true", help="Fetch quotes from remote and update local cache")
    p.add_argument("--all", "-a", action="store_true", help="Print all cached quotes")
    p.add_argument("--date", "-d", type=str, help="Show quote for a specific date (YYYY-MM-DD)")
    return p.parse_args()


def main():
    args = parse_args()

    quotes = load_local_quotes()

    if args.refresh or not quotes:
        fetched = fetch_remote_quotes()
        if fetched:
            quotes = fetched
            save_quotes(quotes)
        elif not quotes:
            print("No quotes available (failed to fetch and no cache).", file=sys.stderr)
            sys.exit(1)

    if args.all:
        for i, q in enumerate(quotes, 1):
            print(f"{i}. {format_quote(q)}\n")
        return

    target_date = None
    if args.date:
        try:
            year, month, day = (int(x) for x in args.date.split("-"))
            target_date = date(year, month, day)
        except Exception:
            print("Invalid date format. Use YYYY-MM-DD.", file=sys.stderr)
            sys.exit(2)

    q = get_daily_quote(quotes, target_date)
    if not q:
        print("No quote available.", file=sys.stderr)
        sys.exit(1)

    print(format_quote(q))


if __name__ == "__main__":
    main()
