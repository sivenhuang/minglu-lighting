# -*- coding: utf-8 -*-
"""Server-side prerender static product/category links into products.html and index.html.

Data authority: assets/js/products-data.js (read via Node vm).
Static HTML gives crawlers 96 product links + 12 category links without JS,
while main.js still enhances filtering on load.
"""
import html, json, os, re, subprocess
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_JS = os.path.join(ROOT, "assets", "js", "products-data.js")

NODE_CODE = r"""
const fs=require('fs'), vm=require('vm');
const src=fs.readFileSync(process.argv[1],'utf8');
const ctx={};
vm.runInNewContext(src+'\n;this.__out={CATEGORIES,PRODUCTS};',ctx);
process.stdout.write(JSON.stringify(ctx.__out));
"""

def load_data():
    res = subprocess.run(["node", "-e", NODE_CODE, DATA_JS], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

def img_size(src):
    clean = src.split("?", 1)[0]
    p = os.path.join(ROOT, clean.lstrip("/"))
    if not os.path.isfile(p):
        return ""
    try:
        with Image.open(p) as im:
            return ' width="%d" height="%d"' % im.size
    except Exception:
        return ""

def esc(s):
    return html.escape(str(s or ""), quote=True)

def patch_container(text, element_id, inner):
    pat = re.compile(r'(<[a-zA-Z0-9]+\b[^>]*\bid=["\']' + re.escape(element_id) + r'["\'][^>]*>)(.*?)(</[a-zA-Z0-9]+>)', re.S | re.I)
    m = pat.search(text)
    if not m:
        raise RuntimeError("container not found: " + element_id)
    return text[:m.start()] + m.group(1) + inner + m.group(3) + text[m.end():]

def main():
    data = load_data()
    cats = data["CATEGORIES"]
    prods = data["PRODUCTS"]
    print("products:", len(prods), "categories:", len(cats))

    # 1. products.html
    p = os.path.join(ROOT, "products.html")
    with open(p, "r", encoding="utf-8", newline="") as f:
        s = f.read()

    buttons = '<button class="filter-btn active" data-category="all">All Products</button>' + "".join(
        '<button class="filter-btn" data-category="%s">%s</button>' % (esc(c["slug"]), esc(c["name"]))
        for c in cats
    )
    s = patch_container(s, "filterBar", buttons)

    cards = []
    for pr in prods:
        href = "product/%s.html" % esc(pr["id"])
        image = pr.get("image") or "assets/images/placeholder.svg"
        dims = img_size(image)
        alt = esc(pr.get("name") or pr.get("shortName") or "Minglu Lighting product")
        badge = esc(pr.get("category") or "")
        overlay = ('<div class="product-card-overlay"><p>%s</p></div>' % esc(pr["description"])) if pr.get("description") else ""
        cards.append(
            '<div class="product-card fade-in-up">'
            '<a href="%s" class="product-card-img" target="_blank">'
            '<img src="%s" alt="%s" loading="lazy"%s onerror="this.onerror=null;this.src=\'assets/images/placeholder.svg\'">'
            '<div class="product-card-badge">%s</div>%s</a>'
            '<div class="product-card-body"><h3><a href="%s" class="product-card-title" target="_blank">%s</a></h3></div>'
            '</div>' % (href, esc(image), alt, dims, badge, overlay, href, esc(pr.get("shortName") or pr.get("name") or ""))
        )
    s = patch_container(s, "productsGrid", "".join(cards))

    cat_links = "".join('<a href="category/%s.html">%s</a>' % (esc(c["slug"]), esc(c["name"])) for c in cats)
    s = patch_container(s, "footerProductLinks", cat_links)
    s = patch_container(s, "productsDropdown", cat_links)

    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)
    print("patched products.html with", len(cards), "static product cards and", len(cats), "category links")

    # 2. index.html category grid
    idx = os.path.join(ROOT, "index.html")
    with open(idx, "r", encoding="utf-8", newline="") as f:
        h = f.read()
    if 'id="categoriesGrid"' in h:
        ccards = []
        for c in cats:
            pr = next((x for x in prods if x.get("categorySlug") == c["slug"] and x.get("image") and "placeholder" not in x["image"]), None)
            if not pr:
                pr = next((x for x in prods if x.get("categorySlug") == c["slug"]), None)
            img = pr.get("image") if pr else ""
            dims = img_size(img) if img else ""
            img_tag = ('<img src="%s" alt="%s" loading="lazy"%s onerror="this.parentElement.innerHTML=\'<div class=\\\'category-icon\\\'>&#128161;</div>\'">' % (esc(img), esc(c["name"]), dims)) if img else '<div class="category-icon">&#128161;</div>'
            ccards.append(
                '<a href="category/%s.html" class="category-card"><div class="category-img">%s</div>'
                '<div class="category-title-bar"><h3>%s</h3></div></a>' % (esc(c["slug"]), img_tag, esc(c["name"]))
            )
        h = patch_container(h, "categoriesGrid", "".join(ccards))
        with open(idx, "w", encoding="utf-8", newline="") as f:
            f.write(h)
        print("patched index.html with", len(ccards), "static category cards")

if __name__ == "__main__":
    main()
