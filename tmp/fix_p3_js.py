import re

s = open('assets/js/products-data.js', encoding='utf-8').read()

lb = ['assets/images/products/LY30/lb/主图%d.jpg' % i for i in range(1, 6)]
xq = ['assets/images/products/LY30/xq/详情页%d.jpg' % i for i in range(1, 6)] + ['assets/images/products/LY30/xq/详情页6.png']


def jl(x):
    return '[' + ','.join('"%s"' % i for i in x) + ']'


i = s.index('{id:"p3"')
j = s.index('{id:"', i + 5)
seg = s[i:j]

a = seg.index('image:"') + 7
b = seg.index('"', a)
seg = seg[:a] + lb[0] + seg[b:]

for key, new in (('galleryImages', jl(lb)), ('detailImages', jl(xq))):
    a = seg.index(key + ':[')
    b = seg.index(']', a) + 1
    seg = seg[:a] + key + ':' + new + seg[b:]

s = s[:i] + seg + s[j:]
open('assets/js/products-data.js', 'w', encoding='utf-8', newline='').write(s)

t = s[s.index('{id:"p3"'):s.index('{id:"', s.index('{id:"p3"') + 5)]
print('p3 image:', t[t.index('image:"') + 7:t.index('"', t.index('image:"') + 7)])
print('gallery 项数', t[t.index('galleryImages:[ '):].count('主图') if '主图' in t else t.count('LY30/lb'))
print('detail 项数', t.count('LY30/xq'))
