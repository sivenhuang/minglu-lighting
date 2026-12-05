import re, subprocess, os

# 分类页标题统计
out = subprocess.run(['curl', '-s', '--max-time', '40', '-x', 'http://127.0.0.1:7897',
                      'https://minglulighting.com/category/led-street-light.html?x=1'],
                     capture_output=True, text=True, encoding='utf-8').stdout
titles = re.findall(r'class="product-card-title" target="_blank">([^<]*)', out)
print('分类页卡片标题:', len(titles), '条')
for t, c in sorted(((t, titles.count(t)) for t in set(titles)), key=lambda x: -x[1]):
    print('   %-28s x%d' % (t, c))
print('分类页含 JSON-LD 名称 Minglu LED Street Light:', out.count('"name": "Minglu LED Street Light"'))

# 列表页数据
js = subprocess.run(['curl', '-s', '--max-time', '60', '-x', 'http://127.0.0.1:7897',
                     'https://minglulighting.com/assets/js/products-data.js?v=31'],
                    capture_output=True, text=True, encoding='utf-8').stdout
for pid in ('p105', 'p106', 'p107', 'p108', 'p109', 'p110', 'p112', 'p113'):
    i = js.find('{id:"%s"' % pid)
    seg = js[i:i + 160]
    m = re.search(r'name:"([^"]*)"', seg)
    print(pid, '|', m.group(1) if m else '?')

ver = subprocess.run(['curl', '-s', '--max-time', '30', '-x', 'http://127.0.0.1:7897',
                      'https://minglulighting.com/products.html'],
                     capture_output=True, text=True, encoding='utf-8').stdout
print('页面引用版本:', re.search(r'products-data\.js\?v=\d+', ver).group(0) if 'products-data' in ver else '未取到')
