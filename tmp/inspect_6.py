import re
D = open('assets/js/products-data.js', encoding='utf-8').read()
for pid in ['p35', 'p60', 'p8', 'p97', 'p125', 'p137']:
    m = re.search(r'\{id:"' + pid + r'".{0,1600}', D)
    seg = m.group(0)
    im = re.search(r'image:"assets/images/([^"]+)"', seg)
    gm = re.search(r'galleryImages:\[([^\]]*)\]', seg)
    g = re.findall(r'"assets/images/([^"]+)"', gm.group(1)) if gm else []
    print(pid, 'data image=', im.group(1) if im else '-')
    print('  gallery', len(g), g[:10])
