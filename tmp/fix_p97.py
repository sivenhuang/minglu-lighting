"""p97: JSON-LD has 11 images while data has 7; also missing thumbs-arrow-right button."""
import re
from urllib.parse import quote, unquote
D = open('assets/js/products-data.js', encoding='utf-8').read()
m = re.search(r'\{id:"p97".{0,1800}', D)
gm = re.search(r'galleryImages:\[([^\]]*)\]', m.group(0))
gallery = [unquote(x) for x in re.findall(r'"assets/images/([^"]+)"', gm.group(1))]

f = 'product/p97.html'
s = open(f, encoding='utf-8').read()
https = ['https://minglulighting.com/assets/images/' + quote(g, safe='/') for g in gallery]
arr = ',\n'.join('    "' + u + '"' for u in https)
s = re.sub(r'("image"\s*:\s*\[).*?(\n\s*\])', lambda mm: mm.group(1) + '\n' + arr + mm.group(2), s, count=1, flags=re.S)

# add missing thumbs-arrow-right button after galleryThumbs closing div
old = '''                </div>
                </div>
            </div>
                        <!-- Right: Info -->'''
new = '''                </div>
                    <button class="thumbs-arrow thumbs-arrow-right" onclick="scrollThumbnails(1)" aria-label="Scroll thumbnails right">&#8250;</button>
                </div>
            </div>
                        <!-- Right: Info -->'''
if old in s:
    s = s.replace(old, new, 1)
    print('added thumbs-arrow-right')
else:
    print('button pattern not found')

open(f, 'w', encoding='utf-8', newline='\n').write(s)
print('JSON-LD synced to', len(gallery), 'images')
