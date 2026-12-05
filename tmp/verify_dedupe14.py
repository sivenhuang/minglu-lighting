import re, json

PAGES = ['p1', 'p5', 'p20', 'p22', 'p45', 'p68', 'p76', 'p105',
         'p109', 'p110', 'p112', 'p136', 'p139', 'p148']
js = open('assets/js/products-data.js', encoding='utf-8').read()
bad = []
for pid in PAGES:
    s = open('product/%s.html' % pid, encoding='utf-8').read()
    a = s.index('id="galleryThumbs"')
    b = s.index('thumbs-arrow-right', a)
    thumbs = re.findall(r'<div class="gallery-thumb[^"]*" onclick="switchGalleryImage\((\d+), this\)">\s*<img src="([^"]+)"', s[a:b])
    idxs = [int(i) for i, _ in thumbs]
    srcs = [x for _, x in thumbs]
    m = re.search(r'  "image": \[(.*?)\n  \],', s, re.S)
    jl = re.findall(r'https://minglulighting\.com/([^"]+)"', m.group(1))
    ok_json = [x.replace('../', '') for x in srcs] == jl
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            json.loads(blk)
        except Exception:
            bad.append((pid, 'JSON 解析失败'))
    dv = len(re.findall(r'<div\b', s)) - s.count('</div>')

    i = js.find('{id:"%s"' % pid)
    nxt = js.find('{id:"', i + 5)
    seg = js[i:nxt]
    gs = seg.find('galleryImages:[') + len('galleryImages:[')
    ge = seg.find(']', gs)
    g = [x.strip().strip('"') for x in seg[gs:ge].split(',') if x.strip()]
    ok_js = g == [x.replace('../', '') for x in srcs]

    uniq = len(set(srcs)) == len(srcs)
    if not (uniq and ok_json and ok_js and dv == 0 and idxs == list(range(len(srcs)))):
        bad.append((pid, uniq, ok_json, ok_js, dv))
    print('%s %2d张 唯一=%s 序号连续=%s JSON一致=%s JS一致=%s div=%d' % (pid, len(srcs), uniq, idxs == list(range(len(srcs))), ok_json, ok_js, dv))
print('异常:', bad or '无')
