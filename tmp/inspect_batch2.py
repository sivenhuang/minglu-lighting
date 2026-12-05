import re

TARGETS = {
    'p78': ['20210601141418431', '20210601141417419'],
    'p79': ['20210601141418431', '20210601141417419'],
    'p80': ['20210601141418431', '20210601141417419'],
    'p82': ['20210717091714392'],
    'p153': ['4'],
}

js = open('assets/js/products-data.js', encoding='utf-8').read()

for pid, dels in TARGETS.items():
    s = open('product/%s.html' % pid, encoding='utf-8').read()
    print('=' * 72)
    print(pid, '删除:', dels)
    main = re.search(r'id="productMainImg" src="([^"]+)"', s)
    print('  主图:', main.group(1) if main else '?')

    a = s.index('id="galleryThumbs"')
    b = s.index('thumbs-arrow-right', a)
    block = s[a:b]
    thumbs = re.findall(r'<div class="gallery-thumb[^"]*" onclick="switchGalleryImage\((\d+), this\)">\s*<img src="([^"]+)"', block)
    print('  缩略图 %d 张:' % len(thumbs))
    for idx, src in thumbs:
        fn = src.split('/')[-1]
        mark = ''
        for d in dels:
            if fn == d + '.webp' or fn == d + '.jpg' or fn == d + '.png':
                mark = '  <<删'
        print('     ', idx, src, mark)

    m = re.search(r'  "image": \[(.*?)\n  \],', s, re.S)
    print('  JSON-LD 图数:', len(re.findall(r'https://[^"]+', m.group(1))) if m else 0)
    og = re.search(r'og:image" content="([^"]*)"', s)
    print('  og:', og.group(1) if og else '?')

    d = re.search(r'detail-images-grid[^>]*>(.*?)</div>', s, re.S)
    det = re.findall(r'<img src="([^"]+)"', d.group(1)) if d else []
    hits = [x for x in det if any(x.split('/')[-1].split('.')[0] == k for k in dels)]
    print('  详情区 %d 张，含删除:' % len(det), hits or '无')

    i = js.find('{id:"%s"' % pid)
    nxt = js.find('{id:"', i + 5)
    seg = js[i:nxt]
    print('  JS image:', seg.split('image:"')[1].split('"')[0])
    a2 = seg.find('galleryImages:[') + len('galleryImages:[')
    b2 = seg.find(']', a2)
    g = [x.strip().strip('"') for x in seg[a2:b2].split(',') if x.strip()]
    print('  JS gallery %d 张:' % len(g))
    for x in g:
        fn = x.split('/')[-1]
        if any(fn.split('.')[0] == k for k in dels):
            print('     删?', x)
