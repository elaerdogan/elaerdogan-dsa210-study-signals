"""Extract course-specific daily user-message counts without saving any chat text."""
import argparse
import csv
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

COURSES = ("MATH204", "MATH306", "IE303", "IE311", "DSA210", "MKTG301")
PATTERNS = {c: re.compile(r"(?<![A-Z0-9])" + c[:-3] + r"[\s_-]*" + c[-3:] + r"(?![A-Z0-9])", re.I) for c in COURSES}
TZ = ZoneInfo("Europe/Istanbul")

def matches(text):
    return {c for c, p in PATTERNS.items() if p.search(text or "")}

def classify(message, title):
    direct = matches(message)
    if len(direct) == 1: return next(iter(direct)), "message"
    if len(direct) > 1: return None, "ambiguous"
    fallback = matches(title)
    if len(fallback) == 1: return next(iter(fallback)), "title"
    return None, "ambiguous" if fallback else "unmatched"

def branch_messages(conversation):
    mapping = conversation.get("mapping") or {}
    node = conversation.get("current_node")
    if node not in mapping:
        return
    visited = set()
    while node in mapping and node not in visited:
        visited.add(node)
        entry = mapping[node]
        if entry.get("message"):
            yield entry["message"]
        node = entry.get("parent")

def extract(paths):
    counts = Counter()
    quality = Counter()
    seen = set()
    dates = []
    for path in paths:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError("Expected an array of conversation objects; inspect the export format locally.")
        for conversation in payload:
            title = conversation.get("title") or ""
            if conversation.get("current_node") not in (conversation.get("mapping") or {}):
                quality["skipped_conversations_missing_branch"] += 1
                continue
            for msg in branch_messages(conversation):
                if (msg.get("author") or {}).get("role") != "user":
                    continue
                mid = msg.get("id")
                if not mid:
                    quality["missing_id"] += 1
                    continue
                if mid in seen:
                    quality["duplicate"] += 1
                    continue
                seen.add(mid)
                try:
                    day = datetime.fromtimestamp(float(msg["create_time"]), TZ).date().isoformat()
                except (KeyError, TypeError, ValueError, OverflowError, OSError):
                    quality["invalid_timestamp"] += 1
                    continue
                dates.append(day)
                parts = (msg.get("content") or {}).get("parts") or []
                text = " ".join(p for p in parts if isinstance(p, str))
                course, reason = classify(text, title)
                quality[reason] += 1
                if course:
                    counts[day, course] += 1
    return counts, quality, dates

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", nargs="+", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    counts, quality, dates = extract(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "course", "message_count"])
        for (day, course), count in sorted(counts.items()):
            w.writerow([day, course, count])
    print("Classification totals:", dict(quality))
    if dates: print("Observed timestamp range (not guaranteed coverage):", min(dates), max(dates))
    print("Saved aggregate only:", args.output)
if __name__ == "__main__":
    main()
