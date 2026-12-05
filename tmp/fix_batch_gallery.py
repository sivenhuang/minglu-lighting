import re, shutil, os

TARGETS = {
    'p86': ['20210709192503365', '20210709192508993', '20210709192519219'],
    'p87': ['20210717092351329', '20210717092357861', '20210717092358396'],
    'p88': ['20210709194214763', '20210709194638232', '20210709194220606'],
    'p90': ['20210717092351329'],
    'p91': ['20210709192503365'],
    'p93': ['20230911164012345', '20230911163924639', '20230911164001418',
            '20230911163955138', '20230911163949265', '20230911163934662'],
}

os.makedirs('tmp/backup_batch_gallery', exist_ok=True)
shutil.copy('assets/js/products-data.js', 'tmp/backup_batch_gallery/products-data.js')
js = open('assets/js/products-data.js', encoding='utf-8').read()

for pid, dels in TARGETS.items():
    p = 'product/%s.html' % pid
    shutil.copy(p, 'tmp/backup_batch_gallery/%s.html' % pid)
    s = open(p, encoding='utf-8').read()

    a = s.index('<div class="gallery-thumbs" id="galleryThumbs">')
    b = s.index('<button class="thumbs-arrow thumbs-arrow-right"', a)
    block = s[a:b]

    thumbs = re.findall(r'<img src="[^"]*all-products/([^"]+\.webp)" alt="([^"]*?) thumbnail \d+"', block)
    names = [n for n, _ in thumbs]
    alt_base = thumbs[0][1] if thumbs else 'Product'
    keep = [n for n in names if n[:-5] not in dels]

    # 主图
    main = re.search(r'id="productMainImg" src="([^"]+)"', s).group(1)
    main_name = main.split('/')[-1]
    new_main = main_name if main_name[:-5] not in dels else keep[0]

    lines = ['                    <div class="gallery-thumbs" id="galleryThumbs">']
    for idx, name in enumerate(keep):
        active = ' active' if idx == 0 else ''
        lines.append('                <div class="gallery-thumb%s" onclick="switchGalleryImage(%d, this)">' % (active, idx))
        lines.append('                    <img src="../assets/images/all-products/%s" alt="%s thumbnail %d" loading="lazy" onerror="this.parentElement.style.display=\'none\'">' % (name, alt_base, idx + 1))
        lines.append('                </div>')
    new_block = '\n'.join(lines)
    s = s[:a] + new_block + '\n                    </div>\n                    ' + s[b:]

    # 主图 src 同步
    if new_main != main_name:
        s = s.replace(main, main + '', 1)  # no-op placeholder
        s = re.sub(r'(id="productMainImg" src=")[^"]*(")',
                   lambda m: m.group(1) + '../assets/images/all-products/' + new_main + m.group(2), s, count=1)

    # JSON-LD image 数组
    arr = '  "image": [\n' + ',\n'.join(
        ['    "https://minglulighting.com/assets/images/all-products/%s"' % n for n in keep]) + '\n  ],'
    s, k = re.subn(r'  "image": \[.*?\n  \],', arr, s, count=1, flags=re.S)

    # og / twitter
    for prop in ('og:image', 'twitter:image'):
        m = re.search(r'%s" content="([^"]*)"' % prop, s)
        if m and m.group(1).split('/')[-1][:-5] in dels:
            s = s[:m.start(1)] + 'https://minglulighting.com/assets/images/all-products/' + new_main + s[m.end(1):]

    open(p, 'w', encoding='utf-8', newline='').write(s)

    # JS
    i = js.find('{id:"%s"' % pid)
    nxt = js.find('{id:"', i + 5)
    seg = js[i:nxt]
    jimg = seg.split('image:"')[1].split('"')[0].split('/')[-1]
    if jimg[:-5] in dels:
        seg = re.sub(r'image:"[^"]*"', 'image:"assets/images/all-products/%s"' % new_main, seg, count=1)
    gallery = 'galleryImages:[' + ','.join(['"assets/images/all-products/%s"' % n for n in keep]) + ']'
    seg = re.sub(r'galleryImages:\[[^\]]*\]', gallery, seg, count=1)
    js = js[:i] + seg + js[nxt:]

    print('%-5s %2d -> %2d 张 | 主图 %s%s | JSON %d 条 | og %s' % (
        pid, len(names), len(keep), new_main,
        ' (改)' if new_main != main_name else '', k, '已同步' if main_name != new_main else '未动'))

open('assets/js/products-data.js', 'w', encoding='utf-8', newline='').write(js)
print('products-data.js 已更新')
