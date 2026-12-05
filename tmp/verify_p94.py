import re, json

DEL = ['20230911163924639', '20230911163949265', '20230911163940334',
       '20230911164001418', '20230911163955138', '20240426172004474']
KEEP = ['20240426171939516', '20230911163930996', '20230911163920193',
        '20230911164015976', '20230911164012345', '20230911163934662']

s = open('product/p94.html', encoding='utf-8').read()

# 轮播区（主图 + 缩略图）
a = s.index('class="product-gallery"')
b = s.index('product-detail-info', a) if 'product-detail-info' in s[a:] else len(s)
gallery = s[a:b]

print('主图:', re.search(r'id="productMainImg" src="([^"]+)"', s).group(1).split('/')[-1])
thumbs = re.findall(r'gallery-thumb(?: active)?" onclick="switchGalleryImage\((\d+), this\)">\s*<img src="[^"]*all-products/([^"]+\.webp)"', gallery)
print('缩略图数:', len(thumbs))
for idx, name in thumbs:
    print('  ', idx, name, 'OK' if name[:-5] in KEEP else '!! 非保留')
print('序号连续:', [int(i) for i, _ in thumbs] == list(range(len(thumbs))))

print('轮播区残留待删:', [d for d in DEL if d in gallery] or '无')

m = re.search(r'  "image": \[(.*?)\n  \],', s, re.S)
imgs = re.findall(r'all-products/([^"]+)\.webp', m.group(1))
print('JSON-LD 图片数:', len(imgs), '| 残留:', [d for d in DEL if d in m.group(1)] or '无')
print('og:', re.search(r'og:image" content="([^"]*)"', s).group(1).split('/')[-1])
print('twitter:', re.search(r'twitter:image" content="([^"]*)"', s).group(1).split('/')[-1])

for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
    json.loads(blk)
print('JSON-LD 解析: OK')
print('div:', len(re.findall(r'<div\b', s)), '/', s.count('</div>'))

js = open('assets/js/products-data.js', encoding='utf-8').read()
i = js.find('{id:"p94"')
nxt = js.find('{id:"', i + 5)
seg = js[i:nxt]
print('JS image:', seg.split('image:"')[1].split('"')[0].split('/')[-1])
a2 = seg.find('galleryImages:[') + len('galleryImages:[')
b2 = seg.find(']', a2)
g = [x.strip().strip('"').split('/')[-1] for x in seg[a2:b2].split(',') if x.strip()]
print('JS gallery:', len(g), g)
print('JS gallery 残留:', [d for d in DEL if any(d in x for x in g)] or '无')

# 详情区仍包含哪些待删图
d = re.search(r'<div class="detail-images-grid" id="detailImagesGrid">(.*?)</div>', s, re.S)
det = re.findall(r'all-products/([^"]+)\.webp', d.group(1)) if d else []
print('详情区图片:', len(det), '| 其中待删:', [x[:-5] for x in det if x[:-5] in DEL])
