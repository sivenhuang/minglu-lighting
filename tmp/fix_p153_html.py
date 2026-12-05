"""Insert SG-6/4.webp thumb into p153 HTML at position 4."""
import re
F = 'product/p153.html'
s = open(F, encoding='utf-8').read()
m = re.search(r'(<div class="gallery-thumbs" id="galleryThumbs">)(.*?)(\n\s*</div>\s*<button class="thumbs-arrow thumbs-arrow-right")', s, re.S)
block = m.group(2)
# locate the closing </div> after the 3.webp thumb, then insert new thumb before next thumb
lines = block.split('\n')
out = []
inserted = False
for line in lines:
    if not inserted and 'SG-6/6.webp' in line:
        # previous line is closing </div> of thumb 3; we are at opening div of 6
        out.append('                <div class="gallery-thumb" onclick="switchGalleryImage(4, this)">')
        out.append('                    <img src="../assets/images/products/SG-6/4.webp" alt="SG-6 Solar garden lawn light thumbnail 5" loading="lazy" onerror="this.parentElement.style.display=\'none\'">')
        out.append('                </div>')
        inserted = True
    out.append(line)
assert inserted, 'insert point not found'
block2 = '\n'.join(out)
s = s[:m.start(2)] + block2 + s[m.end(2):]
open(F, 'w', encoding='utf-8', newline='\n').write(s)
print('inserted')
