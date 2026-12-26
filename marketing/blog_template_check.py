#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""博客模板与产品规格一致性自检。
用法：python marketing/blog_template_check.py
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

files = sorted(glob.glob('blog/*.html'))
errors = []
sigs = {}

REQUIRED = [
    (r'<header class="header"', 'header'),
    (r'<footer class="footer">', 'footer'),
    (r'id="productsDropdown"', 'products dropdown'),
    (r'class="btn-quote">Quick Quote</a>', 'Quick Quote'),
    (r'class="whatsapp-float"[^>]*id="whatsappFloat"', 'WhatsApp float'),
    (r'id="cookieBanner"', 'cookie banner'),
    (r'style\.css\?v=11', 'style.css v11'),
    (r'products-data\.js\?v=54', 'products-data.js v54'),
    (r'main\.js\?v=10', 'main.js v10'),
    (r"gtag\('config',\s*'G-94KWTC5HK4'\)", 'GA4'),
    (r'rel="canonical"', 'canonical'),
]

FORBIDDEN = [
    (r'IP66 as standard', 'claim IP66 standard'),
    (r'IP67 variants', 'claim IP67 variants'),
    (r'IP65–IP69K', 'claim IP69K'),
    (r'CE/RoHS/UL certifications', 'claim UL certification'),
    (r'Meanwell drivers', 'claim Meanwell drivers'),
    (r'Minglu Lighting[^.]{0,120}5-year warranty', 'claim 5-year Minglu warranty'),
]

for f in files:
    s = open(f, encoding='utf-8').read()
    name = os.path.basename(f)
    for pat, label in REQUIRED:
        if len(re.findall(pat, s)) != 1:
            errors.append('%s: %s 应恰好 1 次' % (name, label))
    for pat, label in FORBIDDEN:
        if re.search(pat, s, re.I):
            errors.append('%s: 残留 %s' % (name, label))
    for tag in ('<style>', '</style>', '<body>', '</body>', '</html>'):
        if s.count(tag) != 1:
            errors.append('%s: %s 数量 %d' % (name, tag, s.count(tag)))
    h1 = len(re.findall(r'<h1\b', s))
    if h1 != 1:
        errors.append('%s: H1 数量 %d' % (name, h1))
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            json.loads(m.group(1))
        except Exception as e:
            errors.append('%s: JSON-LD 错误 %s' % (name, str(e)[:60]))
    parts = [re.search(p, s, re.S).group(0) for p, _ in REQUIRED[:2]]
    parts.append(re.search(r'<style>.*?</style>', s, re.S).group(0))
    parts.append(re.search(r'<a href="https://wa\.me/8618098910947"[^>]*class="whatsapp-float".*?</a>', s, re.S).group(0))
    sig = hashlib.md5('\n'.join(parts).encode()).hexdigest()[:10]
    sigs.setdefault(sig, []).append(name)
    # 正文对比 HEAD（仅允许规格修正引起的少量词数变化）
    head = subprocess.run(['git', 'show', 'HEAD:' + f.replace('\\', '/')],
                          capture_output=True, text=True, encoding='utf-8', errors='ignore').stdout
    def wordcount(html):
        txt = re.sub(r'<script.*?</script>|<style.*?</style>', '', html, flags=re.S)
        txt = re.sub(r'<[^>]+>', ' ', txt)
        return len(txt.split())
    delta = abs(wordcount(s) - wordcount(head))
    if delta > 60:
        errors.append('%s: 正文字数较 HEAD 变化 %d' % (name, delta))

if len(sigs) != 1:
    errors.append('模板指纹不一致: ' + str({k: len(v) for k, v in sigs.items()}))

print('博客数:', len(files), '模板指纹:', list(sigs.keys()))
if errors:
    print('FAIL (%d):' % len(errors))
    for e in errors[:60]:
        print(' ', e)
    sys.exit(1)
print('PASS: 31 篇模板统一、结构完整、无规格冲突、正文未丢失')
