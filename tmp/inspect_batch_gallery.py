import re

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
    print('=' * 70)
    print(pid, '删除', len(dels), '个:', ', '.join(dels))
    main = re.search(r'id="productMainImg" src="([^"]+)"', s)
    main = main.group(1).split('/')[-1] if main else '?'
    print('  主图:', main, '<<< 在删除清单' if main[:-5] in dels else '')
    a = s.index('id="galleryThumbs"')
    b = s.index('thumbs-arrow-right', a)
    thumbs = re.findall(r'gallery-thumb(?: active)?" onclick="switchGalleryImage\((\d+), this\)">\s*<img src="[^"]*all-products/([^"]+\.webp)"',
                        s[a:b])
    print('  缩略图 %d 张:' % len(thumbs))
    for idx, name in thumbs:
        mark = '  <<删' if name[:-5] in dels else ''
        print('     ', idx, name, mark)
    m = re.search(r'  "image": \[(.*?)\n  \],', s, re.S)
    print('  JSON-LD 图数:', len(re.findall(r'all-products/', m.group(1))) if m else 0)
    og = re.search(r'og:image" content="([^"]*)"', s)
    print('  og:', og.group(1).split('/')[-1] if og else '?')

    # 详情区
    d = re.search(r'detail-images-grid[^>]*>(.*?)</div>', s, re.S)
    det = re.findall(r'all-products/([^"]+\.webp)', d.group(1)) if d else []
    hit = [x[:-5] for x in det if x[:-5] in dels]
    print('  详情区 %d 张，其中在删除清单:' % len(det), hit or '无')

    # JS
    i = js.find('{id:"%s"' % pid)
    nxt = js.find('{id:"', i + 5)
    seg = js[i:nxt]
    jimg = seg.split('image:"')[1].split('"')[0].split('/')[-1]
    print('  JS image:', jimg, '<<< 在删除清单' if jimg[:-5] in dels else '')
    a2 = seg.find('galleryImages:[') + len('galleryImages:[')
    b2 = seg.find(']', a2)
    g = [x.strip().strip('"').split('/')[-1] for x in seg[a2:b2].split(',') if x.strip()]
    gh = [x for x in g if x[:-5] in dels]
    print('  JS gallery %d 张，含删除:' % len(g), gh or '无')
