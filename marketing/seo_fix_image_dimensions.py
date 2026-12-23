# -*- coding: utf-8 -*-
"""Add intrinsic width/height attributes to <img> tags on site HTML pages.

Read-only with --dry-run. Resolves local image paths (URL-decoded, ?v= stripped)
and reads intrinsic dimensions with Pillow so the browser can reserve layout
space before images load (CLS fix).
"""
import argparse, glob, os, re, urllib.parse
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
SRC_RE = re.compile(r"""(?<![\w.])src\s*=\s*["']([^"']+)["']""", re.I)

def site_html_files():
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    for sub in ("blog", "category", "product", "lp"):
        files.extend(sorted(glob.glob(os.path.join(ROOT, sub, "*.html"))))
    return files

def resolve_src(html_path, src):
    clean = src.split("?", 1)[0].split("#", 1)[0]
    clean = urllib.parse.unquote(clean)
    if clean.startswith("data:"):
        return None
    for prefix in ("https://minglulighting.com/", "http://minglulighting.com/"):
        if clean.startswith(prefix):
            clean = "/" + clean[len(prefix):]
    if clean.startswith("http://") or clean.startswith("https://"):
        return None
    if clean.startswith("/"):
        return os.path.join(ROOT, clean.lstrip("/"))
    return os.path.normpath(os.path.join(os.path.dirname(html_path), clean))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    files = site_html_files()
    patched_files = 0
    patched_tags = 0
    missing = []
    cache = {}

    for path in files:
        with open(path, "r", encoding="utf-8", newline="") as f:
            html = f.read()
        changed = False

        def fix_tag(m):
            nonlocal changed, patched_tags
            tag = m.group(0)
            if re.search(r"\bwidth\s*=", tag, re.I) and re.search(r"\bheight\s*=", tag, re.I):
                return tag
            sm = SRC_RE.search(tag)
            if not sm:
                return tag
            local = resolve_src(path, sm.group(1))
            if not local or not os.path.isfile(local):
                missing.append((os.path.relpath(path, ROOT), sm.group(1)))
                return tag
            if local not in cache:
                try:
                    with Image.open(local) as im:
                        cache[local] = im.size
                except Exception:
                    cache[local] = None
            size = cache[local]
            if not size:
                missing.append((os.path.relpath(path, ROOT), sm.group(1)))
                return tag
            w, h = size
            attrs = ""
            if not re.search(r"\bwidth\s*=", tag, re.I):
                attrs += ' width="%d"' % w
            if not re.search(r"\bheight\s*=", tag, re.I):
                attrs += ' height="%d"' % h
            # insert before trailing "/>" or ">"
            if tag.endswith("/>"):
                new_tag = tag[:-2].rstrip() + attrs + " />"
            else:
                new_tag = tag[:-1].rstrip() + attrs + ">"
            changed = True
            patched_tags += 1
            return new_tag

        new_html = IMG_RE.sub(fix_tag, html)
        if changed:
            patched_files += 1
            if not args.dry_run:
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(new_html)

    print("files scanned:", len(files))
    print("files patched:", patched_files, "img tags patched:", patched_tags)
    print("unresolved src:", len(missing), "unique:", len(set(m[1] for m in missing)))
    for u in sorted(set(m[1] for m in missing))[:20]:
        print("  ", u)

if __name__ == "__main__":
    main()
