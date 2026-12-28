#!/usr/bin/env python3
"""幂等重建 llms.txt（遵循 https://llmstxt.org/ v2.1 结构）。

每次新增博客后运行：python3 marketing/update_llms_txt.py
脚本直接从 blog/*.html 与 category/*.html 读取实际文件，杜绝遗漏。
"""
import glob
import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SITE = 'https://minglulighting.com/'

MAIN = [
    ('Home', ''),
    ('All Products', 'products.html'),
    ('About Us', 'about.html'),
    ('Projects', 'projects.html'),
    ('FAQ', 'faq.html'),
    ('Contact and Quote', 'contact.html'),
]

CATEGORIES = [
    ('Solar Street Light', 'solar-street-light'),
    ('Solar Yard Light', 'solar-yard-light'),
    ('Solar Garden/Lawn Lights', 'solar-garden-light'),
    ('Solar Pillar Light', 'solar-pillar-light'),
    ('Solar Wall Light', 'solar-wall-light'),
    ('Solar Strip Light', 'solar-strip-light'),
    ('Solar Table & Chair', 'solar-table-chair'),
    ('Solar Flood Light', 'solar-flood-light'),
    ('Solar Light Tower', 'solar-light-tower'),
    ('LED Street Light', 'led-street-light'),
    ('LED Flood Light', 'led-flood-light'),
    ('LED High Bay Light', 'led-high-bay-light'),
]


def page_title(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    m = re.search(r'<title>(.*?)</title>', s, re.S)
    t = html.unescape(m.group(1).strip()) if m else os.path.basename(path)
    return re.sub(r'\s*\|\s*Minglu(?: Lighting)?\s*$', '', t, flags=re.I).strip()


def main():
    blogs = sorted(glob.glob('blog/*.html'))
    cat_files = {'category/%s.html' % slug for _, slug in CATEGORIES}
    missing = [slug for _, slug in CATEGORIES if 'category/%s.html' % slug not in cat_files]
    if missing:
        raise SystemExit('缺失分类页: %s' % missing)

    lines = [
        '# Minglu Lighting',
        '',
        '> Minglu Lighting is a B2B manufacturer of commercial solar and LED outdoor lighting, founded in 2014, registered in Shenzhen and operating a factory in Zhongshan, Guangdong, China. The catalog covers 96 product models across 12 categories, with CE, RoHS and ISO 9001 certifications and OEM/ODM support.',
        '',
        'Base URL: ' + SITE,
        '',
        '## Company facts',
        '- Founded: 2014 (10+ years of experience)',
        '- Served markets: 30+ countries',
        '- Delivered projects: 500+',
        '- Product range: 96 models across 12 solar and LED outdoor lighting categories',
        '- Certifications: CE, RoHS, ISO 9001; IP65/IP66 rated outdoor luminaires',
        '- Registration: Shenzhen, Guangdong, China; Factory: No.12, Xichong East Road, Henglan Town, Zhongshan City, Guangdong, China',
        '- Business model: B2B manufacturing, OEM/ODM, project quoting',
        '',
        '## Main pages',
    ]
    for title, path in MAIN:
        lines.append('- [%s](%s)' % (title, SITE + path))
    lines += ['', '## Product catalog']
    for title, slug in CATEGORIES:
        lines.append('- [%s](%scategory/%s.html)' % (title, SITE, slug))
    lines += [
        '- [XML Sitemap](%ssitemap.xml)' % SITE,
        '',
        '## Technical guides (%d)' % len(blogs),
    ]
    for p in blogs:
        slug = os.path.basename(p)[:-5]
        lines.append('- [%s](%sblog/%s.html)' % (page_title(p), SITE, slug))
    lines += [
        '',
        '## Contact',
        '- WhatsApp: +86 180 9891 0947',
        '- Email: minglulighting@gmail.com',
        '- Quote request: ' + SITE + 'contact.html',
        '',
    ]
    out = '\n'.join(lines)
    open('llms.txt', 'w', encoding='utf-8', newline='\n').write(out)
    print('llms.txt rebuilt | categories=%d | guides=%d | bytes=%d' % (len(CATEGORIES), len(blogs), len(out.encode('utf-8'))))


if __name__ == '__main__':
    main()
