import re, os
s = open('product/p137.html', encoding='utf-8').read()
m = re.search(r'<div class="gallery-thumbs" id="galleryThumbs">(.*?)</div>\s*<button class="thumbs-arrow thumbs-arrow-right"', s, re.S)
thumbs = re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', m.group(1))
print('HTML thumbs:')
for t in thumbs:
    print(' ', t)
print('lb dir:', os.listdir('assets/images/products/TR348 with camera/lb'))
d = open('assets/js/products-data.js', encoding='utf-8').read()
m2 = re.search(r'\{id:"p137".{0,1100}', d)
t = m2.group(0)
print('data image:', re.search(r'image:"([^"]+)"', t).group(1))
print('data gallery:', re.search(r'galleryImages:\[([^\]]*)\]', t).group(1)[:350])
