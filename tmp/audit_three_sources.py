"""Audit all product pages: HTML thumbs vs data.js galleryImages vs JSON-LD image.
Also check og:image and main image against disk. Reports inconsistencies."""
import glob, os, re, json, collections
from urllib.parse import unquote

D = open('assets/js/products-data.js', encoding='utf-8').read()
products = {}
for m in re.finditer(r'\{id:"(p[^"]+|DB-820)"', D):
    pid = m.group(1)
    seg = D[m.start():m.start()+2000]
    im = re.search(r'image:"assets/images/([^"]+)"', seg)
    gm = re.search(r'galleryImages:\[([^\]]*)\]', seg)
    products[pid] = {
        'image': unquote(im.group(1)) if im else None,
        'gallery': [unquote(x) for x in re.findall(r'"assets/images/([^"]+)"', gm.group(1))] if gm else [],
    }

def norm(path):
    return unquote(path.split('/assets/images/')[-1])

issues = []
for f in sorted(glob.glob('product/*.html')):
    f = f.replace('\\', '/')
    pid = os.path.basename(f)[:-5]
    s = open(f, encoding='utf-8').read()
    # HTML thumbs
    m = re.search(r'<div class="gallery-thumbs" id="galleryThumbs">(.*?)</div>\s*<button class="thumbs-arrow thumbs-arrow-right"', s, re.S)
    html = [unquote(x) for x in re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', m.group(1))] if m else []
    # data
    d = products.get(pid, {'image': None, 'gallery': []})
    dgallery = d['gallery']
    # JSON-LD image
    jm = re.search(r'"image"\s*:\s*\[(.*?)\]', s, re.S)
    jsonimg = [norm(x) for x in re.findall(r'"(https://minglulighting.com/assets/images/[^"]+)"', jm.group(1))] if jm else []
    # og image
    ogm = re.search(r'og:image" content="([^"]+)"', s)
    og = norm(ogm.group(1)) if ogm else None
    # main image
    mm = re.search(r'productMainImg" src="\.\./assets/images/([^"]+)"', s)
    main = unquote(mm.group(1)) if mm else None

    probs = []
    if html != dgallery:
        probs.append('HTML!=DATA html=%d data=%d' % (len(html), len(dgallery)))
    if jsonimg != dgallery:
        probs.append('JSON!=DATA json=%d data=%d' % (len(jsonimg), len(dgallery)))
    if og and dgallery and og != dgallery[0]:
        probs.append('OG!=DATAFIRST og=%s first=%s' % (og, dgallery[0] if dgallery else '-'))
    if main and dgallery and main != dgallery[0]:
        probs.append('MAIN!=DATAFIRST main=%s first=%s' % (main, dgallery[0] if dgallery else '-'))
    # disk existence for gallery
    miss = [x for x in dgallery if not os.path.exists('assets/images/' + x)]
    if miss:
        probs.append('DISK_MISSING=%d' % len(miss))
    if probs:
        issues.append((f, '; '.join(probs), html[:3], dgallery[:3], jsonimg[:3]))

print('products in data:', len(products))
print('pages audited:', len(glob.glob('product/*.html')))
print('issues:', len(issues))
for f, prob, h, d, j in issues:
    print(f, '|', prob)
