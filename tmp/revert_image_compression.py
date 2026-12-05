"""Revert only the image compression from commit 9b578ea.

Restores image references (webp -> original jpg/png) in text files using the
full D->A rename list from git, leaving title/meta/Cookie changes intact.
Run with --dry-run first.
"""
import argparse, glob, json, os, re, subprocess
from urllib.parse import quote, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
IMG_ROOT = 'assets/images/'

# Build full rename map from git diff (196 pairs), not the partial json (147).
raw = subprocess.check_output(
    ['git', 'diff', '--name-status', '-z', '2b2a2f9', '9b578ea', '--', IMG_ROOT]
).decode('utf-8').rstrip('\0').split('\0')
deleted, added = set(), set()
i = 0
while i < len(raw):
    st, path = raw[i], raw[i + 1]
    if st == 'D':
        deleted.add(path[len(IMG_ROOT):])
    elif st == 'A':
        added.add(path[len(IMG_ROOT):])
    i += 2

mapping = {}
for old in deleted:
    new = old.rsplit('.', 1)[0] + '.webp'
    if new in added:
        mapping[new] = old

pairs = {}
for new, old in mapping.items():
    pairs[new] = old
    pairs[quote(new, safe='/')] = quote(old, safe='/')
    if ' ' in new:
        pairs[quote(new, safe='/').replace('%20', '+')] = quote(old, safe='/').replace('%20', '+')

files = [f.replace('\\', '/') for f in glob.glob('**/*', recursive=True)
         if f.lower().endswith(('.html', '.js', '.xml', '.css'))
         and not f.replace('\\', '/').startswith(('tmp/', 'output/', '.git/'))]

ap = argparse.ArgumentParser()
ap.add_argument('--dry-run', action='store_true')
args = ap.parse_args()

print('rename pairs:', len(mapping), '| text files scanned:', len(files))
changed = []
for f in files:
    s = open(f, encoding='utf-8', errors='ignore').read()
    o = s
    for new, old in pairs.items():
        if new in s:
            s = s.replace(new, old)
    if s != o:
        changed.append(f)
        if not args.dry_run:
            open(f, 'w', encoding='utf-8', newline='\n').write(s)
print('files changed:', len(changed))

missing = set()
for f in files:
    s = open(f, encoding='utf-8', errors='ignore').read()
    for m in re.finditer(r'assets/images/([^"\')\s,]+\.(?:webp|jpg|jpeg|png))', s, re.I):
        p = IMG_ROOT + unquote(m.group(1))
        if not os.path.exists(p):
            missing.add(m.group(1))
print('missing refs:', len(missing))
for m in sorted(missing)[:20]:
    print('  ', m)
