s = open('sitemap.xml', encoding='utf-8').read()

old = '''    <loc>https://minglulighting.com/product/p98.html</loc>
    <lastmod>2026-07-21</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>'''

new = '''    <loc>https://minglulighting.com/product/p98.html</loc>
    <lastmod>2026-12-03</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>
  <url>
    <loc>https://minglulighting.com/product/p154.html</loc>
    <lastmod>2026-12-03</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>'''

assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
open('sitemap.xml', 'w', encoding='utf-8', newline='').write(s)

import xml.etree.ElementTree as ET
ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
r = ET.parse('sitemap.xml').getroot()
print('XML OK, URL 数 =', len(r.findall(ns + 'url')))
print('p154 在 sitemap:', 'product/p154.html' in s)
