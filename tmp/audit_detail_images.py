import re
import glob
import os
from urllib.parse import unquote

D = open('assets/js/products-data.js', encoding='utf-8').read()
prod = {}
for m in re.finditer(r'\{id:"(p[^"]+|DB-820)"', D):
    start = m.start()
    nxt = D.find('{id:"p', start + 10)
    seg = D[start:(nxt if nxt > 0 else len(D))]
    dm = re.search(r'detailImages:\[([^\]]*)\]', seg)
    prod[m.group(1)] = [unquote(x) for x in re.findall(r'"assets/images/([^"]+)"', dm.group(1))] if dm else []

mismatch = []
no_data = []
for f in sorted(glob.glob('product/*.html')):
    pid = os.path.basename(f)[:-5]
    s = open(f, encoding='utf-8').read()
    hm = re.search(r'<div class="detail-images-grid" id="detailImagesGrid">(.*?)</div>', s, re.S)
    html = [unquote(x) for x in re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', hm.group(1))] if hm else []
    data = prod.get(pid)
    if data is None:
        no_data.append((pid, len(html)))
        continue
    if html != data:
        mismatch.append((pid, len(html), len(data)))

print('products with detailImages field:', sum(1 for v in prod.values() if v))
print('no data entry:', len(no_data), no_data[:10])
print('mismatch:', len(mismatch))
for x in mismatch[:40]:
    print(' ', x)
