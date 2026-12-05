import re

s = open('product/p9.html', encoding='utf-8').read()
refs = sorted(set(re.findall(r'all-products/2024042616\d+\.webp', s)))
print('p9 HTML all-products refs:', len(refs))
for x in refs:
    print(' ', x)
og = re.search(r'og:image" content="([^"]+)', s)
print('og:image:', og.group(1) if og else '-')

m = re.search(r'<div class="gallery-thumbs" id="galleryThumbs">(.*?)</div>\s*<button class="thumbs-arrow thumbs-arrow-right"', s, re.S)
thumbs = re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', m.group(1)) if m else []
print('HTML thumbs:', len(thumbs))
for x in thumbs:
    print('  T', x)

j = re.search(r'"image"\s*:\s*\[(.*?)\]', s, re.S)
jl = re.findall(r'assets/images/([^"]+\.webp)', j.group(1)) if j else []
print('JSON-LD images:', len(jl))
for x in jl:
    print('  J', x)

data = open('assets/js/products-data.js', encoding='utf-8').read()
d = re.search(r'\{id:"p9".{0,2500}', data)
seg = d.group(0)
im = re.search(r'image:"([^"]+)"', seg)
print('DATA image:', im.group(1) if im else '-')
gm = re.search(r'galleryImages:\[([^\]]*)\]', seg)
g = re.findall(r'"assets/images/([^"]+)"', gm.group(1)) if gm else []
print('DATA gallery:', len(g))
for x in g:
    print('  D', x)
