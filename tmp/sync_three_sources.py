"""Sync HTML thumbs + JSON-LD image to data.js galleryImages for mismatched pages.
data.js is authoritative. OG and main image are left untouched (design choice)."""
import re, os
from urllib.parse import quote, unquote

PIDS = ['p35', 'p60', 'p8', 'p97', 'p137']
D = open('assets/js/products-data.js', encoding='utf-8').read()

for pid in PIDS:
    m = re.search(r'\{id:"' + pid + r'".{0,1800}', D)
    seg = m.group(0)
    gm = re.search(r'galleryImages:\[([^\]]*)\]', seg)
    gallery = [unquote(x) for x in re.findall(r'"assets/images/([^"]+)"', gm.group(1))]
    if not gallery:
        print(pid, 'NO GALLERY'); continue

    f = 'product/' + pid + '.html'
    s = open(f, encoding='utf-8').read()

    # rebuild HTML thumbs from gallery
    thumbs = []
    altbase = pid
    am = re.search(r'alt="([^"]+?) thumbnail', s)
    if am: altbase = am.group(1)
    for i, g in enumerate(gallery):
        u = '../assets/images/' + quote(g, safe='/')
        thumbs.append(
            '                <div class="gallery-thumb' + (' active' if i == 0 else '') + '" onclick="switchGalleryImage(' + str(i) + ', this)">\n'
            '                    <img src="' + u + '" alt="' + altbase + ' thumbnail ' + str(i+1) + '" loading="lazy" onerror="this.parentElement.style.display=\'none\'">\n'
            '                </div>'
        )
    bm = re.search(r'(<div class="gallery-thumbs" id="galleryThumbs">)(.*?)(\n\s*</div>\s*<button class="thumbs-arrow thumbs-arrow-right")', s, re.S)
    if not bm:
        print(pid, 'NO THUMBS BLOCK'); continue
    s = s[:bm.start(2)] + '\n' + '\n'.join(thumbs) + s[bm.end(2):]

    # rebuild JSON-LD image array from gallery
    https = ['https://minglulighting.com/assets/images/' + quote(g, safe='/') for g in gallery]
    arr = ',\n'.join('    "' + u + '"' for u in https)
    s = re.sub(r'("image"\s*:\s*\[).*?(\n\s*\])', lambda mm: mm.group(1) + '\n' + arr + mm.group(2), s, count=1, flags=re.S)

    open(f, 'w', encoding='utf-8', newline='\n').write(s)
    print(pid, 'gallery', len(gallery), 'synced')
