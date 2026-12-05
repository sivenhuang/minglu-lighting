"""Add missing SG-6/4.webp to p153 gallery (between 3 and 6)."""
import re
F = 'product/p153.html'
f = open(F, encoding='utf-8').read()
D = 'assets/js/products-data.js'
d = open(D, encoding='utf-8').read()

# HTML: thumbs block
m = re.search(r'(<div class="gallery-thumbs" id="galleryThumbs">)(.*?)(\n\s*</div>\s*<button class="thumbs-arrow thumbs-arrow-right")', f, re.S)
block = m.group(2)
old = '<img src="../assets/images/products/SG-6/3.webp" alt="SG-6 Solar garden lawn light thumbnail 3" loading="lazy" onerror="this.parentElement.style.display=\'none\'">'
new = old + '\n                </div>\n                <div class="gallery-thumb" onclick="switchGalleryImage(4, this)">\n                    <img src="../assets/images/products/SG-6/4.webp" alt="SG-6 Solar garden lawn light thumbnail 4" loading="lazy" onerror="this.parentElement.style.display=\'none\'">'
# renumber subsequent onclick indices 4..6 -> 5..7 and thumbnail labels 5..7 -> 6..8
block2 = block.replace('switchGalleryImage(4, this)', 'switchGalleryImage(99, this)')
block2 = block2.replace('switchGalleryImage(5, this)', 'switchGalleryImage(6, this)')
block2 = block2.replace('switchGalleryImage(6, this)', 'switchGalleryImage(7, this)')
block2 = block2.replace('switchGalleryImage(99, this)', 'switchGalleryImage(5, this)')
block2 = block2.replace('thumbnail 5"', 'thumbnail 6"').replace('thumbnail 6"', 'thumbnail 7"').replace('thumbnail 7"', 'thumbnail 8"')
# careful: chain replacement double-applies; do explicit from high to low instead
block2 = block
for idx in (6, 5, 4):
    block2 = block2.replace('switchGalleryImage(' + str(idx) + ', this)', 'switchGalleryImage(' + str(idx+1) + ', this)')
for n in (7, 6, 5):
    block2 = block2.replace('thumbnail ' + str(n) + '"', 'thumbnail ' + str(n+1) + '"')
block2 = block2.replace(old, new)
assert block2 != block, 'HTML block unchanged'
f = f[:m.start(2)] + block2 + f[m.end(2):]
# JSON-LD image array
ld = 'https://minglulighting.com/assets/images/products/SG-6/4.webp'
f = f.replace('    "https://minglulighting.com/assets/images/products/SG-6/3.webp",',
              '    "https://minglulighting.com/assets/images/products/SG-6/3.webp",\n    "' + ld + '",', 1)
open(F, 'w', encoding='utf-8', newline='\n').write(f)

# data.js
dm = re.search(r'\{id:"p153".{0,1200}', d)
db = dm.group(0)
db2 = db.replace('"assets/images/products/SG-6/3.webp","assets/images/products/SG-6/6.webp"',
                 '"assets/images/products/SG-6/3.webp","assets/images/products/SG-6/4.webp","assets/images/products/SG-6/6.webp"', 1)
assert db2 != db, 'data unchanged'
d = d[:dm.start()] + db2 + d[dm.end():]
open(D, 'w', encoding='utf-8', newline='\n').write(d)
print('p153 gallery -> 8 images')
