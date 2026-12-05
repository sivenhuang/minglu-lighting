import re
s = open('assets/js/products-data.js', encoding='utf-8').read()
for pid in ['p22', 'p136', 'p139', 'p148']:
    m = re.search(r'\{id:"' + pid + r'".{0,1200}', s)
    t = m.group(0)
    img = re.search(r'image:"([^"]+)"', t).group(1)
    gal = re.search(r'galleryImages:\[([^\]]*)\]', t).group(1)
    print(pid, 'image=', img)
    print('  gallery=', gal[:220])
