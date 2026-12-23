# -*- coding: utf-8 -*-
"""P3 cleanup: llms.txt, heading hierarchy, contact title-content match, duplicate font link."""
import glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def site_files():
    files = sorted(glob.glob(os.path.join(ROOT, "*.html")))
    for sub in ("blog", "category", "product", "lp"):
        files.extend(sorted(glob.glob(os.path.join(ROOT, sub, "*.html"))))
    return files

def read(p):
    with open(p, "r", encoding="utf-8", newline="") as f:
        return f.read()

def write(p, s):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)

# 1. llms.txt (verified facts only)
LLMS = """# Minglu Lighting

> Minglu Lighting is a B2B manufacturer of commercial solar and LED outdoor lighting, registered in Shenzhen and operating a factory in Zhongshan, Guangdong, China. The catalog covers 96 product models across 12 categories, with CE, RoHS and ISO 9001 certifications and OEM/ODM support.

## Main pages
- [Home](https://minglulighting.com/)
- [All Products](https://minglulighting.com/products.html)
- [About Us](https://minglulighting.com/about.html)
- [Projects](https://minglulighting.com/projects.html)
- [FAQ](https://minglulighting.com/faq.html)
- [Contact and Quote](https://minglulighting.com/contact.html)

## Product categories
- [Solar Street Light](https://minglulighting.com/category/solar-street-light.html)
- [Solar Yard Light](https://minglulighting.com/category/solar-yard-light.html)
- [Solar Garden/Lawn Lights](https://minglulighting.com/category/solar-garden-light.html)
- [Solar Pillar Light](https://minglulighting.com/category/solar-pillar-light.html)
- [Solar Wall Light](https://minglulighting.com/category/solar-wall-light.html)
- [Solar Strip Light](https://minglulighting.com/category/solar-strip-light.html)
- [Solar Table & Chair](https://minglulighting.com/category/solar-table-chair.html)
- [Solar Flood Light](https://minglulighting.com/category/solar-flood-light.html)
- [Solar Light Tower](https://minglulighting.com/category/solar-light-tower.html)
- [LED Street Light](https://minglulighting.com/category/led-street-light.html)
- [LED Flood Light](https://minglulighting.com/category/led-flood-light.html)
- [LED High Bay Light](https://minglulighting.com/category/led-high-bay-light.html)

## Technical guides
- [Solar Street Light Installation Guide](https://minglulighting.com/blog/solar-street-light-installation-guide.html)
- [Solar Pathway and Garden Light Spacing Guide](https://minglulighting.com/blog/solar-garden-light-spacing-guide-2026.html)
- [How Many High Bay Lights Do I Need?](https://minglulighting.com/blog/led-high-bay-light-spacing-guide-2026.html)
- [LED Street Light Wattage Guide](https://minglulighting.com/blog/led-street-light-wattage-guide.html)
- [Solar vs Grid Street Light 5-Year TCO](https://minglulighting.com/blog/solar-vs-grid-street-light-5-year-tco.html)

## Contact
- WhatsApp: +86 180 9891 0947
- Email: minglulighting@gmail.com
- Factory: No.12, Xichong East Road, Henglan Town, Zhongshan City, Guangdong, China
"""
write(os.path.join(ROOT, "llms.txt"), LLMS)
print("created llms.txt")

# 2. Remove duplicate Google Fonts stylesheet on homepage
idx = os.path.join(ROOT, "index.html")
s = read(idx)
font = '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">'
if font in s:
    first = s.find(font)
    second = s.find(font, first + len(font))
    if second != -1:
        s = s[:second] + s[second + len(font):]
        # collapse resulting blank line if doubled
        s = s.replace("\n\n\n", "\n\n")
        write(idx, s)
        print("removed duplicate font link in index.html")

# 3. contact.html title words in visible body
p = os.path.join(ROOT, "contact.html")
s = read(p)
old = "<h1>Contact Us</h1>"
new = "<h1>Contact Minglu Lighting for a Quote</h1>"
assert old in s
s = s.replace(old, new, 1)
old2 = "<p>Get in touch for product inquiries, wholesale quotes, and partnership opportunities.</p>"
new2 = "<p>Contact Minglu Lighting for product inquiries, wholesale quotes, and partnership opportunities. Share your wattage, pole height and quantity for a same-business-day response.</p>"
assert old2 in s
s = s.replace(old2, new2, 1)
write(p, s)
print("updated contact.html hero")

# 4. Add visually hidden H2 before category grids (H1 -> H3 skip fix)
H2 = '<h2 style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;">Product List</h2>'
cat_patched = 0
for p in sorted(glob.glob(os.path.join(ROOT, "category", "*.html"))):
    s = read(p)
    if 'id="category-grid"' in s or 'class="category-grid"' in s:
        pat = re.compile(r'([ \t]*)(<div class="category-grid")', re.I)
        m = pat.search(s)
        if m:
            nl = "\r\n" if "\r\n" in s else "\n"
            insert = m.group(1) + H2.replace("\n", nl) + nl
            s = s[:m.start()] + insert + s[m.start():]
            write(p, s)
            cat_patched += 1
print("added semantic H2 to", cat_patched, "category pages")

# 5. Footer column H4 -> H3 (H2 -> H4 skip fix)
footer_patched = 0
for p in site_files():
    s = read(p)
    new = s
    for label in ("Products", "Company", "Contact"):
        new = new.replace("<h4>%s</h4>" % label, "<h3>%s</h3>" % label)
    if new != s:
        write(p, new)
        footer_patched += 1
print("normalized footer H4->H3 on", footer_patched, "pages")
