import re
import os

DEL = ['20240426163304761.webp', '20240426163256133.webp', '20240426163301574.webp',
       '20240426163302111.webp', '20240426163306548.webp', '20240426163259539.webp']

path = 'assets/js/products-data.js'
data = open(path, encoding='utf-8').read()

# scope to p9 entry only
m = re.search(r'\{id:"p9".{0,12000}', data)
start = m.start()
nxt = data.find('{id:"p', start + 10)
end = nxt if nxt > 0 else len(data)
seg = data[start:end]

dm = re.search(r'(detailImages:\[)([^\]]*)(\])', seg)
assert dm, 'detailImages not found'
urls = re.findall(r'"assets/images/([^"]+\.webp)"', dm.group(2))
kept = [u for u in urls if os.path.basename(u) not in DEL]
assert len(urls) - len(kept) == 5, 'delete count %d' % (len(urls) - len(kept))
newseg = seg[:dm.start(2)] + ','.join('"assets/images/%s"' % u for u in kept) + seg[dm.end(2):]
data = data[:start] + newseg + data[end:]
open(path, 'w', encoding='utf-8', newline='\n').write(data)
print('detailImages:', len(urls), '->', len(kept))
