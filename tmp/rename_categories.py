# -*- coding: utf-8 -*-
"""Solar Garden/Lawn Light 分类更名：名称与 URL 对调，保留旧 lawn URL 跳转"""
import re, json, glob, os

OLD = {'garden': ('solar-garden-light', 'Solar Garden Light'),
       'lawn': ('solar-lawn-light', 'Solar Lawn Light')}
NEW = {'garden': ('solar-yard-light', 'Solar Yard Light'),
       'lawn': ('solar-garden-light', 'Solar Garden Light')}

SKIP = ('tmp/', 'output/', '.git/', '.playwright-cli/')
files = []
for f in glob.glob('**/*', recursive=True):
    p = f.replace('\\', '/')
    if p.startswith(SKIP) or not p.endswith(('.html', '.js', '.xml')):
        continue
    if p == 'assets/js/products-data.js':
        continue
    files.append(p)


def slug_swap(s):
    """只换分类 URL/slug，保留博客文章 slug（后面跟 - 的不动）"""
    pat = re.compile(r'solar-garden-light(?=\.html|[?\'"\s]|$)|solar-lawn-light(?=\.html|[?\'"\s]|$)')

    def rep(m):
        t = m.group(0)
        return '__SLUGYARD__' if t == 'solar-garden-light' else '__SLUGGARDEN__'

    s = pat.sub(rep, s)
    return s.replace('__SLUGYARD__', 'solar-yard-light').replace('__SLUGGARDEN__', 'solar-garden-light')


def name_swap(s):
    """仅替换分类语义的显示名，保住产品型号名与博客正文"""
    rules = [
        # JSON-LD 分类字段
        (r'"category": "Solar Garden Light"', '"category": "__YARD__"'),
        (r'"category": "Solar Lawn Light"', '"category": "__GARDEN__"'),
        # 面包屑 JSON-LD（与分类 URL 同行）
        (r'("name": ")Solar Garden Light(",[\s\S]{0,120}?category/solar-yard-light\.html")', r'\1__YARD__\2'),
        (r'("name": ")Solar Lawn Light(",[\s\S]{0,120}?category/solar-garden-light\.html")', r'\1__GARDEN__\2'),
        # 分类页 CollectionPage 名称
        (r'("name": ")Solar Garden Light(",\s*\n\s*"description")', r'\1__YARD__\2'),
        (r'("name": ")Solar Lawn Light(",\s*\n\s*"description")', r'\1__GARDEN__\2'),
        # 分类页 head / h1
        (r'(<title>)Solar Garden Light( —)', r'\1__YARD__\2'),
        (r'(<title>)Solar Lawn Light( —)', r'\1__GARDEN__\2'),
        (r'(og:title" content=")Solar Garden Light( —)', r'\1__YARD__\2'),
        (r'(og:title" content=")Solar Lawn Light( —)', r'\1__GARDEN__\2'),
        (r'(twitter:title" content=")Solar Garden Light( —)', r'\1__YARD__\2'),
        (r'(twitter:title" content=")Solar Lawn Light( —)', r'\1__GARDEN__\2'),
        (r'(<h1>)Solar Garden Light(</h1>)', r'\1__YARD__\2'),
        (r'(<h1>)Solar Lawn Light(</h1>)', r'\1__GARDEN__\2'),
        # 筛选按钮 / 下拉 option（URL 已换）
        (r'(<a href="solar-yard-light\.html" class="filter-btn[^"]*">)Solar Garden Light(</a>)', r'\1__YARD__\2'),
        (r'(<a href="solar-garden-light\.html" class="filter-btn[^"]*">)Solar Lawn Light(</a>)', r'\1__GARDEN__\2'),
        (r'(<option value="solar-yard-light\.html">)Solar Garden Light(</option>)', r'\1__YARD__\2'),
        (r'(<option value="solar-garden-light\.html">)Solar Lawn Light(</option>)', r'\1__GARDEN__\2'),
        # 分类链接锚文本
        (r'(<a href="[^"]*?category=solar-yard-light[^"]*"[^>]*>)Solar Garden Light(</a>)', r'\1__YARD__\2'),
        (r'(<a href="[^"]*?category=solar-garden-light[^"]*"[^>]*>)Solar Lawn Light(</a>)', r'\1__GARDEN__\2'),
        # 卡片分类徽标 + 相关产品分类标签
        (r'(<div class="product-card-badge">)Solar Garden Light(</div>)', r'\1__YARD__\2'),
        (r'(<div class="product-card-badge">)Solar Lawn Light(</div>)', r'\1__GARDEN__\2'),
        (r'(<p>)Solar Garden Light( - Professional grade)', r'\1__YARD__\2'),
        (r'(<p>)Solar Lawn Light( - Professional grade)', r'\1__GARDEN__\2'),
        (r'(<p>)Solar Garden Light(</p>)', r'\1__YARD__\2'),
        (r'(<p>)Solar Lawn Light(</p>)', r'\1__GARDEN__\2'),
        # 分类页 CTA 标题
        (r'(Need a Custom Quote for )Solar Garden Lights(\?)', r'\1__YARD__s\2'),
        (r'(Need a Custom Quote for )Solar Lawn Lights(\?)', r'\1__GARDEN__s\2'),
        # 项目数据分类标签
        (r'(category: ")Solar Garden Light(")', r'\1__YARD__\2'),
        (r'(category: ")Solar Lawn Light(")', r'\1__GARDEN__\2'),
        # 首页 hero alt
        (r'(alt=")Solar Garden Light(")', r'\1__YARD__\2'),
    ]
    for pat, rep in rules:
        s = re.sub(pat, rep, s)
    return s.replace('__YARD__', 'Solar Yard Light').replace('__GARDEN__', 'Solar Garden Light')


changed = []
for p in files:
    s = open(p, encoding='utf-8').read()
    o = s
    s = slug_swap(s)
    s = name_swap(s)
    if s != o:
        open(p, 'w', encoding='utf-8', newline='\n').write(s)
        changed.append(p)

print('changed', len(changed), 'files')
for p in changed[:15]:
    print(' ', p)
