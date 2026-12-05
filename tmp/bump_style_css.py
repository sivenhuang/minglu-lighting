import os
import re

patt = re.compile(r'style\.css\?v=(\d+)')
files = []
versions = set()
for dp, dn, fn in os.walk('.'):
    dn[:] = [d for d in dn if d not in ('.git', 'tmp', 'output', 'node_modules')]
    for f in fn:
        if not f.endswith('.html'):
            continue
        p = os.path.join(dp, f)
        s = open(p, encoding='utf-8').read()
        m = patt.search(s)
        if m:
            versions.add(m.group(1))
            files.append((p, s))

print('版本:', sorted(versions), '文件', len(files))
cur = versions.pop()
nxt = str(int(cur) + 1)
for p, s in files:
    open(p, 'w', encoding='utf-8', newline='').write(patt.sub('style.css?v=' + nxt, s))
print('style.css v=%s -> v=%s (%d files)' % (cur, nxt, len(files)))
