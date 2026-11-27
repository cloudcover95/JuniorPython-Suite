#!/usr/bin/env python3
"""File age report: bucket files under a path by modification age (read-only, stdlib)."""
import argparse
import os
import sys
import time

BUCKETS = [("<1d", 86400), ("<7d", 7 * 86400), ("<30d", 30 * 86400),
           ("<180d", 180 * 86400), ("<365d", 365 * 86400), (">=365d", None)]


def human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n}B" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024


def bucket_for(age):
    for label, limit in BUCKETS:
        if limit is None or age < limit:
            return label


def scan(root, now, include_hidden):
    stats = {label: [0, 0] for label, _ in BUCKETS}
    oldest = []
    for dirpath, dirnames, filenames in os.walk(root, onerror=lambda e: None):
        if not include_hidden:
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            filenames = [f for f in filenames if not f.startswith(".")]
        for name in filenames:
            p = os.path.join(dirpath, name)
            try:
                if os.path.islink(p):
                    continue
                st = os.stat(p)
            except OSError:
                continue
            age = max(0, now - st.st_mtime)
            b = stats[bucket_for(age)]
            b[0] += 1
            b[1] += st.st_size
            oldest.append((age, p))
    oldest.sort(reverse=True)
    return stats, oldest


def main(argv=None):
    ap = argparse.ArgumentParser(description="Bucket files by modification age. Read-only.")
    ap.add_argument("path", nargs="?", default=".", help="directory to scan")
    ap.add_argument("--top", type=int, default=5, help="show N oldest files")
    ap.add_argument("--hidden", action="store_true", help="include dotfiles")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.path):
        print(f"not a directory: {a.path}", file=sys.stderr)
        return 2
    stats, oldest = scan(os.path.abspath(a.path), time.time(), a.hidden)
    print(f"{'age':<8}{'files':>8}{'size':>12}")
    for label, _ in BUCKETS:
        c, s = stats[label]
        print(f"{label:<8}{c:>8}{human(s):>12}")
    for age, p in oldest[:max(0, a.top)]:
        print(f"{age / 86400:8.1f}d  {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
