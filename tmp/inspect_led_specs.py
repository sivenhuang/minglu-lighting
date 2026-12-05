import re

PIDS = ['p105', 'p106', 'p107', 'p108', 'p109', 'p110', 'p112', 'p113']
for pid in PIDS:
    s = open('product/%s.html' % pid, encoding='utf-8').read()
    def g(pat, default='-'):
        m = re.search(pat, s, re.S)
        return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else default
    print('=' * 60)
    print(pid)
    print('  title:', g(r'<title>(.*?)</title>')[:90])
    print('  h1   :', g(r'<h1>(.*?)</h1>')[:80])
    print('  power:', g(r'<td>Rated Power</td><td>(.*?)</td>'))
    print('  chip :', g(r'<td>LED Chip</td><td>(.*?)</td>')[:60])
    print('  size :', g(r'<td>(?:Lamp Size|Dimensions \(Lamp\))</td><td>(.*?)</td>')[:40])
    print('  mat  :', g(r'<td>Material</td><td>(.*?)</td>')[:30])
    print('  主图 :', g(r'id="productMainImg" src="([^"]+)"')[:70])
