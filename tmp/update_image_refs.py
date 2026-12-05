import json, glob, os
from urllib.parse import quote, unquote

mapping = json.load(open('tmp/image_rename_map.json', encoding='utf-8'))
# build replacement variants: raw, url-encoded full, and encoded relative path
pairs = {}
for old, new in mapping.items():
    pairs[old] = new
    pairs[quote(old, safe='/')] = quote(new, safe='/')
    # quote with spaces as %20 (default) already; add plus-style if spaces exist
    if ' ' in old:
        pairs[quote(old, safe='/').replace('%20', '+')] = quote(new, safe='/').replace('%20', '+')

files = [f.replace('\\', '/') for f in glob.glob('**/*', recursive=True)
         if f.lower().endswith(('.html', '.js', '.xml', '.css'))
         and not f.replace('\\', '/').startswith(('tmp/', 'output/', '.git/'))]

total = 0
for f in files:
    s = open(f, encoding='utf-8', errors='ignore').read()
    o = s
    for old, new in pairs.items():
        if old in s:
            s = s.replace(old, new)
    if s != o:
        open(f, 'w', encoding='utf-8', newline='\n').write(s)
        total += 1
print('files updated:', total)

# verify no dangling refs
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
