import re, os
for pid in ['p97', 'p125']:
    s = open('product/' + pid + '.html', encoding='utf-8').read()
    m = re.search(r'<div class="gallery-thumbs" id="galleryThumbs">(.*?)</div>\s*<button class="thumbs-arrow thumbs-arrow-right"', s, re.S)
    thumbs = re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', m.group(1)) if m else []
    print(pid, 'html thumbs:', len(thumbs), thumbs[:3])
    d = open('assets/js/products-data.js', encoding='utf-8').read()
    m2 = re.search(r'\{id:"' + pid + r'".{0,1100}', d)
    t = m2.group(0)
    print('  data image:', re.search(r'image:"([^"]+)"', t).group(1))
    gal = re.search(r'galleryImages:\[([^\]]*)\]', t).group(1)
    print('  data gallery count:', gal.count('assets/images') if gal else 0)
