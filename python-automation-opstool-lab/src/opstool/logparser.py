"""Parse web access logs (combined / nginx format) and summarise them.

The library functions accept *lines*, not files, so the same code
can parse local files, output fetched over SSH, or `docker logs` output.
"""
import argparse
import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable

log = logging.getLogger(__name__)

LINE_RE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] '
    r'"(?P<method>[A-Z]+) (?P<path>\S+) [^"]*" '
    r'(?P<status>\d{3}) (?P<size>\d+|-)'
)

def parse_line(line: str) -> dict | None:
    """Parse one log line.

    Return a dict with keys ip, ts, method, path (str), status (int), size (int)
    or None if the line does not match LINE_RE. A size of "-" counts as 0.
    """
    m = LINE_RE.match(line)
    if not m:
        return None
    d = m.groupdict()
    return {
        "ip": d["ip"],
        "ts": d["ts"],
        "method": d["method"],
        "path": d["path"],
        "status": int(d["status"]),
        "size": 0 if d["size"] == "-" else int(d["size"]),
    }

def summarize(lines: Iterable[str], top: int = 3) -> dict:
    """Summarise an iterable of log lines.

    Blank lines are ignored entirely. Every other line counts towards
    total_lines; lines that parse_line() rejects count as malformed and are
    logged at DEBUG level with their 1-based line number.
    """
    total = parsed = total_bytes = 0
    statuses, ips, paths, err_ips = Counter(), Counter(), Counter(), Counter()

    for lineno, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line:
            continue
        total += 1
        rec = parse_line(line)
        if rec is None:
            log.debug("line %d malformed: %.60s", lineno, line)
            continue
        parsed += 1
        total_bytes += rec["size"]
        statuses[rec["status"]] += 1
        ips[rec["ip"]] += 1
        paths[rec["path"]] += 1
        if rec["status"] >= 500:
            err_ips[rec["ip"]] += 1

    errors_5xx = sum(c for s, c in statuses.items() if s >= 500)
    return {
        "total_lines": total,
        "parsed": parsed,
        "malformed": total - parsed,
        "total_bytes": total_bytes,
        "status_counts": {str(k): statuses[k] for k in sorted(statuses)},
        "error_rate_5xx": round(errors_5xx / parsed * 100, 2) if parsed else 0.0,
        "top_ips": ips.most_common(top),
        "top_paths": paths.most_common(top),
        "top_5xx_ips": err_ips.most_common(top),
    }

def format_text(summary: dict, source: str) -> str:
    out = [
        f"File: {source}",
        f"Lines: {summary['total_lines']} (parsed {summary['parsed']}, malformed {summary['malformed']})",
        f"Bytes served: {summary['total_bytes']}",
        f"5xx error rate: {summary['error_rate_5xx']}%",
        "Status codes:",
    ]
    out += [f"  {code}: {count}" for code, count in summary["status_counts"].items()]
    out.append("Top IPs:")
    out += [f"  {ip:<15} {count}" for ip, count in summary["top_ips"]]
    out.append("Top paths:")
    out += [f"  {p:<15} {count}" for p, count in summary["top_paths"]]
    out.append("Top 5xx IPs:")
    out += [f"  {ip:<15} {count}" for ip, count in summary["top_5xx_ips"]]
    return "\n".join(out)

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="logparse", description="Summarise a combined-format access log."
    )
    parser.add_argument("logfile", type=Path, help="path to the access log")
    parser.add_argument("--top", type=int, default=3, help="entries in top-N lists (default: 3)")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("-v", "--verbose", action="store_true", help="show malformed lines")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
    if not args.logfile.is_file():
        parser.error(f"no such file: {args.logfile}")
    if args.top < 1:
        parser.error("--top must be >= 1")

    summary = summarize(args.logfile.read_text(encoding="utf-8").splitlines(), args.top)
    if args.format == "json":
        print(json.dumps(summary, indent=2))
    else:
        print(format_text(summary, str(args.logfile)))
    return 0

if __name__ == "__main__":
    sys.exit(main())
