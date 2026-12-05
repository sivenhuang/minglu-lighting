import argparse, glob, json, os
from urllib.parse import quote, unquote, unquote_plus

mapping = json.load(open('tmp/image_rename_map.json', encoding='utf-8'))
pairs = {}
for old, new in mapping.items():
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

print('files to update:', len(changed))
for f in changed[:20]:
    print('  ', f)

import re
missing = set()
for f in files:
    s = open(f, encoding='utf-8', errors='ignore').read()
    for m in re.finditer(r'assets/images/([^"\')\s,]+\.(?:webp|jpg|jpeg|png))', s, re.I):
        p = 'assets/images/' + unquote(m.group(1))
        if not os.path.exists(p):
            missing.add(m.group(1))
print('missing refs:', len(missing))
for m in sorted(missing)[:15]:
    print('  ', m)
