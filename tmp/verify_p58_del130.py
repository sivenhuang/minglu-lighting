import re, json, os, glob

ROOT = '.'
ok = True


def fail(msg):
    global ok
    ok = False
    print('  [FAIL]', msg)


print('== 1. p58 carousel ==')
s = open('product/p58.html', encoding='utf-8').read()
a = s.index('id="galleryThumbs"')
b = s.index('thumbs-arrow-right', a)
seg = s[a:b]
thumbs = re.findall(r'<div class="gallery-thumb([^"]*)" onclick="switchGalleryImage\((\d+), this\)">\s*<img src="([^"]+)"', seg)
seq = [n.split('/')[-1] for _, _, n in thumbs]
print('  thumbs:', seq)
print('  indexes:', [i for _, i, _ in thumbs])
print('  active:', [i for _, i, _ in thumbs if i == ' active'])
if '20230911160422977.webp' in seq or '20230911160420807.webp' in seq:
    fail('deleted image still in carousel')
if seq[0] != '20230911160421566.webp':
    fail('first thumb is not 21566')
if [i for _, i, _ in thumbs if i == ' active'] != []:
    fail('active class not on first thumb')
if [i for _, i, _ in thumbs] != [str(x) for x in range(len(thumbs))]:
    fail('switchGalleryImage index not sequential')
main = re.search(r'id="productMainImg" src="([^"]+)"', s).group(1)
print('  main img:', main.split('/')[-1])
if main.split('/')[-1] != '20230911160421566.webp':
    fail('main image mismatch')
m = re.search(r'  "image": \[(.*?)\n  \],', s, re.S)
jl = [u.split('/')[-1] for u in re.findall(r'https://minglulighting\.com/([^"]+)"', m.group(1))]
print('  json-ld image:', jl)
if jl != seq:
    fail('json-ld image list != carousel')
og = re.search(r'og:image" content="([^"]*)"', s).group(1).split('/')[-1]
tw = re.search(r'twitter:image" content="([^"]*)"', s).group(1).split('/')[-1]
print('  og/twitter:', og, tw)
if og != '20230911160421566.webp' or tw != '20230911160421566.webp':
    fail('og/twitter image mismatch')
alts = re.findall(r'alt="Solar flood light thumbnail (\d+)"', seg)
if [int(x) for x in alts] != list(range(1, len(thumbs) + 1)):
    fail('thumbnail alt numbering: %s' % alts)
# duplicate thumbs
if len(seq) != len(set(seq)):
    fail('duplicate thumbnails')

js = open('assets/js/products-data.js', encoding='utf-8').read()
i = js.find('{id:"p58"')
o = js[i:i + 1600]
g = re.search(r'galleryImages:\[(.*?)\]', o).group(1)
d = re.findall(r'"([^"]+)"', g)
print('  data galleryImages:', [x.split('/')[-1] for x in d])
if [x.split('/')[-1] for x in d] != seq:
    fail('products-data galleryImages != carousel')
im = re.search(r'image:"([^"]+)"', o).group(1)
if im.split('/')[-1] != '20230911160421566.webp':
    fail('products-data image mismatch: %s' % im)

print('== 2. p130/p131 removal ==')
for pid in ['p130', 'p131']:
    if os.path.exists('product/%s.html' % pid):
        fail('%s.html still exists' % pid)
    if '{id:"%s"' % pid in js:
        fail('%s still in products-data.js' % pid)
    hits = []
    for f in glob.glob('**/*.html', recursive=True) + glob.glob('**/*.js', recursive=True) + ['sitemap.xml']:
        if f.startswith(('tmp/', 'output/')):
            continue
        try:
            t = open(f, encoding='utf-8', errors='ignore').read()
        except Exception:
            continue
        if 'product/%s.html' % pid in t or 'href="%s.html"' % pid in t:
            hits.append(f)
    print('  refs to %s: %s' % (pid, hits if hits else 'none'))
    if hits:
        fail('%s still referenced' % pid)

sm = open('sitemap.xml', encoding='utf-8').read()
print('  sitemap loc count:', sm.count('<loc>'))
if 'p130.html' in sm or 'p131.html' in sm:
    fail('sitemap still lists p130/p131')

print('== 3. changed pages integrity ==')
for f in ['product/p58.html', 'product/p132.html', 'product/p133.html', 'product/p145.html',
          'product/p146.html', 'category/led-high-bay-light.html']:
    t = open(f, encoding='utf-8').read()
    dv = len(re.findall(r'<div\b', t)) - t.count('</div>')
    jok = True
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try:
            json.loads(blk)
        except Exception as e:
            jok = False
            print('   json err', f, e)
    # local asset existence
    missing = []
    for u in re.findall(r'(?:src|href)="((?:\.\./|assets/)[^"]+?)"', t):
        p = os.path.normpath(os.path.join(os.path.dirname(f), u.split('?')[0]))
        if not os.path.exists(p):
            missing.append(u)
    print('  %-38s div=%+d json=%s missing=%d' % (f, dv, 'OK' if jok else 'FAIL', len(missing)))
    if dv != 0:
        fail('%s div imbalance %d' % (f, dv))
    if not jok:
        fail('%s json-ld invalid' % f)
    if missing:
        fail('%s missing assets: %s' % (f, missing[:5]))

print()
print('RESULT:', 'ALL PASS' if ok else 'HAS FAILURES')
