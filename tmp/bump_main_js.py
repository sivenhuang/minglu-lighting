import os
import re

root = '.'
patt = re.compile(r'main\.js\?v=(\d+)')
changed = 0
versions = set()
files = []
for dp, dn, fn in os.walk(root):
    dn[:] = [d for d in dn if d not in ('.git', 'tmp', 'output', 'node_modules')]
    for f in fn:
        if not f.endswith('.html'):
            continue
        p = os.path.join(dp, f)
        s = open(p, encoding='utf-8').read()
        m = patt.search(s)
        if not m:
            continue
        versions.add(m.group(1))
        files.append((p, s))

print('现有版本:', sorted(versions), '| 文件数', len(files))
if len(versions) != 1:
    print('!! 版本不一致，终止')
    raise SystemExit(1)

cur = versions.pop()
nxt = str(int(cur) + 1)
for p, s in files:
    s2 = patt.sub('main.js?v=' + nxt, s)
    open(p, 'w', encoding='utf-8', newline='').write(s2)
    changed += 1
print('main.js v=%s -> v=%s，改写 %d 个 HTML' % (cur, nxt, changed))
