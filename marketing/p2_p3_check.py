"""Self-check for P2/P3 visual refinement (runs against local files via file://)."""
import glob
import os
import re
import sys
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p2_p3_visual_refine import ROOT, CATEGORY_SWAPS, SPEC_FIELDS

os.chdir(ROOT)


def check_static():
    bad = []
    css = open('assets/css/style.css', encoding='utf-8').read()
    for token in ('/* === P2/P3 Visual Refinement === */', '.btn-quote { white-space: nowrap; }',
                  '.quick-specs {', '.hero-text { order: 0; }'):
        if token not in css:
            bad.append('CSS 缺少 ' + token)
    idx = open('index.html', encoding='utf-8').read()
    if 'Premium <span class="highlight">Solar</span> Outdoor<br>' not in idx:
        bad.append('首页 H1 未收敛为两行单关键词')
    js = open('assets/js/main.js', encoding='utf-8').read()
    if 'featuredImages' not in js or 'getCategoryImage' not in js:
        bad.append('main.js 分类选图未避开精选产品')
    D = open('assets/js/products-data.js', encoding='utf-8').read()
    objs = []
    for m in re.finditer(r'\{id:"(p\d+)"', D):
        st = m.start()
        nx = D.find('{id:"', st + 10)
        objs.append(D[st:nx if nx > 0 else len(D)])
    feat = set()
    for seg in objs:
        if 'featured:!0' in seg:
            m = re.search(r'\bimage:"([^"]*)"', seg)
            if m:
                feat.add(unquote(m.group(1)))
    cat_sec = idx[idx.rfind('Commercial Solar'):]
    cat_sec = cat_sec[:cat_sec.find('</section>')]
    cats = [unquote(x).split('?')[0] for x in re.findall(r'<img[^>]+src="([^"]+)"', cat_sec)]
    overlap = set(cats) & feat
    if overlap:
        bad.append('分类与精选仍有重复图: ' + ', '.join(sorted(overlap)))
    files = sorted(glob.glob('product/*.html'))
    for f in files:
        s = open(f, encoding='utf-8').read()
        fm = re.search(r'<ul class="product-detail-features">(.*?)</ul>', s, re.S)
        if not fm or len(re.findall(r'<li>', fm.group(1))) != 4:
            bad.append(f + ': 卖点不是 4 条')
        for cell in ('class="quick-specs"', 'Power', 'IP Rating', 'Efficacy', 'Warranty'):
            if cell not in s:
                bad.append(f + ': 缺少 ' + cell)
                break
    return bad, len(files), len(cats), len(feat)


def main():
    bad, nprod, ncat, nfeat = check_static()
    print('static: %d products, %d category images, %d featured images, issues=%d'
          % (nprod, ncat, nfeat, len(bad)))
    for x in bad[:20]:
        print('  ISSUE:', x)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
