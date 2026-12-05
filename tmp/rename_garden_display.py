# -*- coding: utf-8 -*-
"""Solar Garden Light -> Solar Garden/Lawn Lights（显示名，保留 URL）"""
import re, glob

NEW = 'Solar Garden/Lawn Lights'
SKIP = ('tmp/', 'output/', '.git/', '.playwright-cli/')

rules = [
    # JSON-LD 分类字段
    (r'"category": "Solar Garden Light"', '"category": "__NEW__"'),
    # 面包屑 JSON-LD（分类 URL 同行）
    (r'("name": ")Solar Garden Light(",[\s\S]{0,120}?category/solar-garden-light\.html")', r'\1__NEW__\2'),
    # 分类页 CollectionPage 名称
    (r'("name": ")Solar Garden Light(",\s*\n\s*"description")', r'\1__NEW__\2'),
    # head / h1
    (r'(<title>)Solar Garden Light( —)', r'\1__NEW__\2'),
    (r'(og:title" content=")Solar Garden Light( —)', r'\1__NEW__\2'),
    (r'(twitter:title" content=")Solar Garden Light( —)', r'\1__NEW__\2'),
    (r'(<h1>)Solar Garden Light(</h1>)', r'\1__NEW__\2'),
    # 筛选按钮 / 下拉
    (r'(<a href="solar-garden-light\.html" class="filter-btn[^"]*">)Solar Garden Light(</a>)', r'\1__NEW__\2'),
    (r'(<option value="solar-garden-light\.html"[^>]*>)Solar Garden Light(</option>)', r'\1__NEW__\2'),
    # 分类链接锚文本
    (r'(<a href="[^"]*?category=solar-garden-light[^"]*"[^>]*>)Solar Garden Light(</a>)', r'\1__NEW__\2'),
    # 卡片分类徽标 / 相关产品分类标签
    (r'(<div class="product-card-badge">)Solar Garden Light(</div>)', r'\1__NEW__\2'),
    (r'(<p>)Solar Garden Light( - Professional grade)', r'\1__NEW__\2'),
    (r'(<p>)Solar Garden Light(</p>)', r'\1__NEW__\2'),
    # 分类页 CTA 与 hero（复数写法）
    (r'(Need a Custom Quote for )Solar Garden Lights(\?)', r'\1__NEW__\2'),
    (r'(Enhance outdoor spaces with our solar )garden lights(\.)', r'\1Garden/Lawn lights\2'),
    (r'(Our solar )garden lights( provide subtle)', r'\1Garden/Lawn lights\2'),
    # 项目数据分类标签
    (r'(category: ")Solar Garden Light(")', r'\1__NEW__\2'),
    # 首页 hero alt
    (r'(alt=")Solar Garden Light(")', r'\1__NEW__\2'),
]

changed = []
for f in glob.glob('**/*', recursive=True):
    p = f.replace('\\', '/')
    if p.startswith(SKIP) or not p.endswith(('.html', '.js', '.xml')):
        continue
    if p == 'assets/js/products-data.js':
        continue
    s = open(f, encoding='utf-8').read()
    o = s
    for pat, rep in rules:
        s = re.sub(pat, rep, s)
    s = s.replace('__NEW__', NEW)
    if s != o:
        open(f, 'w', encoding='utf-8', newline='\n').write(s)
        changed.append(p)
print('changed', len(changed), 'files')
for p in changed:
    print(' ', p)
