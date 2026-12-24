#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一 31 篇博客的页头、Critical CSS、页脚、WhatsApp 浮窗与脚本引用，
并修正与产品目录不符的品牌规格声明。

基准：blog/all-in-one-vs-split-solar-street-light-2026.html（与首页模板一致）
用法：python marketing/blog_template_unify.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

BASE = 'blog/all-in-one-vs-split-solar-street-light-2026.html'
base = open(BASE, encoding='utf-8', newline='').read()


def grab(s, pattern, name):
    m = re.search(pattern, s, re.S)
    if not m:
        raise SystemExit('基准模板缺少 ' + name)
    return m.group(0).replace('\r\n', '\n')


CRITICAL_STYLE = grab(base, r'<style>.*?</style>', 'Critical CSS')
STYLE_LINK = '    <link rel="stylesheet" href="../assets/css/style.css?v=10">'
HEADER = grab(base, r'<header class="header".*?</header>', 'header')
FOOTER = grab(base, r'<footer class="footer">.*?</footer>', 'footer')

WA_PATH = ('M17.47 14.64c-.27-.13-1.62-.8-1.87-.89-.25-.09-.43-.13-.62.13-'
           '.19.27-.75.89-.92 1.07-.17.18-.34.2-.62.07-.27-.13-1.15-.42-2.19-1.35-'
           '.81-.73-1.36-1.63-1.52-1.9-.17-.27 0-.42.13-.55.13-.13.27-.34.41-.52.'
           '13-.17.17-.27.27-.47.09-.2.04-.37 0-.5-.04-.13-.62-1.5-.85-2.06-.22-.54-'
           '.45-.47-.62-.48h-.52c-.17 0-.47.07-.7.37-.24.3-.92.9-.92 2.2s.94 2.56 '
           '1.07 2.73c.13.17 1.88 2.87 4.57 3.88.64.27 1.13.43 1.52.55.64.2 1.22.17 '
           '1.68.1.52-.08 1.62-.66 1.85-1.3.23-.63.23-1.17.16-1.3-.07-.13-.25-.2-'
           '.52-.33zM12.02 21.47c-1.14 0-2.27-.17-3.34-.5l-.24-.09-2.49.65.67-2.43-'
           '.16-.25A9.18 9.18 0 012.7 12.02C2.7 6.98 6.83 3 12.02 3c2.42 0 4.7.94 '
           '6.4 2.64a8.98 8.98 0 012.6 6.38c0 5.2-4.13 9.45-9 9.45z')
WHATSAPP = (
    '<a href="https://wa.me/8618098910947" rel="nofollow noopener" '
    'class="whatsapp-float" target="_blank" id="whatsappFloat" '
    'aria-label="Chat with Minglu Lighting on WhatsApp">'
    '<svg viewBox="0 0 24 24" fill="currentColor"><path d="' + WA_PATH + '"/></svg>'
    '<span>Chat Now</span></a>'
)
TAIL = grab(base, r'<a href="https://wa\.me/8618098910947"[^>]*class="whatsapp-float".*?</html>', 'tail')
TAIL = re.sub(r'<a href="https://wa\.me/8618098910947"[^>]*class="whatsapp-float"[^>]*>.*?</a>',
              WHATSAPP, TAIL, count=1, flags=re.S)

# 博客正文与产品目录规格不符的品牌声明（按权威产品页数据修正）
SPEC_FIXES = {
    'solar-street-light-ip-ik-rating-guide-2026.html': [
        ('A higher second digit directly protects the most expensive component. This is why Minglu Lighting specifies <strong>IP66 as standard</strong> on its all in one and split type solar street lights, rather than the IP65 that passes a basic outdoor test. For projects in tropical or coastal zones, IP67 variants are available on request.',
         'A higher second digit directly protects the most expensive component. Minglu Lighting specifies <strong>IP65</strong> on its all-in-one and split-type solar street lights, rated for dust-tight, water-jet resistant outdoor operation. For coastal or flood-prone sites, specify sealed connectors and elevated mounting, or ask our team about project-specific enclosure options.'),
    ],
    'led-high-bay-light-buying-guide-2026.html': [
        ('Minglu Lighting supplies commercial-grade UFO, linear, and modular LED high bays with branded drivers, IP65–IP69K ratings, CE/RoHS/UL certifications, and a 5-year warranty',
         'Minglu Lighting supplies commercial-grade UFO, linear, and modular LED high bays with IP65 housings, CE/RoHS/ISO 9001 compliance, and a 3-year warranty'),
    ],
    'ufo-vs-linear-led-high-bay-light-2026.html': [
        ('Minglu Lighting stocks both forms with Meanwell drivers, IP65 construction, a 5-year warranty, and sensor-ready sockets.',
         'Minglu Lighting stocks both forms with IP65 housings, a 3-year warranty, and sensor-ready sockets.'),
    ],
    'led-street-light-buying-guide-2026.html': [
        ('Minglu Lighting supplies commercial LED street lights across these exact specifications and provides photometric layouts and a full quote within 24 hours.',
         'Minglu Lighting supplies commercial LED street lights with documented lumen output, IP65 housings, and ISO 9001 quality control, and provides photometric layouts and a full quote within 24 hours.'),
        ('A 5-year warranty backed by an ISO 9001 factory',
         'A documented 3-year warranty backed by an ISO 9001 factory'),
    ],
}


def unify(path):
    orig = open(path, encoding='utf-8', newline='').read()
    s = orig.replace('\r\n', '\n')

    # 1) Critical CSS + stylesheet link
    s, n = re.subn(r'<style>.*?</style>\s*(?:<link rel="stylesheet" href="\.\./assets/css/style\.css\?v=\d+">)?',
                   CRITICAL_STYLE + '\n' + STYLE_LINK, s, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError(path + ': Critical CSS 未命中')

    # 2) header
    s, n = re.subn(r'<header class="header".*?</header>', HEADER, s, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError(path + ': header 未命中')

    # 3) footer + whatsapp float + tail
    tail_m = re.search(r'<a href="https://wa\.me/8618098910947"[^>]*class="whatsapp-float".*?</html>'
                       r'|<script src="\.\./assets/js/products-data\.js.*?</html>', s, re.S)
    if not tail_m:
        raise RuntimeError(path + ': tail 未命中')
    s = s[:tail_m.start()].rstrip('\n') + '\n\n' + TAIL
    s, n = re.subn(r'<footer class="footer">.*?</footer>', FOOTER, s, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError(path + ': footer 未命中')

    # 4) spec fixes in body
    name = os.path.basename(path)
    for old, new in SPEC_FIXES.get(name, []):
        c = s.count(old)
        if c == 0 and new in s:
            continue  # 已修复，保持幂等
        if c != 1:
            raise RuntimeError('%s: 规格修正命中 %d 次: %s' % (name, c, old[:60]))
        s = s.replace(old, new)

    if s != orig:
        open(path, 'w', encoding='utf-8', newline='').write(s)
        return True
    return False


def main():
    files = sorted(glob.glob('blog/*.html'))
    changed = []
    for f in files:
        if unify(f):
            changed.append(os.path.basename(f))
    print('博客总数:', len(files), '改动:', len(changed))
    for x in changed:
        print(' ', x)
    return 0


if __name__ == '__main__':
    sys.exit(main())
