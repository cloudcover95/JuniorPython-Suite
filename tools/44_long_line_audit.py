#!/usr/bin/env python3
"""Long line audit: report text lines longer than a limit, per file (read-only, stdlib)."""
import argparse
import os
import sys

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv"}


def is_text(path):
    try:
        with open(path, "rb") as fh:
            return b"\0" not in fh.read(2048)
    except OSError:
        return False


def audit_file(path, limit):
    hits = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for no, line in enumerate(fh, 1):
                n = len(line.rstrip("\r\n"))
                if n > limit:
                    hits.append((no, n))
    except OSError:
        pass
    return hits


def walk(root, exts):
    for dirpath, dirnames, filenames in os.walk(root, onerror=lambda e: None):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if exts and os.path.splitext(name)[1] not in exts:
                continue
            p = os.path.join(dirpath, name)
            if os.path.islink(p) or not is_text(p):
                continue
            yield p


def main(argv=None):
    ap = argparse.ArgumentParser(description="Report lines longer than a limit. Read-only.")
    ap.add_argument("path", nargs="?", default=".", help="directory to scan")
    ap.add_argument("--limit", type=int, default=100, help="max line length (default 100)")
    ap.add_argument("--ext", action="append", default=[], help="only this extension, e.g. .py (repeatable)")
    ap.add_argument("--top", type=int, default=10, help="show N worst files")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.path):
        print(f"not a directory: {a.path}", file=sys.stderr)
        return 2
    exts = {e if e.startswith(".") else "." + e for e in a.ext}
    scanned = 0
    results = []
    for p in walk(os.path.abspath(a.path), exts):
        scanned += 1
        hits = audit_file(p, a.limit)
        if hits:
            results.append((len(hits), max(n for _, n in hits), hits[0][0], p))
    results.sort(key=lambda r: (-r[0], r[3]))
    total = sum(r[0] for r in results)
    print(f"scanned={scanned} files_with_long_lines={len(results)} long_lines={total} limit={a.limit}")
    for count, longest, first, p in results[:max(0, a.top)]:
        print(f"{count:6d} lines  longest={longest:5d}  first=L{first}  {p}")
    return 1 if results else 0


if __name__ == "__main__":
    sys.exit(main())
