"""Fix dangling image refs: if original jpg/png is gone but same-stem webp exists,
rewrite the reference to webp. Independent of rename mapping."""
import glob, os, re, sys
from urllib.parse import unquote, quote

ROOT = 'assets/images'
ap_dry = '--dry-run' in sys.argv

files = [f.replace('\\', '/') for f in glob.glob('**/*', recursive=True)
         if f.lower().endswith(('.html', '.js', '.xml', '.css'))
         and not f.replace('\\', '/').startswith(('tmp/', 'output/', '.git/'))]

pat = re.compile(r'assets/images/([^"\')\s,]+\.(?:jpg|jpeg|png))', re.I)
fixed_total = 0
missing_after = set()

for f in files:
    s = open(f, encoding='utf-8', errors='ignore').read()
    o = s
    def repl(m):
        global fixed_total
        enc = m.group(1)
        dec = unquote(enc)
        p = ROOT + '/' + dec
        if not os.path.exists(p):
            w = p.rsplit('.', 1)[0] + '.webp'
            if os.path.exists(w):
                fixed_total += 1
                newenc = enc.rsplit('.', 1)[0] + '.webp'
                return 'assets/images/' + newenc
        return m.group(0)
    s = pat.sub(repl, s)
    if s != o and not ap_dry:
        open(f, 'w', encoding='utf-8', newline='\n').write(s)

for f in files:
    s = open(f, encoding='utf-8', errors='ignore').read()
    for m in re.finditer(r'assets/images/([^"\')\s,]+\.(?:webp|jpg|jpeg|png))', s, re.I):
        p = ROOT + '/' + unquote(m.group(1))
        if not os.path.exists(p):
            missing_after.add(m.group(1))

print('refs fixed:', fixed_total)
print('missing after:', len(missing_after))
for m in sorted(missing_after)[:20]:
    print('  ', m)
