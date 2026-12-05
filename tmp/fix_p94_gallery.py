import re

DEL = ['20230911163924639', '20230911163949265', '20230911163940334',
       '20230911164001418', '20230911163955138', '20240426172004474']

KEEP = ['20240426171939516', '20230911163930996', '20230911163920193',
        '20230911164015976', '20230911164012345', '20230911163934662']

# ---------- p94.html ----------
p = 'product/p94.html'
s = open(p, encoding='utf-8').read()

thumbs = ['                    <div class="gallery-thumbs" id="galleryThumbs">']
for idx, name in enumerate(KEEP):
    active = ' active' if idx == 0 else ''
    thumbs.append('                <div class="gallery-thumb%s" onclick="switchGalleryImage(%d, this)">' % (active, idx))
    thumbs.append('                    <img src="../assets/images/all-products/%s.webp" alt="Solar Pillar Light thumbnail %d" loading="lazy" onerror="this.parentElement.style.display=\'none\'">' % (name, idx + 1))
    thumbs.append('                </div>')
new_block = '\n'.join(thumbs)

a = s.index('<div class="gallery-thumbs" id="galleryThumbs">')
b = s.index('<button class="thumbs-arrow thumbs-arrow-right"', a)
# 保留原缩进到 right arrow 之前
s = s[:a] + new_block + '\n                    </div>\n                    ' + s[b:]

# JSON-LD image 数组
arr = '  "image": [\n' + ',\n'.join(
    ['    "https://minglulighting.com/assets/images/all-products/%s.webp"' % n for n in KEEP]) + '\n  ],'
s, k = re.subn(r'  "image": \[.*?\n  \],', arr, s, count=1, flags=re.S)
print('JSON-LD 数组替换:', k)

# og / twitter
for prop in ('og:image', 'twitter:image'):
    s = re.sub(r'(%s" content=")[^"]*(")' % prop,
               lambda m: m.group(1) + 'https://minglulighting.com/assets/images/all-products/%s.webp' % KEEP[0] + m.group(2),
               s, count=1)

open(p, 'w', encoding='utf-8', newline='').write(s)
print('p94 剩余缩略图:', s.count('class="gallery-thumb'))

# ---------- products-data.js ----------
j = 'assets/js/products-data.js'
js = open(j, encoding='utf-8').read()
i = js.find('{id:"p94"')
nxt = js.find('{id:"', i + 5)
seg = js[i:nxt]

# image 字段
seg = re.sub(r'image:"[^"]*"', 'image:"assets/images/all-products/%s.webp"' % KEEP[0], seg, count=1)
# galleryImages
gallery = 'galleryImages:[' + ','.join(['"assets/images/all-products/%s.webp"' % n for n in KEEP]) + ']'
seg = re.sub(r'galleryImages:\[[^\]]*\]', gallery, seg, count=1)

js = js[:i] + seg + js[nxt:]
open(j, 'w', encoding='utf-8', newline='').write(js)
print('JS 已更新')
