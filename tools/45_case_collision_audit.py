"""Case collision audit: find paths in a tree that differ only by letter case.

Such paths clash on case-insensitive filesystems (macOS, Windows). Read only.
Stdlib only. Usage: python case_collision_audit.py [ROOT] [--json]
"""
import argparse
import json
import os
import sys
from collections import defaultdict


def scan(root):
    groups = defaultdict(list)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in dirnames + filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            groups[rel.lower()].append(rel)
    return sorted(sorted(v) for v in groups.values() if len(v) > 1)


def main(argv=None):
    p = argparse.ArgumentParser(description="Report paths that differ only by case.")
    p.add_argument("root", nargs="?", default=".", help="directory to scan")
    p.add_argument("--json", action="store_true", help="emit JSON")
    a = p.parse_args(argv)
    if not os.path.isdir(a.root):
        print("not a directory: " + a.root, file=sys.stderr)
        return 2
    found = scan(a.root)
    if a.json:
        print(json.dumps({"root": a.root, "collisions": found}, indent=2))
    else:
        for g in found:
            print(" | ".join(g))
        print("collision groups: %d" % len(found))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
