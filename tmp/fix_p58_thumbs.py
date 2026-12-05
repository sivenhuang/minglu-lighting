import re, json

s = open('product/p58.html', encoding='utf-8').read()

a = s.index('<div class="gallery-thumbs" id="galleryThumbs">')
b = s.index('<button class="thumbs-arrow thumbs-arrow-right"', a)
block = s[a:b]
thumbs = re.findall(r'<div class="gallery-thumb[^"]*" onclick="switchGalleryImage\((\d+), this\)">\s*<img src="([^"]+)" alt="([^"]*?) thumbnail \d+"', block)
seen = []
keep = []
for _, src, alt in thumbs:
    if src not in seen:
        seen.append(src)
        keep.append((src, alt))
print('原缩略图', len(thumbs), '-> 去重后', len(keep))
for src, _ in keep:
    print('   ', src)

lines = ['                    <div class="gallery-thumbs" id="galleryThumbs">']
for idx, (src, alt) in enumerate(keep):
    active = ' active' if idx == 0 else ''
    lines.append('                <div class="gallery-thumb%s" onclick="switchGalleryImage(%d, this)">' % (active, idx))
    lines.append('                    <img src="%s" alt="%s thumbnail %d" loading="lazy" onerror="this.parentElement.style.display=\'none\'">' % (src, alt, idx + 1))
    lines.append('                </div>')
s = s[:a] + '\n'.join(lines) + '\n                    </div>\n                    ' + s[b:]

urls = ['https://minglulighting.com/' + src[3:] for src, _ in keep]
arr = '  "image": [\n' + ',\n'.join('    "%s"' % u for u in urls) + '\n  ],'
s, k = re.subn(r'  "image": \[.*?\n  \],', arr, s, count=1, flags=re.S)
print('JSON-LD 替换:', k, '| 条数:', len(urls))

open('product/p58.html', 'w', encoding='utf-8', newline='').write(s)

for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
    json.loads(blk)
print('JSON 解析 OK | div', len(re.findall(r'<div\b', s)), '/', s.count('</div>'))

# JS
js = open('assets/js/products-data.js', encoding='utf-8').read()
i = js.find('{id:"p58"')
nxt = js.find('{id:"', i + 5)
seg = js[i:nxt]
print('JS image:', seg.split('image:"')[1].split('"')[0])
a2 = seg.find('galleryImages:[') + len('galleryImages:[')
b2 = seg.find(']', a2)
g = [x.strip().strip('"') for x in seg[a2:b2].split(',') if x.strip()]
print('JS gallery', len(g), '唯一', len(set(g)))
for x in g:
    print('   ', x)
