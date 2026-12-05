import re, shutil, os

TARGETS = {
    'p78': ['20210601141418431', '20210601141417419'],
    'p79': ['20210601141418431', '20210601141417419'],
    'p80': ['20210601141418431', '20210601141417419'],
    'p82': ['20210717091714392'],
    'p153': ['4'],
}

os.makedirs('tmp/backup_batch2', exist_ok=True)
shutil.copy('assets/js/products-data.js', 'tmp/backup_batch2/products-data.js')
js = open('assets/js/products-data.js', encoding='utf-8').read()


def is_del(src, dels):
    stem = src.split('/')[-1].rsplit('.', 1)[0]
    return stem in dels


for pid, dels in TARGETS.items():
    p = 'product/%s.html' % pid
    shutil.copy(p, 'tmp/backup_batch2/%s.html' % pid)
    s = open(p, encoding='utf-8').read()

    a = s.index('<div class="gallery-thumbs" id="galleryThumbs">')
    b = s.index('<button class="thumbs-arrow thumbs-arrow-right"', a)
    block = s[a:b]
    thumbs = re.findall(r'<div class="gallery-thumb[^"]*" onclick="switchGalleryImage\((\d+), this\)">\s*<img src="([^"]+)" alt="([^"]*?) thumbnail \d+"', block)
    names = [t[1] for t in thumbs]
    alt_base = thumbs[0][2] if thumbs else 'Product'
    keep = [n for n in names if not is_del(n, dels)]

    lines = ['                    <div class="gallery-thumbs" id="galleryThumbs">']
    for idx, src in enumerate(keep):
        active = ' active' if idx == 0 else ''
        lines.append('                <div class="gallery-thumb%s" onclick="switchGalleryImage(%d, this)">' % (active, idx))
        lines.append('                    <img src="%s" alt="%s thumbnail %d" loading="lazy" onerror="this.parentElement.style.display=\'none\'">' % (src, alt_base, idx + 1))
        lines.append('                </div>')
    s = s[:a] + '\n'.join(lines) + '\n                    </div>\n                    ' + s[b:]

    # JSON-LD
    js_imgs = []
    for src in keep:
        rel = src[3:] if src.startswith('../') else src
        js_imgs.append('https://minglulighting.com/' + rel)
    arr = '  "image": [\n' + ',\n'.join('    "%s"' % u for u in js_imgs) + '\n  ],'
    s, k = re.subn(r'  "image": \[.*?\n  \],', arr, s, count=1, flags=re.S)

    # og/twitter 若指向删除图
    for prop in ('og:image', 'twitter:image'):
        m = re.search(r'%s" content="([^"]*)"' % prop, s)
        if m and is_del(m.group(1), dels):
            s = s[:m.start(1)] + js_imgs[0] + s[m.end(1):]

    open(p, 'w', encoding='utf-8', newline='').write(s)

    # JS 数据
    i = js.find('{id:"%s"' % pid)
    nxt = js.find('{id:"', i + 5)
    seg = js[i:nxt]
    jimg = seg.split('image:"')[1].split('"')[0]
    if is_del(jimg, dels):
        seg = re.sub(r'image:"[^"]*"', 'image:"%s"' % (js_imgs[0].replace('https://minglulighting.com/', '')), seg, count=1)
    gallery = 'galleryImages:[' + ','.join('"%s"' % u.replace('https://minglulighting.com/', '') for u in js_imgs) + ']'
    seg = re.sub(r'galleryImages:\[[^\]]*\]', gallery, seg, count=1)
    js = js[:i] + seg + js[nxt:]

    print('%s  %d -> %d 张 | JSON %d 条 | 主图 %s' % (pid, len(names), len(keep), k, keep[0]))

open('assets/js/products-data.js', 'w', encoding='utf-8', newline='').write(js)
print('products-data.js 已写入')
