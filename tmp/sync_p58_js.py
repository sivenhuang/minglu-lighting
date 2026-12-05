import re

KEEP = ['20230911160416322', '20230911160415279', '20230911160422977', '20230911160417736',
        '20230911160419863', '20230911160421566', '20230911160420807']

js = open('assets/js/products-data.js', encoding='utf-8').read()
i = js.find('{id:"p58"')
nxt = js.find('{id:"', i + 5)
seg = js[i:nxt]

a = seg.find('galleryImages:[') + len('galleryImages:[')
b = seg.find(']', a)
old = seg[a:b]
new = ','.join('"assets/images/all-products/%s.webp"' % n for n in KEEP)
print('旧 gallery:', old.count('webp'), '项')
seg = seg[:a] + new + seg[b:]
js = js[:i] + seg + js[nxt:]
open('assets/js/products-data.js', 'w', encoding='utf-8', newline='').write(js)

js2 = open('assets/js/products-data.js', encoding='utf-8').read()
i = js2.find('{id:"p58"')
nxt = js2.find('{id:"', i + 5)
seg = js2[i:nxt]
a = seg.find('galleryImages:[') + len('galleryImages:[')
b = seg.find(']', a)
items = [x.strip().strip('"').split('/')[-1] for x in seg[a:b].split(',') if x.strip()]
print('新 gallery:', len(items), items)
