import re, os, shutil

PAGES = ['p1', 'p5', 'p20', 'p22', 'p45', 'p68', 'p76', 'p105',
         'p109', 'p110', 'p112', 'p136', 'p139', 'p148']

os.makedirs('tmp/backup_dedupe', exist_ok=True)
shutil.copy('assets/js/products-data.js', 'tmp/backup_dedupe/products-data.js')
js = open('assets/js/products-data.js', encoding='utf-8').read()

for pid in PAGES:
    p = 'product/%s.html' % pid
    shutil.copy(p, 'tmp/backup_dedupe/%s.html' % pid)
    s = open(p, encoding='utf-8').read()

    a = s.index('<div class="gallery-thumbs" id="galleryThumbs">')
    b = s.index('<button class="thumbs-arrow thumbs-arrow-right"', a)
    block = s[a:b]
    thumbs = re.findall(r'<div class="gallery-thumb[^"]*" onclick="switchGalleryImage\(\d+, this\)">\s*<img src="([^"]+)" alt="([^"]*?) thumbnail \d+"', block)
    seen, keep = set(), []
    for src, alt in thumbs:
        if src in seen:
            continue
        seen.add(src)
        keep.append((src, alt))

    lines = ['                    <div class="gallery-thumbs" id="galleryThumbs">']
    for idx, (src, alt) in enumerate(keep):
        active = ' active' if idx == 0 else ''
        lines.append('                <div class="gallery-thumb%s" onclick="switchGalleryImage(%d, this)">' % (active, idx))
        lines.append('                    <img src="%s" alt="%s thumbnail %d" loading="lazy" onerror="this.parentElement.style.display=\'none\'">' % (src, alt, idx + 1))
        lines.append('                </div>')
    s = s[:a] + '\n'.join(lines) + '\n                    </div>\n                    ' + s[b:]

    urls = [('https://minglulighting.com/' + x[0][3:]) for x in keep]
    arr = '  "image": [\n' + ',\n'.join('    "%s"' % u for u in urls) + '\n  ],'
    s, k = re.subn(r'  "image": \[.*?\n  \],', arr, s, count=1, flags=re.S)

    open(p, 'w', encoding='utf-8', newline='').write(s)

    # JS
    i = js.find('{id:"%s"' % pid)
    nxt = js.find('{id:"', i + 5)
    seg = js[i:nxt]
    jimg = seg.split('image:"')[1].split('"')[0]
    if jimg not in [x[0][3:] for x in keep]:
        seg = re.sub(r'image:"[^"]*"', 'image:"%s"' % keep[0][0][3:], seg, count=1)
    gallery = 'galleryImages:[' + ','.join('"%s"' % x[0][3:] for x in keep) + ']'
    gs = seg.find('galleryImages:[')
    ge = seg.find(']', gs)
    seg = seg[:gs] + gallery + seg[ge + 1:]
    js = js[:i] + seg + js[nxt:]

    print('%-5s %2d -> %2d 张 | JSON %d' % (pid, len(thumbs), len(keep), k))

open('assets/js/products-data.js', 'w', encoding='utf-8', newline='').write(js)
print('products-data.js 已写入')
