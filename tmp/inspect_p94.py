import re, os

DEL = ['20230911163924639', '20230911163949265', '20230911163940334',
       '20230911164001418', '20230911163955138', '20240426172004474']

js = open('assets/js/products-data.js', encoding='utf-8').read()
i = js.find('{id:"p94"')
j = js.find('{id:"', i + 5)
seg = js[i:j]

print('JS image:', seg.split('image:"')[1].split('"')[0])

for key in ('galleryImages', 'detailImages'):
    a = seg.find(key + ':[')
    if a < 0:
        print(key, '无')
        continue
    b = seg.find(']', a)
    items = [x.strip().strip('"') for x in seg[a + len(key) + 2:b].split(',') if x.strip()]
    print(key, len(items))
    for x in items:
        mark = '  <<待删' if any(d in x for d in DEL) else ''
        print('   ', x.split('/')[-1], mark)

t = open('category/solar-pillar-light.html', encoding='utf-8').read()
print('分类页引用:', [(k, t.count(k)) for k in DEL if k in t] or '无')
print('分类页前 4 张图:', re.findall(r'<img src="([^"]+)"', t)[:4])
