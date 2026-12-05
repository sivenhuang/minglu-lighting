"""Rebuild p153 gallery from disk: og first (5), rest in natural order."""
import os, re
from urllib.parse import quote
F = 'product/p153.html'
s = open(F, encoding='utf-8').read()
lbdir = 'products/SG-6'
files = [x for x in os.listdir('assets/images/' + lbdir) if x.lower().endswith(('.webp', '.jpg', '.png'))]
def key(x):
    s0 = os.path.splitext(x)[0]
    return (0, int(s0)) if s0.isdigit() else (1, s0)
files = sorted(files, key=key)
first = '5.webp'
order = [first] + [x for x in files if x != first]
urls = ['../assets/images/' + lbdir + '/' + quote(x, safe='/') for x in order]

m = re.search(r'(<div class="gallery-thumbs" id="galleryThumbs">)(.*?)(\n\s*</div>\s*<button class="thumbs-arrow thumbs-arrow-right")', s, re.S)
newthumbs = []
for i, u in enumerate(urls):
    newthumbs.append(
        '                <div class="gallery-thumb' + (' active' if i == 0 else '') + '" onclick="switchGalleryImage(' + str(i) + ', this)">\n'
        '                    <img src="' + u + '" alt="SG-6 Solar garden lawn light thumbnail ' + str(i+1) + '" loading="lazy" onerror="this.parentElement.style.display=\'none\'">\n'
        '                </div>'
    )
block = '\n' + '\n'.join(newthumbs)
s = s[:m.start(2)] + block + s[m.end(2):]
# JSON-LD array
https = ['https://minglulighting.com/assets/images/' + lbdir + '/' + quote(x, safe='/') for x in order]
arr = ',\n'.join('    "' + u + '"' for u in https)
s = re.sub(r'("image"\s*:\s*\[).*?(\n\s*\])', lambda mm: mm.group(1) + '\n' + arr + mm.group(2), s, count=1, flags=re.S)
open(F, 'w', encoding='utf-8', newline='\n').write(s)
print('order:', order)
