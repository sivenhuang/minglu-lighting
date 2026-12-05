s = open('assets/js/products-data.js', encoding='utf-8').read()

lb = ['assets/images/products/Tower/lb/%d.jpg' % i for i in range(1, 8)]
xq = ['assets/images/products/Tower/xq/%d.png' % i for i in range(1, 13)]


def jl(x):
    return '[' + ','.join('"%s"' % i for i in x) + ']'


i = s.index('{id:"p98"')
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
print('p98 数组已重建')
