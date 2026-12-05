import re, json

TARGETS = {
    'p86': ['20210709192503365', '20210709192508993', '20210709192519219'],
    'p87': ['20210717092351329', '20210717092357861', '20210717092358396'],
    'p88': ['20210709194214763', '20210709194638232', '20210709194220606'],
    'p90': ['20210717092351329'],
    'p91': ['20210709192503365'],
    'p93': ['20230911164012345', '20230911163924639', '20230911164001418',
            '20230911163955138', '20230911163949265', '20230911163934662'],
}
js = open('assets/js/products-data.js', encoding='utf-8').read()

for pid, dels in TARGETS.items():
    s = open('product/%s.html' % pid, encoding='utf-8').read()
    a = s.index('id="galleryThumbs"')
    b = s.index('thumbs-arrow-right', a)
    thumbs = re.findall(r'gallery-thumb(?: active)?" onclick="switchGalleryImage\((\d+), this\)">\s*<img src="[^"]*all-products/([^"]+\.webp)"', s[a:b])
    idxs = [int(i) for i, _ in thumbs]
    names = [n for _, n in thumbs]
    left = [d for d in dels if any(d in n for n in names)]
    m = re.search(r'  "image": \[(.*?)\n  \],', s, re.S)
    jl = re.findall(r'all-products/([^"]+\.webp)', m.group(1))
    og = re.search(r'og:image" content="([^"]*)"', s).group(1).split('/')[-1]
    tw = re.search(r'twitter:image" content="([^"]*)"', s).group(1).split('/')[-1]
    jsonok = True
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            json.loads(blk)
        except Exception:
            jsonok = False
    dv = len(re.findall(r'<div\b', s)) - s.count('</div>')

    i = js.find('{id:"%s"' % pid)
    nxt = js.find('{id:"', i + 5)
    seg = js[i:nxt]
    a2 = seg.find('galleryImages:[') + len('galleryImages:[')
    b2 = seg.find(']', a2)
    g = [x.strip().strip('"').split('/')[-1] for x in seg[a2:b2].split(',') if x.strip()]
    gl = [x for x in g if any(d in x for d in dels)]

    print('%s  %2d张 序号连续=%s 轮播残留=%s JSON=%d条(与缩略图一致=%s) og=%s%s twitter=%s 详情残留=%s div=%d JSgallery=%d(残留%s) JSON解析=%s' % (
        pid, len(names), idxs == list(range(len(names))), left or '无',
        len(jl), jl == names, og,
        '<<<删' if og[:-5] in dels else '', tw,
        '有' if any(d in s[s.index('detail-images-grid') if 'detail-images-grid' in s else 0:] for d in dels) else '无',
        dv, len(g), gl or '无', jsonok))
