#!/usr/bin/env python3
"""Import audit: list top-level imports across a Python tree and flag non-stdlib modules. Stdlib only, read-only."""
import argparse, ast, json, os, sys

SKIP = {".git", "node_modules", "__pycache__", ".venv"}


def imports_of(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        tree = ast.parse(f.read(), filename=path)
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mods.add(node.module.split(".")[0])
    return mods


def audit(root):
    local = set()
    files = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP)
        for fn in sorted(fns):
            if fn.endswith(".py"):
                files.append(os.path.join(dp, fn))
                local.add(fn[:-3])
    std = set(sys.stdlib_module_names)
    out = []
    for p in files:
        try:
            mods = imports_of(p)
        except (SyntaxError, ValueError, OSError) as e:
            out.append({"file": os.path.relpath(p, root), "error": str(e)[:100], "third_party": []})
            continue
        third = sorted(m for m in mods if m not in std and m not in local and m != "__future__")
        out.append({"file": os.path.relpath(p, root), "third_party": third})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Flag non-stdlib imports in a Python tree (AST based, read-only).")
    ap.add_argument("root", nargs="?", default=".", help="directory to scan")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any third-party import is found")
    a = ap.parse_args(argv)
    res = audit(a.root)
    bad = [r for r in res if r["third_party"] or r.get("error")]
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for r in bad:
            print(r["file"], "ERROR " + r["error"] if r.get("error") else ",".join(r["third_party"]))
        print("files=%d flagged=%d" % (len(res), len(bad)))
    return 1 if (a.strict and bad) else 0


if __name__ == "__main__":
    sys.exit(main())
