import re
from urllib.parse import unquote
for pid in ['p35', 'p60', 'p8', 'p97', 'p137']:
    s = open('product/' + pid + '.html', encoding='utf-8').read()
    m = re.search(r'<div class="gallery-thumbs" id="galleryThumbs">(.*?)</div>\s*<button class="thumbs-arrow thumbs-arrow-right"', s, re.S)
    html = [unquote(x) for x in re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', m.group(1))] if m else []
    jm = re.search(r'"image"\s*:\s*\[(.*?)\]', s, re.S)
    js = [unquote(x.split('/assets/images/')[-1]) for x in re.findall(r'"(https://minglulighting.com/assets/images/[^"]+)"', jm.group(1))] if jm else []
    print('===', pid)
    print('HTML thumbs', len(html))
    for x in html: print('  H', x)
    print('JSON-LD', len(js))
    for x in js: print('  J', x)
