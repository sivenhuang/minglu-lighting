import re

s = open('assets/js/products-data.js', encoding='utf-8').read()


def seg(pid):
    i = s.index('{id:"%s"' % pid)
    j = s.find('{id:"', i + 5)
    return s[i:j] if j > 0 else s[i:]


def field(t, key):
    a = t.find(key + ':"')
    b = t.find('"', a + len(key) + 2)
    return t[a + len(key) + 2:b]


def arr(t, key):
    a = t.find(key + ':[')
    b = t.find(']', a)
    raw = t[a + len(key) + 2:b]
    return [x for x in raw.split(',') if x]


for pid in ('p98', 'p154'):
    t = seg(pid)
    g = arr(t, 'galleryImages')
    d = arr(t, 'detailImages')
    print(pid, '| image', field(t, 'image'))
    print('   gallery', len(g), [x.split('/')[-1] for x in g])
    print('   detail ', len(d), d[0].split('/')[-1], '...', d[-1].split('/')[-1])

print('产品总数', len(re.findall(r'\{id:"p\d+"', s)))
