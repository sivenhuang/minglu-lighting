"""Add missing carousel images back to gallery for p22/p136/p139/p148.
Rebuilds static thumbs + main image from disk lb dir; updates JSON-LD image array.
products-data.js is handled separately (it is minified)."""
import os, re
from urllib.parse import quote

PAGES = {
    'p22': 'products/TR348/lb',
    'p136': 'products/TK348/lb',
    'p139': 'products/MTR/lb',
    'p148': 'products/TSP/lb',
}

def disk_images(lbdir):
    p = 'assets/images/' + lbdir
    files = [x for x in os.listdir(p) if x.lower().endswith(('.webp', '.jpg', '.jpeg', '.png'))]
    def key(x):
        s = os.path.splitext(x)[0]
        return (0, int(s)) if s.isdigit() else (1, s)
    return sorted(files, key=key)

for pid, lbdir in PAGES.items():
    f = 'product/' + pid + '.html'
    s = open(f, encoding='utf-8').read()
    images = disk_images(lbdir)
    urls = ['../assets/images/' + lbdir + '/' + quote(x, safe='/') for x in images]
    m = re.search(r'(<div class="gallery-thumbs" id="galleryThumbs">)(.*?)(\n\s*</div>\s*<button class="thumbs-arrow thumbs-arrow-right")', s, re.S)
    if not m:
        print(pid, 'NO BLOCK'); continue
    block = m.group(2)
    am = re.search(r'alt="([^"]+?) thumbnail', block)
    altbase = am.group(1) if am else pid
    newthumbs = []
    for i, u in enumerate(urls):
        newthumbs.append(
            '                <div class="gallery-thumb' + (' active' if i == 0 else '') + '" onclick="switchGalleryImage(' + str(i) + ', this)">\n'
            '                    <img src="' + u + '" alt="' + altbase + ' thumbnail ' + str(i+1) + '" loading="lazy" onerror="this.parentElement.style.display=\'none\'">\n'
            '                </div>'
        )
    newblock = '\n' + '\n'.join(newthumbs)
    s = s[:m.start(2)] + newblock + s[m.end(2):]
    # main image -> first thumb
    s = re.sub(r'(<img id="productMainImg" src=")\.\./assets/images/[^"]+(")',
               lambda mm: mm.group(1) + urls[0] + mm.group(2), s)
    # JSON-LD image array: rebuild from disk (full https urls)
    https = ['https://minglulighting.com/assets/images/' + lbdir + '/' + quote(x, safe='/') for x in images]
    arr = ',\n'.join('    "' + u + '"' for u in https)
    s = re.sub(r'("image"\s*:\s*\[).*?(\n\s*\])',
               lambda mm: mm.group(1) + '\n' + arr + mm.group(2), s, count=1, flags=re.S)
    open(f, 'w', encoding='utf-8', newline='\n').write(s)
    print(pid, 'thumbs ->', len(urls), '|', images)
