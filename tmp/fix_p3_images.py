import re
import urllib.parse

P = 'product/p3.html'
s = open(P, encoding='utf-8').read()

lb_files = ['主图%d.jpg' % i for i in range(1, 6)]
xq_files = ['详情页%d.jpg' % i for i in range(1, 6)] + ['详情页6.png']


def enc(f):
    return urllib.parse.quote(f, safe='')


lb = ['../assets/images/products/LY30/lb/' + enc(f) for f in lb_files]
xq = ['../assets/images/products/LY30/xq/' + enc(f) for f in xq_files]

NAME = 'LY30 All in one solar street light'

# 1. 缩略图
thumbs = ['                    <div class="gallery-thumbs" id="galleryThumbs">']
for i, u in enumerate(lb):
    act = ' active' if i == 0 else ''
    thumbs += ['                <div class="gallery-thumb%s" onclick="switchGalleryImage(%d, this)">' % (act, i),
               '                    <img src="%s" alt="%s thumbnail %d" loading="lazy" onerror="this.parentElement.style.display=\'none\'">' % (u, NAME, i + 1),
               '                </div>']
s = re.sub(r'<div class="gallery-thumbs" id="galleryThumbs">.*?(?=\n\s*</div>\n\s*<button class="thumbs-arrow thumbs-arrow-right")',
           '\n'.join(thumbs), s, count=1, flags=re.S)

# 2. 主图
s = re.sub(r'(id="productMainImg" src=")[^"]*(")', lambda m: m.group(1) + lb[0] + m.group(2), s, count=1)

# 3. 详情图
det = '\n'.join(['            <img src="%s" alt="%s detail" loading="lazy">' % (u, NAME) for u in xq])
s = re.sub(r'(<div class="detail-images-grid" id="detailImagesGrid">).*?(?=\n\s*</div>)',
           lambda m: m.group(1) + '\n' + det, s, count=1, flags=re.S)

# 4. JSON-LD image
arr = '  "image": [\n' + ',\n'.join(['    "https://minglulighting.com/assets/images/products/LY30/lb/' + enc(f) + '"' for f in lb_files]) + '\n  ],'
s = re.sub(r'  "image": \[.*?\n  \],', arr, s, count=1, flags=re.S)

# 5. OG / Twitter
og = 'https://minglulighting.com/assets/images/products/LY30/lb/' + enc(lb_files[0])
s = re.sub(r'(og:image" content=")[^"]*(")', lambda m: m.group(1) + og + m.group(2), s, count=1)
s = re.sub(r'(twitter:image" content=")[^"]*(")', lambda m: m.group(1) + og + m.group(2), s, count=1)

open(P, 'w', encoding='utf-8', newline='').write(s)
print('p3 写入完成')
print('thumb', len(re.findall(r'class="gallery-thumb[ "]', s)), 'detail', s.count('LY30/xq/'))
