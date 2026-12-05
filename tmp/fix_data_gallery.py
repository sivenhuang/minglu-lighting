"""Sync galleryImages + image in products-data.js for the 4 fixed pages."""
import os, re
from urllib.parse import quote

PAGES = {
    'p22': 'products/TR348/lb',
    'p136': 'products/TK348/lb',
    'p139': 'products/MTR/lb',
    'p148': 'products/TSP/lb',
}

f = 'assets/js/products-data.js'
s = open(f, encoding='utf-8').read()

def disk_images(lbdir):
    p = 'assets/images/' + lbdir
    files = [x for x in os.listdir(p) if x.lower().endswith(('.webp', '.jpg', '.jpeg', '.png'))]
    def key(x):
        s = os.path.splitext(x)[0]
        return (0, int(s)) if s.isdigit() else (1, s)
    return sorted(files, key=key)

for pid, lbdir in PAGES.items():
    urls = ['assets/images/' + lbdir + '/' + quote(x, safe='/') for x in disk_images(lbdir)]
    # locate product entry by id, then replace image field and galleryImages array within that entry
    idm = re.search(r'\{id:"' + pid + r'"', s)
    if not idm:
        print(pid, 'ID NOT FOUND'); continue
    start = idm.start()
    # find end of this entry: next '{id:"' after start
    nm = re.search(r'\{id:"', s[start+10:])
    end = start + 10 + nm.start() if nm else len(s)
    block = s[start:end]
    arr = '["' + '","'.join(urls) + '"]'
    block2 = re.sub(r'galleryImages:\[[^\]]*\]', 'galleryImages:' + arr, block, count=1)
    block2 = re.sub(r'image:"assets/images/[^"]+"', 'image:"' + urls[0] + '"', block2, count=1)
    if block == block2:
        print(pid, 'NO CHANGE'); continue
    s = s[:start] + block2 + s[end:]
    print(pid, 'image ->', urls[0], '| gallery count', len(urls))

open(f, 'w', encoding='utf-8', newline='\n').write(s)
