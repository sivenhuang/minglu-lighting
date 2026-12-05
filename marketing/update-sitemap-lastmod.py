#!/usr/bin/env python3
"""Sync sitemap.xml <lastmod> with each page's last git commit date.
Only moves dates forward (max of existing lastmod and git date)."""
import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITEMAP = ROOT / "sitemap.xml"
BASE = "https://minglulighting.com/"

BLOCK_RE = re.compile(
    r'(  <url>\s*<loc>(?P<loc>[^<]+)</loc>\s*<lastmod>)(?P<date>[^<]+)(?P<tail></lastmod>.*?</url>)',
    re.S,
)


def git_date(rel):
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%ad", "--date=short", "--", rel],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
        ).decode("utf-8").strip()
    except subprocess.CalledProcessError:
        return None
    return out or None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    text = SITEMAP.read_text(encoding="utf-8")
    changes = []

    def repl(m):
        loc = m.group("loc")
        old = m.group("date")
        rel = loc[len(BASE):] if loc.startswith(BASE) else loc
        if not rel:
            rel = "index.html"
        g = git_date(rel)
        new = max(old, g) if g else old
        if new != old:
            changes.append((rel, old, g, new))
        return m.group(1) + new + m.group("tail")

    updated = BLOCK_RE.sub(repl, text)

    print(f"{'FILE':60} {'OLD':12} {'GIT':12} {'NEW':12}")
    for rel, old, g, new in changes:
        print(f"{rel:60} {old:12} {str(g):12} {new:12}")
    print(f"total changed: {len(changes)}")

    if not args.dry_run and changes:
        SITEMAP.write_text(updated, encoding="utf-8")
        print("sitemap.xml written")


if __name__ == "__main__":
    main()
