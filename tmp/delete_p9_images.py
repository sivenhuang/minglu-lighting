import re
import os

DEL = [
    '20240426163304761.webp',
    '20240426163256133.webp',
    '20240426163301574.webp',
    '20240426163302111.webp',
    '20240426163306548.webp',
    '20240426163259539.webp',
]

p9 = 'product/p9.html'
s = open(p9, encoding='utf-8').read()
orig = s

# 1) JSON-LD image array
jm = re.search(r'(  "image": \[\n)(.*?)(\n  \],)', s, re.S)
assert jm, 'JSON-LD image block not found'
urls = re.findall(r'"https://minglulighting\.com/assets/images/([^"]+\.webp)"', jm.group(2))
kept = [u for u in urls if os.path.basename(u) not in DEL]
assert len(urls) - len(kept) == 6, 'JSON-LD delete count mismatch: %d' % (len(urls) - len(kept))
newarr = ',\n'.join('    "https://minglulighting.com/assets/images/%s"' % u for u in kept)
s = s[:jm.start(2)] + newarr + s[jm.end(2):]
print('JSON-LD:', len(urls), '->', len(kept))

# 2) gallery thumbs: keep active class on first, renumber indices and alt
gm = re.search(r'(<div class="gallery-thumbs" id="galleryThumbs">\n)(.*?)(\n\s*</div>\s*<button class="thumbs-arrow thumbs-arrow-right")', s, re.S)
assert gm, 'gallery thumbs block not found'
blocks = re.findall(r'<div class="gallery-thumb[^"]*" onclick="switchGalleryImage\(\d+, this\)">.*?</div>', gm.group(2), re.S)
assert len(blocks) == 11, 'thumb block count %d' % len(blocks)
kept_blocks = []
for b in blocks:
    fn = re.search(r'all-products/([^"/]+\.webp)', b)
    if fn and fn.group(1) in DEL:
        continue
    b = re.sub(r'switchGalleryImage\(\d+, this\)', 'switchGalleryImage(%d, this)' % len(kept_blocks), b)
    b = re.sub(r'thumbnail \d+', 'thumbnail %d' % (len(kept_blocks) + 1), b)
    if kept_blocks:
        b = b.replace('<div class="gallery-thumb active"', '<div class="gallery-thumb"')
    kept_blocks.append(b)
assert len(kept_blocks) == 5, 'kept thumbs %d' % len(kept_blocks)
# keep first active
kept_blocks[0] = kept_blocks[0].replace('<div class="gallery-thumb"', '<div class="gallery-thumb active"', 1)
newthumbs = '\n'.join('                ' + b for b in kept_blocks)
s = s[:gm.start(2)] + newthumbs + s[gm.end(2):]
print('thumbs:', len(blocks), '->', len(kept_blocks))

# 3) detail images: drop lines referencing deleted files
detail_m = re.search(r'(<div class="detail-images-grid" id="detailImagesGrid">\n)(.*?)(\n\s*</div>)', s, re.S)
assert detail_m, 'detail grid not found'
dlines = [ln for ln in detail_m.group(2).split('\n') if ln.strip()]
dkept = [ln for ln in dlines if not any(f in ln for f in DEL)]
assert len(dlines) - len(dkept) == 5, 'detail delete count %d' % (len(dlines) - len(dkept))
s = s[:detail_m.start(2)] + '\n'.join(dkept) + s[detail_m.end(2):]
print('detail images:', len(dlines), '->', len(dkept))

# 4) main image src (if any deleted - none expected, but guard)
for f in DEL:
    assert f not in re.findall(r'id="productMainImg"[^>]*src="[^"]*/([^"/]+\.webp)', s), 'main img uses deleted %s' % f

assert s != orig
open(p9, 'w', encoding='utf-8', newline='\n').write(s)

# 5) products-data.js
data = open('assets/js/products-data.js', encoding='utf-8').read()
dm = re.search(r'(\{id:"p9".{0,2500}?galleryImages:\[)([^\]]*)(\])', data, re.S)
assert dm, 'data p9 gallery not found'
gurls = re.findall(r'"assets/images/([^"]+\.webp)"', dm.group(2))
gkept = [u for u in gurls if os.path.basename(u) not in DEL]
assert len(gurls) - len(gkept) == 6, 'data delete count %d' % (len(gurls) - len(gkept))
newg = ','.join('"assets/images/%s"' % u for u in gkept)
data = data[:dm.start(2)] + newg + data[dm.end(2):]
open('assets/js/products-data.js', 'w', encoding='utf-8', newline='\n').write(data)
print('data gallery:', len(gurls), '->', len(gkept))

# 6) delete physical files
n = 0
for f in DEL:
    p = 'assets/images/all-products/' + f
    if os.path.exists(p):
        os.remove(p)
        n += 1
print('physical files removed:', n)
