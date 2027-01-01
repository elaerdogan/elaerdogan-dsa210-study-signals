"""Extract course-specific daily user-message counts without saving any chat text."""
import argparse
import csv
import json
import io
import zipfile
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

def iter_json_array(stream, block_size=1024*1024):
    """Yield array items without loading the entire export into memory."""
    decoder = json.JSONDecoder()
    buffer = ""
    pos = 0
    eof = False

    def fill():
        nonlocal buffer, pos, eof
        chunk = stream.read(block_size)
        if not chunk:
            eof = True
        buffer = buffer[pos:] + chunk
        pos = 0

    def skip_space():
        nonlocal pos
        while True:
            while pos < len(buffer) and buffer[pos].isspace():
                pos += 1
            if pos < len(buffer) or eof:
                return
            fill()

    fill()
    skip_space()
    if pos >= len(buffer) or buffer[pos] != "[":
        raise ValueError("Expected a JSON array of conversation objects.")
    pos += 1
    skip_space()
    if pos < len(buffer) and buffer[pos] == "]":
        pos += 1
    else:
        while True:
            skip_space()
            while True:
                try:
                    item, end = decoder.raw_decode(buffer, pos)
                    pos = end
                    break
                except json.JSONDecodeError:
                    if eof:
                        raise ValueError("Invalid or truncated conversations JSON.")
                    fill()
            if not isinstance(item, dict):
                raise ValueError("Expected conversation objects inside the JSON array.")
            yield item
            skip_space()
            if pos >= len(buffer):
                raise ValueError("Unterminated conversations array.")
            sep = buffer[pos]
            pos += 1
            if sep == "]":
                break
            if sep != ",":
                raise ValueError("Invalid conversations array separator.")
    skip_space()
    if pos < len(buffer):
        raise ValueError("Unexpected data after conversations array.")

def iter_conversations(path):
    """Read conversation JSON (including split exports) or an export ZIP."""
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            members = [m for m in z.namelist()
                       if re.fullmatch(r"conversations(?:[-_]\d+)?\.json", Path(m).name, re.I)]
            if not members:
                raise ValueError("No conversations JSON files found in the ZIP.")
            for name in sorted(members):
                with z.open(name) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig") as stream:
                    yield from iter_json_array(stream)
    else:
        with path.open(encoding="utf-8-sig") as stream:
            yield from iter_json_array(stream)

def extract(paths, audit=None):
    from datetime import date, timedelta
    history_ranges = []
    if audit is None:
        with open("data/historical_exams.csv") as f:
            for row in csv.DictReader(f):
                exam = date.fromisoformat(row["exam_date"])
                history_ranges.append(((exam-timedelta(days=14)).isoformat(), (exam-timedelta(days=1)).isoformat()))
    terms = Path("private/exclude.txt").read_text(encoding="utf-8").splitlines()
    excluded = [re.compile(r"\b"+re.escape(t.strip())+r"\b", re.I) for t in terms if t.strip()]
    def flagged(text):
        return any(p.search(text) for p in excluded)
    counts = Counter()
    quality = Counter()
    seen = set()
    dates = []
    for path in paths:
        for conversation in iter_conversations(path):
            title = conversation.get("title") or ""
            if conversation.get("current_node") not in (conversation.get("mapping") or {}):
                quality["skipped_conversations_missing_branch"] += 1
                continue
            messages = list(branch_messages(conversation))
            if flagged(title) or any(flagged(part) for m in messages
                    for part in (m.get("content") or {}).get("parts", []) if isinstance(part, str)):
                quality["excluded_threads"] += 1
                continue
            for msg in messages:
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
                if not ((audit is not None and "2026-10-02" <= day <= "2026-12-22") or any(a <= day <= b for a,b in history_ranges)):
                    continue
                dates.append(day)
                parts = (msg.get("content") or {}).get("parts") or []
                text = " ".join(p for p in parts if isinstance(p, str))
                course, reason = classify(text, title)
                quality[reason] += 1
                if audit is not None and "2026-10-02" <= day <= "2026-12-22":
                    audit[day, course or "-", reason] += 1
                if course:
                    counts[day, course] += 1
    return counts, quality, dates

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", nargs="+", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--quality-output", type=Path, help="Optional aggregate extraction diagnostics (no chat text).")
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    audit = Counter()
    counts, quality, dates = extract(args.input, audit)
    if args.audit:
        args.audit.parent.mkdir(parents=True, exist_ok=True)
        with args.audit.open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["date", "course", "method", "count"])
            for (day, course, method), count in sorted(audit.items()):
                writer.writerow([day, course, method, count])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "course", "message_count"])
        for (day, course), count in sorted(counts.items()):
            w.writerow([day, course, count])
    if args.quality_output:
        args.quality_output.parent.mkdir(parents=True, exist_ok=True)
        summary = {"classification_totals": dict(quality), "observed_start": min(dates) if dates else None, "observed_end": max(dates) if dates else None, "unique_valid_user_messages": len(dates)}
        args.quality_output.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Classification totals:", dict(quality))
    if dates: print("Observed timestamp range (not guaranteed coverage):", min(dates), max(dates))
    print("Saved aggregate only:", args.output)
if __name__ == "__main__":
    main()
