import re, glob, html, sys

APPLY = '--apply' in sys.argv


def shorten(d):
    d = html.unescape(d).strip()
    d = re.sub(r'\s+', ' ', d)
    if len(d) <= 160:
        return d, False
    limit = 158
    cut = d[:limit]
    # prefer last complete sentence ending before limit
    best = -1
    for m in re.finditer(r'[.!?]\s', cut):
        if m.start() >= 90:
            best = m.start() + 1
    if best > 0:
        return d[:best].strip(), True
    # else word boundary
    i = cut.rfind(' ')
    if i > 100:
        return cut[:i].rstrip(' ,;:-'), True
    return cut.rstrip(' ,;:-'), True


files = [f.replace('\\', '/') for f in glob.glob('**/*.html', recursive=True)
         if not f.replace('\\', '/').startswith(('tmp/', 'output/', '.git/', 'marketing/'))]

n = 0
for f in files:
    s = open(f, encoding='utf-8', errors='ignore').read()
    m = re.search(r'<meta name="description" content="([^"]*)"', s)
    if not m:
        continue
    old = html.unescape(m.group(1))
    if len(old) <= 165:
        continue
    new, cut = shorten(old)
    s = s[:m.start(1)] + html.escape(new, quote=True) + s[m.end(1):]
    if APPLY:
        open(f, 'w', encoding='utf-8', newline='\n').write(s)
    n += 1
    if n <= 15:
        print(f, len(old), '->', len(new))
        print('  ', new)

print('meta updated:', n, 'APPLY' if APPLY else 'DRY RUN')
