#!/usr/bin/env python3
"""P1 SEO work: query-matched expansions and image SEO.

Targets:
  1. high bay spacing/count queries
  2. solar pathway spacing query
  3. image-intent queries for solar / grid street lighting

Usage:
  python marketing/seo_p1_content_images.py           # dry run
  python marketing/seo_p1_content_images.py --apply   # write files
"""
import json
import os
import re
import sys

BASE = 'https://minglulighting.com/'
APPLY = '--apply' in sys.argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FB = 'blog/led-high-bay-light-spacing-guide-2026.html'
GB = 'blog/solar-garden-light-spacing-guide-2026.html'
TB = 'blog/solar-vs-grid-street-light-5-year-tco.html'
SC = 'category/solar-street-light.html'

IMG_STYLE = 'width:100%;border-radius:12px;margin:24px 0;'
SOLAR_STREET_IMG = 'assets/images/all-products/20220712173533472.webp'
GRID_STREET_IMG = 'assets/images/led-street/20210601162817194.webp'
HIGH_BAY_IMG = 'assets/images/led-high-bay/20210607112803667.webp'
PATHWAY_IMG = 'assets/images/products/solar-garden-light-ls500-1.webp'


def path(rel):
    return os.path.join(ROOT, rel.replace('/', os.sep))


def read(rel):
    with open(path(rel), encoding='utf-8') as f:
        return f.read()


def write(rel, text):
    with open(path(rel), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def sub_once(text, old, new, label, problems):
    if old not in text:
        problems.append('missing anchor: ' + label)
        return text
    if text.count(old) > 1:
        problems.append('ambiguous anchor: ' + label)
        return text
    return text.replace(old, new, 1)


def sub_all(text, old, new, expected, label, problems):
    n = text.count(old)
    if n != expected:
        problems.append(f'{label}: expected {expected} occurrences, found {n}')
        return text
    return text.replace(old, new)


def faq_script(questions):
    data = {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'mainEntity': [
            {
                '@type': 'Question',
                'name': q,
                'acceptedAnswer': {'@type': 'Answer', 'text': a},
            }
            for q, a in questions
        ],
    }
    return '    <script type="application/ld+json">\n' + json.dumps(
        data, ensure_ascii=False, indent=2
    ) + '\n    </script>\n'


# ---------------------------------------------------------------- high bay
HIGH_BAY_TITLE = 'How Many High Bay Lights Do I Need? | Minglu'
HIGH_BAY_DESC = (
    'Calculate how many high bay lights a warehouse needs with the lumen method, '
    'S/MH spacing rules and a worked example for 9 m ceilings.'
)

HIGH_BAY_ANSWER = '''        <h2>How Many High Bay Lights Do I Need?</h2>
        <p><strong>Quick answer:</strong> use the lumen method. Fixtures = floor area x target lux / (delivered lumens per fixture x coefficient of utilisation x light loss factor). For a 2,400 m2 warehouse at 200 lux with 30,000 lm fixtures, CU 0.55 and LLF 0.85, the result is 31 fixtures. At a 9 m mounting height, set centres at about 9 m for 500 lux tasks and up to 13.5 m for low-activity storage.</p>
        <p>That count is a budget figure. Confirm it with a photometric layout using the IES file for the exact luminaire before you issue a tender. The sections below show the full method, the spacing table and a worked example.</p>
        <img src="../''' + HIGH_BAY_IMG + '" alt="UFO LED high bay fixture used in warehouse spacing layouts" loading="lazy" style="' + IMG_STYLE + '">\n\n'

HIGH_BAY_FAQ = [
    (
        'How many high bay lights do I need?',
        'Use the lumen method: fixtures = floor area x target lux / (delivered lumens per fixture x CU x LLF). For a 2,400 m2 warehouse at 200 lux with 30,000 lm fixtures, CU 0.55 and LLF 0.85, specify 31 fixtures, then confirm with a photometric layout.',
    ),
    (
        'What is the recommended spacing for high bay lights?',
        'Use a spacing-to-mounting-height ratio of 1.0 for 50 fc inspection areas, 1.2 for 30 fc general warehousing and up to 1.5 for 20 fc low-activity storage. At a 9 m ceiling that means 9 m, 10.8 m and 13.5 m centres respectively.',
    ),
    (
        'How do you calculate high bay lighting?',
        'Set the target illuminance, choose a luminaire with published delivered lumens, apply a coefficient of utilisation of 0.45 to 0.55 in open areas or 0.35 to 0.45 in racked aisles, and a light loss factor of 0.80 to 0.85. Divide required lumens by delivered lumens per fixture to get the count.',
    ),
]


# ---------------------------------------------------------------- pathway
PATHWAY_TITLE = 'Solar Pathway and Garden Light Spacing Guide | Minglu'
PATHWAY_DESC = (
    'How far apart should solar pathway lights be? Get spacing by fixture type, '
    'a fixture-count formula and a tender checklist for garden paths.'
)

PATHWAY_ANSWER = '''        <h2>How Far Apart Should Solar Pathway Lights Be?</h2>
        <p><strong>Quick answer:</strong> for a standard solar path light, space fixtures 3.5 to 4 m (11 to 13 ft) apart for continuous illumination along a walkway, measured per side. For pools of light, use 5 to 6 m (16 to 20 ft). Compact path lights need 2 to 2.5 m, and high-output units need 4.5 to 5 m. Always check the beam spread of the exact model you specify.</p>
        <p>The table below gives spacing by fixture type, followed by a formula for the total fixture count and the solar-specific constraints that change the answer.</p>
        <img src="../''' + PATHWAY_IMG + '" alt="Solar pathway lights spaced along a landscaped garden walkway" loading="lazy" style="' + IMG_STYLE + '">\n\n'

PATHWAY_FAQ = [
    (
        'How far apart should solar pathway lights be?',
        'For a standard solar path light, use 3.5 to 4 m (11 to 13 ft) spacing for continuous illumination, measured per side of the walkway. For pools of light, use 5 to 6 m (16 to 20 ft). Compact path lights need 2 to 2.5 m and high-output units need 4.5 to 5 m.',
    ),
    (
        'How many solar pathway lights do I need?',
        'Use: number of fixtures = (path length + one beam spread) / chosen spacing, rounded up. For a 50 m walkway with a 4 m beam spread and 4 m spacing, specify 14 fixtures per side.',
    ),
    (
        'What is the best spacing for solar garden lights?',
        'Match the pattern to the zone. Use continuous spacing on entrance walkways, tighter pools on side paths where ambient light exists, and wider pools in garden beds. Confirm against the beam angle of the exact luminaire.',
    ),
]


def edit_high_bay(problems):
    s = read(FB)
    s = sub_once(s, '<title>LED High Bay Light Spacing Guide | Minglu</title>',
                 f'<title>{HIGH_BAY_TITLE}</title>', 'FB title', problems)
    s = sub_once(s, '<meta name="description" content="LED high bay light spacing and fixture count guide for warehouses. Learn S/MH ratios, lumens, beam angles, the lumen method and a tender checklist.">',
                 f'<meta name="description" content="{HIGH_BAY_DESC}">', 'FB desc', problems)
    s = sub_all(s,
                '<meta property="og:title" content="LED High Bay Light Spacing Guide | Minglu">',
                f'<meta property="og:title" content="{HIGH_BAY_TITLE}">',
                1, 'FB og:title', problems)
    s = sub_all(s,
                '<meta name="twitter:title" content="LED High Bay Light Spacing Guide | Minglu">',
                f'<meta name="twitter:title" content="{HIGH_BAY_TITLE}">',
                1, 'FB twitter:title', problems)
    fb_social_desc = ('A practical warehouse layout guide with spacing ratios, '
                      'worked fixture counts, aisle rules and a procurement '
                      'checklist for LED high bay lighting.')
    s = sub_all(s,
                f'<meta property="og:description" content="{fb_social_desc}">',
                f'<meta property="og:description" content="{HIGH_BAY_DESC}">',
                1, 'FB og:desc', problems)
    s = sub_all(s,
                f'<meta name="twitter:description" content="{fb_social_desc}">',
                f'<meta name="twitter:description" content="{HIGH_BAY_DESC}">',
                1, 'FB twitter:desc', problems)
    s = sub_once(s,
                 '<h1>Solar Garden Light Spacing Guide: Layout and Coverage for Commercial Projects in 2026</h1>\n        <p>Practical layout rules from Minglu Lighting for commercial solar garden and pathway lighting.</p>',
                 '<h1>LED High Bay Light Spacing Guide: How Many Fixtures Do You Need?</h1>\n        <p>Spacing rules, fixture-count formulas and a worked warehouse layout from Minglu Lighting.</p>',
                 'FB hero', problems)
    s = sub_once(s, '        <h2>1. Start With the Task, Not the Wattage</h2>',
                 HIGH_BAY_ANSWER + '        <h2>1. Start With the Task, Not the Wattage</h2>',
                 'FB answer', problems)
    if 'FAQPage' not in s:
        s = sub_once(s, '</head>', faq_script(HIGH_BAY_FAQ) + '</head>',
                     'FB faq', problems)
    return s


def edit_pathway(problems):
    s = read(GB)
    old_desc = 'Solar garden light spacing and layout guide for commercial projects. Learn beam spread, continuous vs pool lighting, a worked spacing formula and a tender'
    s = sub_once(s, f'<title>Solar Garden Light Spacing Guide | Minglu</title>',
                 f'<title>{PATHWAY_TITLE}</title>', 'GB title', problems)
    s = sub_once(s, f'<meta name="description" content="{old_desc}">',
                 f'<meta name="description" content="{PATHWAY_DESC}">', 'GB desc', problems)
    s = sub_all(s,
                '<meta property="og:title" content="Solar Garden Light Spacing Guide | Minglu">',
                f'<meta property="og:title" content="{PATHWAY_TITLE}">',
                1, 'GB og:title', problems)
    s = sub_all(s,
                '<meta name="twitter:title" content="Solar Garden Light Spacing Guide | Minglu">',
                f'<meta name="twitter:title" content="{PATHWAY_TITLE}">',
                1, 'GB twitter:title', problems)
    gb_social_desc = ('A practical commercial layout guide for solar garden and '
                      'pathway lights, with spacing tables, a worked formula and '
                      'a procurement checklist.')
    s = sub_all(s, f'<meta property="og:description" content="{gb_social_desc}">',
                f'<meta property="og:description" content="{PATHWAY_DESC}">',
                1, 'GB og:desc', problems)
    s = sub_all(s, f'<meta name="twitter:description" content="{gb_social_desc}">',
                f'<meta name="twitter:description" content="{PATHWAY_DESC}">',
                1, 'GB twitter:desc', problems)
    s = sub_once(s,
                 '<h1>Solar Garden Light Spacing Guide: Layout and Coverage for Commercial Projects in 2026</h1>\n        <p>Practical layout rules from Minglu Lighting for commercial solar garden and pathway lighting.</p>',
                 '<h1>Solar Pathway and Garden Light Spacing Guide: Layout and Coverage 2026</h1>\n        <p>Recommended spacing for solar pathway and garden lights, with a worked formula and a tender checklist.</p>',
                 'GB hero', problems)
    s = sub_once(s, '        <h2>1. Spacing Is a Safety Decision, Not Just a Visual One</h2>',
                 PATHWAY_ANSWER + '        <h2>1. Spacing Is a Safety Decision, Not Just a Visual One</h2>',
                 'GB answer', problems)
    if 'FAQPage' not in s:
        s = sub_once(s, '</head>', faq_script(PATHWAY_FAQ) + '</head>',
                     'GB faq', problems)
    return s


def edit_tco(problems):
    s = read(TB)
    s = sub_all(s, BASE + 'assets/images/hero-slides/2.webp',
                BASE + SOLAR_STREET_IMG, 3, 'TB image urls', problems)
    anchor = '        <h2>1. Upfront Equipment Costs</h2>'
    solar_img = ('        <img src="../' + SOLAR_STREET_IMG +
                 '" alt="All-in-one solar street light with solar panel and LiFePO4 battery" loading="lazy" style="' + IMG_STYLE + '">\n\n')
    s = sub_once(s, anchor, solar_img + anchor, 'TB solar img', problems)
    p = '        <p>A traditional grid-connected street light installation requires multiple components, each with its own price tag:</p>\n'
    grid_img = ('\n        <img src="../' + GRID_STREET_IMG +
                '" alt="Grid-connected LED street light fixture mounted on a pole" loading="lazy" style="' + IMG_STYLE + '">\n')
    s = sub_once(s, p, p + grid_img, 'TB grid img', problems)
    return s


IMAGE_ENTRIES = {
    FB: [
        (HIGH_BAY_IMG, 'UFO LED high bay fixture for warehouse spacing layouts'),
    ],
    GB: [
        (PATHWAY_IMG, 'Solar pathway lights spaced along a garden walkway'),
    ],
    TB: [
        (SOLAR_STREET_IMG, 'All-in-one solar street light used in a five year TCO comparison'),
        (GRID_STREET_IMG, 'Grid-connected LED street light fixture mounted on a pole'),
    ],
    SC: [
        (SOLAR_STREET_IMG, 'TR348 all in one solar street light product photo'),
        ('assets/images/products/TR408/lb/%E4%B8%BB%E5%9B%BE1.webp', 'TR408 all in one solar street light product photo'),
    ],
}


def edit_sitemap(problems):
    s = read('sitemap.xml')
    s = sub_once(
        s,
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
        'sitemap namespace', problems,
    )
    for rel, images in IMAGE_ENTRIES.items():
        loc = BASE + rel
        pattern = re.compile(r'(  <url>\s*<loc>' + re.escape(loc) + r'</loc>.*?)(  </url>)', re.S)
        m = pattern.search(s)
        if not m:
            problems.append('sitemap url block missing: ' + rel)
            continue
        block = m.group(1)
        block = re.sub(r'\s*<lastmod>[^<]*</lastmod>', '', block)
        block = block.rstrip() + '\n    <lastmod>2026-12-15</lastmod>\n'
        for img, title in images:
            block += ('    <image:image>\n'
                      f'      <image:loc>{BASE}{img}</image:loc>\n'
                      f'      <image:title>{title}</image:title>\n'
                      '    </image:image>\n')
        block += '  </url>'
        s = s[:m.start()] + block + s[m.end():]
    return s


def main():
    problems = []
    edited = {
        FB: edit_high_bay(problems),
        GB: edit_pathway(problems),
        TB: edit_tco(problems),
        'sitemap.xml': edit_sitemap(problems),
    }
    for rel, text in edited.items():
        old = read(rel)
        if text == old:
            problems.append('no change: ' + rel)
        print(('WRITE ' if APPLY else 'DRY   ') + rel + '  ' +
              str(len(text)) + ' chars (' + str(len(text) - len(old)) + ')')
    if problems:
        print('\nPROBLEMS', len(problems))
        for p in problems:
            print(' ', p)
        sys.exit(1)
    if APPLY:
        for rel, text in edited.items():
            write(rel, text)
        print('\nAPPLIED', len(edited), 'files')
    else:
        print('\nDRY RUN OK. Use --apply to write.')


if __name__ == '__main__':
    main()
