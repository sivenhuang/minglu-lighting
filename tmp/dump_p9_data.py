import re
s = open('assets/js/products-data.js', encoding='utf-8').read()
m = re.search(r'\{id:"p9".{0,12000}', s)
t = m.group(0)
print(t[600:1300])
