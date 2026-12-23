#!/usr/bin/env python3
"""Shorten 14 over-long product titles to <=60 chars, keeping unique angles.

每个 title 保留: 型号 + 品类 + 1-2 核心卖点 + 品牌。
同型号多页用不同卖点词区分，避免压缩后互相重复。

Usage: python marketing/seo_shorten_titles.py [--apply]
"""
import re, sys
APPLY = '--apply' in sys.argv

# pid -> new title
TITLES = {
 'p109': "ML6 Modular LED Street Light 50-300W | Minglu",
 'p110': "ML6 LED Street Light Fixtures Manufacturer | Minglu",
 'p112': "ML6 IP65 Modular LED Street Light 60-300W | Minglu",
 'p114': "M23 IP66 LED Flood Light 100W 6000K | Minglu",
 'p117': "M23 Energy-Saving LED Flood Light 100-200W | Minglu",
 'p118': "M23 150lm/W COB LED Tunnel Light 150W | Minglu",
 'p119': "M23 Adjustable LED Wall Flood Light 150W | Minglu",
 'p120': "M23 IP66 LED Flood Light Fixtures 50-300W | Minglu",
 'p122': "M23 High-Lumen COB LED Flood Light 200W | Minglu",
 'p125': "BY Solar Powered LED Flood Light 100-120W | Minglu",
 'p132': "UFO-E3 LED High Bay Light for Courts | Minglu",
 'p133': "UFO-E1 IP65 LED High Bay Light 100-200W | Minglu",
 'p15':  "MTR All-in-Two Solar Street Light 80-200W | Minglu",
 'p47':  "T22/T23/T24 All-in-One Solar Street Light | Minglu",
}

def apply_title(s, title):
    s = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', s, count=1, flags=re.S)
    s = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1)+title+m.group(2), s, count=1)
    s = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")', lambda m: m.group(1)+title+m.group(2), s, count=1)
    return s

titles=list(TITLES.values())
print(f'entries={len(TITLES)} unique={len(set(titles))}')
over=[(p,len(t)) for p,t in TITLES.items() if len(t)>60]
if over: print('OVER:',over)

changed=0
for pid,title in TITLES.items():
    path=f'product/{pid}.html'
    s=open(path,encoding='utf-8').read()
    new=apply_title(s,title)
    if APPLY and new!=s:
        open(path,'w',encoding='utf-8',newline='').write(new); changed+=1
    if not APPLY:
        old=re.search(r'<title>(.*?)</title>',s,re.S).group(1).strip()
        print(f'{pid}: {len(title):2}  {old[:45]} -> {title}')
if APPLY: print(f'APPLIED: {changed} files')
else: print('(dry-run)')
