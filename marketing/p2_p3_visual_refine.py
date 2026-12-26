"""P2/P3 visual refinement for minglulighting.com (idempotent).

P2:
  - Mobile header Quick Quote stays on one line.
  - Home hero headline fits two lines at desktop widths, with a single green
    accent word instead of a green+yellow gradient across two words.
  - On narrow viewports hero copy (H1 + subtitle + dual CTA) comes before the
    carousel so the first screen shows the message.

P3:
  - Product detail first screen trims the 7-8 generic green-check bullets to
    the 4 core highlights and adds a 4-cell key-spec strip read from the real
    specification table of the same page.
  - Home category cards no longer duplicate any featured-product image.
"""
import glob
import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

BEGIN = '/* === P2/P3 Visual Refinement === */'
END = '/* === /P2/P3 Visual Refinement === */'

CSS_BLOCK = """/* === P2/P3 Visual Refinement === */
/* P2: header CTA never wraps */
.btn-quote { white-space: nowrap; }
@media (max-width: 600px) {
    .header-actions .btn-quote { padding: 8px 14px; font-size: .8rem; }
}

/* P2: home hero headline — two lines, restrained single accent */
.hero h1 { font-size: clamp(2rem, 3.4vw, 2.75rem); line-height: 1.16; letter-spacing: -1px; }
.hero h1 .highlight {
    background: none;
    -webkit-text-fill-color: var(--green-400);
    color: var(--green-400);
}
@media (max-width: 600px) {
    .hero h1, .hero-text h1 { font-size: 1.75rem; line-height: 1.18; }
    .hero-buttons { flex-wrap: nowrap; gap: 10px; }
    .hero .btn-primary, .hero .btn-outline {
        padding: 10px 14px; font-size: .78rem; gap: 6px; white-space: nowrap;
    }
    .hero .btn-primary svg, .hero .btn-outline svg { width: 16px; height: 16px; }
}

/* P2: hero copy before image on tablet/mobile */
@media (max-width: 900px) {
    .hero { padding: 96px 0 24px; }
    .hero-content { gap: 28px; }
    .hero-text { order: 0; }
    .hero-visual { order: 1; }
}
@media (max-width: 600px) {
    .hero { padding: 96px 0 12px !important; }
    .hero-content { gap: 12px !important; }
}

/* P3: compact quick-spec strip on product detail first screen */
.product-detail-features-wrapper .product-detail-features { margin-bottom: 12px; }
.quick-specs {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px;
    margin-bottom: 22px;
}
.quick-spec-item {
    background: var(--gray-50); border: 1px solid var(--gray-200);
    border-radius: var(--radius-sm); padding: 10px 6px; text-align: center;
}
.quick-spec-label {
    display: block; font-size: .7rem; color: var(--gray-500);
    margin-bottom: 4px; letter-spacing: .02em; text-transform: uppercase;
}
.quick-spec-value {
    display: block; font-size: .82rem; color: var(--gray-900);
    font-weight: 700; line-height: 1.3; word-break: break-word;
}
@media (max-width: 600px) {
    .quick-specs { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
/* === /P2/P3 Visual Refinement === */"""

OLD_H1 = ('<h1>\n'
          '                    Premium<br>\n'
          '                    <span class="highlight">Solar Outdoor</span><br>\n'
          '                    Lighting Solutions\n'
          '                </h1>')
NEW_H1 = ('<h1>\n'
          '                    Premium <span class="highlight">Solar</span> Outdoor<br>\n'
          '                    Lighting Solutions\n'
          '                </h1>')

# Home category card images that also appear as featured-product images.
# Targets match main.js getCategoryImage() (first non-featured product per category).
CATEGORY_SWAPS = {
    'assets/images/all-products/20240426160725444.webp': 'assets/images/all-products/1761376068840605917318418432.webp',
    'assets/images/all-products/20220307084559580.webp': 'assets/images/all-products/1761376068840605917318418432.webp',
    'assets/images/all-products/20210710105920584.webp': 'assets/images/all-products/20230911154934211.webp',
    'assets/images/products/SG-6/1.webp': 'assets/images/all-products/20230911154934211.webp',
    'assets/images/products/Tower/lb/5.webp': 'assets/images/products/Tower/lb/2.webp',
}

OLD_CAT_FN = """    // Find a representative product image for each category
    function getCategoryImage(slug) {
        const product = PRODUCTS.find(p => p.categorySlug === slug && p.image && !p.image.includes('placeholder'));
        if (product) return product.image;
        // Fallback: any product with that category
        const anyProduct = PRODUCTS.find(p => p.categorySlug === slug);
        return anyProduct ? anyProduct.image : '';
    }"""

NEW_CAT_FN = """    // Find a representative product image for each category, avoiding featured-product images
    function normImg(s) {
        try { return decodeURIComponent(s).replace(/^\\.\\//, ''); } catch (e) { return s; }
    }
    const featuredImages = new Set(
        PRODUCTS.filter(p => p.featured && p.image).map(p => normImg(p.image))
    );
    function getCategoryImage(slug) {
        const list = PRODUCTS.filter(p => p.categorySlug === slug && p.image && !p.image.includes('placeholder'));
        const product = list.find(p => !featuredImages.has(normImg(p.image))) || list[0];
        if (product) return product.image;
        const anyProduct = PRODUCTS.find(p => p.categorySlug === slug);
        return anyProduct ? anyProduct.image : '';
    }"""

SPEC_FIELDS = [('Power', 'Power'), ('Waterproof', 'IP Rating'),
               ('Efficacy', 'Efficacy'), ('Warranty', 'Warranty')]


def read_file(path):
    raw = open(path, 'rb').read().decode('utf-8')
    nl = '\r\n' if raw.count('\r\n') > raw.count('\n') / 2 else '\n'
    return raw.replace('\r\n', '\n'), nl, raw


def write_file(path, s, nl, raw):
    out = s.replace('\n', nl)
    if out != raw:
        open(path, 'w', encoding='utf-8', newline='').write(out)
        return True
    return False


def patch_css():
    path = 'assets/css/style.css'
    orig, nl, raw = read_file(path)
    s = orig
    if BEGIN in s:
        s = re.sub(re.escape(BEGIN) + r'.*?' + re.escape(END), CSS_BLOCK, s, count=1, flags=re.S)
    else:
        s = s.rstrip('\n') + '\n\n' + CSS_BLOCK + '\n'
    return write_file(path, s, nl, raw)


def patch_home():
    path = 'index.html'
    orig, nl, raw = read_file(path)
    s = orig
    if OLD_H1 in s:
        s = s.replace(OLD_H1, NEW_H1, 1)
    elif NEW_H1 not in s:
        raise RuntimeError('index.html: hero H1 未命中')
    for old, new in CATEGORY_SWAPS.items():
        if old in s:
            if not os.path.isfile(new):
                raise RuntimeError('missing target image: ' + new)
            s = s.replace(old, new)
    return write_file(path, s, nl, raw)


def patch_main_js():
    path = 'assets/js/main.js'
    orig, nl, raw = read_file(path)
    s = orig
    if NEW_CAT_FN in s:
        return False
    if OLD_CAT_FN not in s:
        raise RuntimeError('main.js: getCategoryImage 未命中')
    s = s.replace(OLD_CAT_FN, NEW_CAT_FN, 1)
    return write_file(path, s, nl, raw)


def spec_value(spec_body, key):
    m = re.search(r'<tr><td>' + re.escape(key) + r'</td><td>(.*?)</td></tr>', spec_body, re.S)
    if not m:
        return None
    v = re.sub(r'<br\s*/?>', ' / ', m.group(1), flags=re.I)
    v = re.sub(r'<[^>]+>', ' ', v)
    v = html.unescape(v).replace('|', '/')
    v = re.sub(r'\s*/\s*(?=/)', '', v)
    return re.sub(r'\s+', ' ', v).strip(' /')


def patch_product(path):
    orig, nl, raw = read_file(path)
    s = orig
    if 'class="quick-specs"' in s:
        return False
    fm = re.search(r'<ul class="product-detail-features">(.*?)</ul>', s, re.S)
    tm = re.search(r'<table class="spec-table">(.*?)</table>', s, re.S)
    if not fm or not tm:
        raise RuntimeError(path + ': features 或规格表未命中')
    items = re.findall(r'<li>(.*?)</li>', fm.group(1), re.S)
    if len(items) < 4:
        raise RuntimeError(path + ': 卖点不足 4 条')
    kept = ''.join('                <li>%s</li>\n' % x.strip() for x in items[:4])
    s = s[:fm.start()] + '<ul class="product-detail-features">\n' + kept + '                    </ul>' + s[fm.end():]
    cells = []
    for key, label in SPEC_FIELDS:
        val = spec_value(tm.group(1), key)
        if not val:
            raise RuntimeError(path + ': 缺少规格 ' + key)
        cells.append('                    <div class="quick-spec-item"><span class="quick-spec-label">%s</span>'
                     '<strong class="quick-spec-value">%s</strong></div>' % (label, html.escape(val)))
    strip = '\n                <div class="quick-specs" aria-label="Key specifications">\n' + '\n'.join(cells) + '\n                </div>'
    s = s.replace('</ul>\n                </div>\n\n                <!-- CTA Buttons -->',
                  '</ul>' + strip + '\n                </div>\n\n                <!-- CTA Buttons -->', 1)
    if 'class="quick-specs"' not in s:
        raise RuntimeError(path + ': 参数速览卡插入点未命中')
    return write_file(path, s, nl, raw)


def main():
    changed = []
    if patch_css():
        changed.append('assets/css/style.css')
    if patch_home():
        changed.append('index.html')
    if patch_main_js():
        changed.append('assets/js/main.js')
    for path in sorted(glob.glob('product/*.html')):
        if patch_product(path):
            changed.append(path)
    print('changed:', len(changed), 'files:', ', '.join(changed[:6]))


if __name__ == '__main__':
    main()
