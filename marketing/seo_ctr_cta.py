#!/usr/bin/env python3
"""Improve CTR and lead flow on high-impression pages.

1. Rewrite title/meta description and synced OG/Twitter fields.
2. Add related product links and WhatsApp CTA inside six blog articles.
3. Strengthen the two street-light category hero sections.

Usage:
  python marketing/seo_ctr_cta.py            # dry run
  python marketing/seo_ctr_cta.py --apply    # write back
"""
import os
import re
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
WA = 'https://wa.me/8618098910947'

META = {
    'blog/solar-street-light-installation-guide.html': (
        'How to Install Solar Street Lights: Steps | Minglu',
        'Foundation, anchor bolts, panel orientation, wiring and testing for commercial solar street light installation. Avoid common site mistakes.'
    ),
    'blog/solar-vs-grid-street-light-5-year-tco.html': (
        'Solar vs Grid Street Lights: 5-Year Cost | Minglu',
        'Compare 5-year costs for solar and grid street lights, including equipment, installation, energy, maintenance and project payback.'
    ),
    'blog/led-street-light-wattage-guide.html': (
        'How Many Watts Does a Street Light Need? | Minglu',
        'Choose LED street light watts by road type, pole height and lumens. Includes HPS replacement chart and spacing rules for B2B projects.'
    ),
    'blog/top-solar-street-light-manufacturers-china-2026.html': (
        'Top Solar Street Light Manufacturers China 2026',
        'Compare Chinese solar street light manufacturers by certifications, export experience, product range, customization and project support.'
    ),
    'blog/led-street-light-buying-guide-2026.html': (
        'Commercial LED Street Light Buying Guide 2026',
        'Spec commercial LED street lights by lumens, wattage, CCT, IP/IK rating, drivers and smart controls. Includes a B2B specification checklist.'
    ),
    'blog/led-vs-solar-street-light-comparison.html': (
        'LED vs Solar Street Lights: Cost and Power | Minglu',
        'Compare LED and solar street lights for municipal projects, including upfront cost, installation, energy use, maintenance and lifespan.'
    ),
    'category/solar-street-light.html': (
        'Commercial Solar Street Lights 30W-300W | Minglu',
        'All-in-one and split solar street lights from 30W to 300W. IP65 LED fixtures, LiFePO4 batteries and MPPT control for roads and municipal projects.'
    ),
    'category/led-street-light.html': (
        'Commercial LED Street Lights 50W-300W | Minglu',
        'LED street lights for urban roads and highways with high-efficiency SMD LEDs, modular optics, IP65 protection and 50W-300W options.'
    ),
}

BLOG_LINKS = {
    'blog/solar-street-light-installation-guide.html': (
        'Planning a commercial installation? Review our <strong>solar street light range</strong> before setting pole height, battery autonomy and foundation details.',
        [('../category/solar-street-light.html', 'Solar street lights'),
         ('../product/p2.html', 'TR248 all-in-one model'),
         ('../contact.html?product=TR248%20All%20in%20one%20solar%20street%20light', 'Request a quote')]
    ),
    'blog/solar-vs-grid-street-light-5-year-tco.html': (
        'Still comparing power options? Review <strong>solar and LED street light ranges</strong> or send us your road layout for a cost comparison.',
        [('../category/solar-street-light.html', 'Solar street lights'),
         ('../category/led-street-light.html', 'LED street lights'),
         ('../contact.html?product=Street%20Light%20TCO%20Review', 'Request a TCO review')]
    ),
    'blog/led-street-light-wattage-guide.html': (
        'Need a wattage recommendation for a tender? Compare <strong>commercial LED street lights</strong> or ask our team to check your pole spacing.',
        [('../category/led-street-light.html', 'LED street lights'),
         ('../product/p105.html', 'Modular LED street light'),
         ('../contact.html?product=LED%20Street%20Light%20Wattage%20Review', 'Request a review')]
    ),
    'blog/top-solar-street-light-manufacturers-china-2026.html': (
        'Evaluating suppliers? Compare <strong>all-in-one solar street lights</strong>, export documentation and project support before you shortlist.',
        [('../category/solar-street-light.html', 'Solar street lights'),
         ('../product/p2.html', 'TR248 all-in-one model'),
         ('../about.html', 'About Minglu Lighting')]
    ),
    'blog/led-street-light-buying-guide-2026.html': (
        'Preparing a specification? Review <strong>commercial LED street light options</strong> and send your lumens, CCT and IP/IK requirements to our team.',
        [('../category/led-street-light.html', 'LED street lights'),
         ('../product/p105.html', 'Modular LED street light'),
         ('../contact.html?product=LED%20Street%20Light%20Specification', 'Request a specification')]
    ),
    'blog/led-vs-solar-street-light-comparison.html': (
        'Choosing between grid and solar? Compare both <strong>street light categories</strong> and ask for a recommendation based on your site conditions.',
        [('../category/solar-street-light.html', 'Solar street lights'),
         ('../category/led-street-light.html', 'LED street lights'),
         ('../contact.html?product=Street%20Light%20Selection', 'Ask our team')]
    ),
}

CATEGORY_HERO = {
    'category/solar-street-light.html': (
        'Compare all-in-one and split solar street lights for roads, parking lots and municipal projects. Options cover 30W to 300W, IP65 housings, LiFePO4 batteries and MPPT control. Send your pole layout for a practical recommendation.',
        'Solar Street Light Project Review'
    ),
    'category/led-street-light.html': (
        'Compare commercial LED street lights for urban roads, highways and parking areas. High-efficiency SMD LEDs, modular optics and IP65 housings cover 50W to 300W projects. Send your road width and pole spacing for a fixture recommendation.',
        'LED Street Light Project Review'
    ),
}


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return f.read()


def write(path, text):
    with open(os.path.join(ROOT, path), 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def sub_once(pattern, repl, s, flags=0):
    new, n = re.subn(pattern, repl, s, count=1, flags=flags)
    if n != 1:
        raise ValueError('pattern not found: %s' % pattern[:70])
    return new


def apply_meta(s, title, desc):
    s = sub_once(r'<title>.*?</title>', '<title>%s</title>' % title, s, re.S)
    for pat in [
        r'(<meta name="description" content=")[^"]*(")',
        r'(<meta property="og:description" content=")[^"]*(")',
        r'(<meta name="twitter:description" content=")[^"]*(")',
    ]:
        s = sub_once(pat, lambda m: m.group(1) + desc + m.group(2), s)
    for pat in [
        r'(<meta property="og:title" content=")[^"]*(")',
        r'(<meta name="twitter:title" content=")[^"]*(")',
    ]:
        s = sub_once(pat, lambda m: m.group(1) + title + m.group(2), s)
    return s


def link_block(intro, links):
    parts = []
    for href, text in links:
        parts.append('<a href="%s" style="color:#4ade80;text-decoration:none;">%s</a>' % (href, text))
    wa_text = quote('Hi Minglu Lighting, I need help choosing a street light for my project.')
    parts.append('<a href="%s?text=%s" rel="nofollow noopener" target="_blank" style="color:#25D366;text-decoration:none;">Chat on WhatsApp</a>' % (WA, wa_text))
    return (
        '        <div class="blog-article-cta" style="margin-top:28px;">\n'
        '            <h3>Related Products and Next Steps</h3>\n'
        '            <p>%s</p>\n'
        '            <p style="margin-top:12px;">%s</p>\n'
        '        </div>\n\n'
    ) % (intro, ' &nbsp;|&nbsp; '.join(parts))


def apply_blog_links(path, s):
    intro, links = BLOG_LINKS[path]
    block = link_block(intro, links)
    if 'Related Products and Next Steps' in s:
        return s
    return sub_once(r'(        <div class="blog-article-cta">)', block + r'\1', s)


def apply_category_hero(path, s):
    copy, product = CATEGORY_HERO[path]
    s = sub_once(r'(<section class="page-hero">\s*<div class="container">\s*<h1>[^<]+</h1>\s*)<p>.*?</p>',
                 lambda m: m.group(1) + '<p>%s</p>' % copy, s, re.S)
    wa_text = quote('Hi Minglu Lighting, I need a quote for %s.' % product)
    buttons = (
        '\n        <div class="cta-buttons" style="justify-content:flex-start;margin-top:18px;">\n'
        '            <a href="../contact.html?product=%s" class="btn-primary">Request a Quote</a>\n'
        '            <a href="%s?text=%s" rel="nofollow noopener" target="_blank" class="btn-outline">Chat on WhatsApp</a>\n'
        '        </div>' % (quote(product), WA, wa_text)
    )
    if 'Request a Quote</a>' in s[:s.find('</section>', s.find('<section class="page-hero">'))]:
        return s
    return sub_once(r'(<section class="page-hero">.*?</p>)(\s*</div>\s*</section>)',
                    lambda m: m.group(1) + buttons + m.group(2), s, re.S)


def main():
    changed = []
    over = []
    for path, (title, desc) in META.items():
        if len(title) > 65:
            over.append((path, 'title', len(title)))
        if len(desc) > 165:
            over.append((path, 'desc', len(desc)))
        s = read(path)
        new = apply_meta(s, title, desc)
        if path in BLOG_LINKS:
            new = apply_blog_links(path, new)
        if path in CATEGORY_HERO:
            new = apply_category_hero(path, new)
        if APPLY and new != s:
            write(path, new)
        if new != s:
            changed.append(path)
    if over:
        print('OVER LIMIT:', over)
    print('%s: %d files changed' % ('APPLIED' if APPLY else 'DRY-RUN', len(changed)))
    for p in changed:
        print(' ', p)


if __name__ == '__main__':
    main()
