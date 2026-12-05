import os, re

old = 'main.js?v=7'
new = 'main.js?v=8'
changed = 0
for dp, dn, fn in os.walk('.'):
    dn[:] = [d for d in dn if d not in ('.git', 'tmp', 'output', 'node_modules', '.playwright-cli')]
    for f in fn:
        if not f.endswith('.html'):
            continue
        p = os.path.join(dp, f)
        s = open(p, encoding='utf-8', errors='ignore').read()
        if old in s:
            s2 = s.replace(old, new)
            open(p, 'w', encoding='utf-8', newline='').write(s2)
            changed += 1
print('main.js 版本升级文件数:', changed)
