import re, json

TARGETS = {
    'p78': ['20210601141418431', '20210601141417419'],
    'p79': ['20210601141418431', '20210601141417419'],
    'p80': ['20210601141418431', '20210601141417419'],
    'p82': ['20210717091714392'],
    'p153': ['4'],
}
js = open('assets/js/products-data.js', encoding='utf-8').read()


def stem(u):
    return u.split('/')[-1].rsplit('.', 1)[0]


for pid, dels in TARGETS.items():
    s = open('product/%s.html' % pid, encoding='utf-8').read()
    a = s.index('id="galleryThumbs"')
    b = s.index('thumbs-arrow-right', a)
    thumbs = re.findall(r'<div class="gallery-thumb[^"]*" onclick="switchGalleryImage\((\d+), this\)">\s*<img src="([^"]+)"', s[a:b])
    idxs = [int(i) for i, _ in thumbs]
    names = [n for _, n in thumbs]
    resid = [n for n in names if stem(n) in dels]
    m = re.search(r'  "image": \[(.*?)\n  \],', s, re.S)
    jl = re.findall(r'https://minglulighting\.com/([^"]+)"', m.group(1))
    og = re.search(r'og:image" content="([^"]*)"', s).group(1)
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
    g = [x.strip().strip('"') for x in seg[a2:b2].split(',') if x.strip()]
    gj = [x for x in g if stem(x) in dels]
    jimg = seg.split('image:"')[1].split('"')[0]

    print('%s %2d张 连续=%s 轮播残留=%s JSON=%d条(一致=%s) og删除=%s 详情含删=%s div=%d JSgallery=%d 残留=%s JSimage删除=%s JSON解析=%s' % (
        pid, len(names), idxs == list(range(len(names))), resid or '无',
        len(jl), [stem(x) for x in jl] == [stem(x) for x in names],
        stem(og) in dels,
        any(stem(x) in dels for x in re.findall(r'<img src="([^"]+)"', (re.search(r'detail-images-grid[^>]*>(.*?)</div>', s, re.S) or [None, ''])[1])),
        dv, len(g), gj or '无', stem(jimg) in dels, jsonok))
