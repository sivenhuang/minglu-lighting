#!/usr/bin/env python3
"""P1 visual cleanup: replace promo-poster card images with clean product shots."""
import glob
import os
import re
import urllib.parse

# old promo poster -> clean same-series product shot
MAPPING = {
    'assets/images/products/TR408/lb/主图1.webp': 'assets/images/products/TR408/lb/主图4.webp',
    'assets/images/products/TR348 with camera/xq/1.webp': 'assets/images/products/TR348 with camera/lb/2.webp',
    'assets/images/products/TL/lb/1.webp': 'assets/images/products/TL/lb/5.webp',
    'assets/images/products/TL/lb/3.webp': 'assets/images/products/TL/lb/5.webp',
    'assets/images/products/TR348/lb/1.webp': 'assets/images/products/TR348/lb/5.webp',
    'assets/images/products/TR248/lb/主图 (1).webp': 'assets/images/products/TR248/lb/主图(4).webp',
    'assets/images/products/TK348/lb/1.webp': 'assets/images/products/TK348/lb/3.webp',
    'assets/images/products/BY/lb/1.webp': 'assets/images/products/BY/lb/3.webp',
    'assets/images/products/BY/lb/5.webp': 'assets/images/products/BY/lb/3.webp',
    'assets/images/products/DB-820/lb/主图1.webp': 'assets/images/products/DB-820/lb/主图4.webp',
    'assets/images/all-products/20221208152752221.webp': 'assets/images/all-products/20221208152751224.webp',
    'assets/images/all-products/20210903082828951.webp': 'assets/images/all-products/20210903082826109.webp',
    'assets/images/all-products/20220303192228798.webp': 'assets/images/all-products/20220303192225539.webp',
    'assets/images/all-products/20230911160728607.webp': 'assets/images/all-products/20230602094306338.webp',
    'assets/images/all-products/20230911161336860.webp': 'assets/images/all-products/20230911161347728.webp',
    'assets/images/products/CH-1/9175e762-a354-43c8-8022-de288f680461.webp': 'assets/images/products/CH-1/H01406afc172f4d15baf2372c9b64b018D.webp',
    'assets/images/products/Tower/lb/1.webp': 'assets/images/products/Tower/lb/5.webp',
    'assets/images/led-street/20210601162822827.webp': 'assets/images/led-street/20210601162820694.webp',
    'assets/images/led-high-bay/20210607112805901.webp': 'assets/images/led-high-bay/20210607112803667.webp',
    'assets/images/products/LY30/lb/主图1.webp': 'assets/images/products/LY30/lb/主图5.webp',
}

def variant_pairs(p):
    return [(p, p),
            (urllib.parse.quote(p, safe='/()'), urllib.parse.quote(p, safe='/()')),
            (urllib.parse.quote(p, safe='/'), urllib.parse.quote(p, safe='/'))]

PAIRS = []
for old, new in MAPPING.items():
    if not os.path.isfile(new):
        raise RuntimeError('clean target missing: ' + new)
    for a, b in variant_pairs(old):
        _, c = variant_pairs(new)[0 if a == old else (1 if a == urllib.parse.quote(old, safe='/()') else 2)]
        for pre in ('', '../', 'https://minglulighting.com/'):
            PAIRS.append((pre + a, pre + c))
PAIRS.sort(key=lambda x: len(x[0]), reverse=True)


def main():
    files = ['index.html', 'products.html', 'assets/js/products-data.js', 'sitemap.xml']
    files += sorted(glob.glob('product/*.html'))
    changed_files = 0
    total_hits = 0
    for path in files:
        if not os.path.isfile(path):
            continue
        orig = open(path, encoding='utf-8', newline='').read()
        s = orig
        for a, b in PAIRS:
            if a in s:
                total_hits += s.count(a)
                s = s.replace(a, b)
        if s != orig:
            open(path, 'w', encoding='utf-8', newline='').write(s)
            changed_files += 1
    print('changed files:', changed_files, 'replacements:', total_hits, 'rules:', len(MAPPING))


if __name__ == '__main__':
    main()
