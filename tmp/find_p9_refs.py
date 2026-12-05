import re

DEL = ['20240426163304761', '20240426163256133', '20240426163301574',
       '20240426163302111', '20240426163306548', '20240426163259539']
s = open('assets/js/products-data.js', encoding='utf-8').read()
for m in re.finditer(r'\{id:"(p\d+)"', s):
    start = m.start()
    nxt = s.find('{id:"p', start + 10)
    seg = s[start:nxt if nxt > 0 else len(s)]
    hit = [d for d in DEL if d in seg]
    if hit:
        print(m.group(1), 'hits', len(hit), hit)
