import re

PAGES = {
    'product/p98.html': 'the Solar light tower',
    'product/p154.html': 'the XY-350',
}

for path, subj in PAGES.items():
    s = open(path, encoding='utf-8').read()

    # 1. General 行
    s = s.replace('<tr><td>Warranty</td><td>3 years</td></tr>',
                  '<tr><td>Warranty</td><td>1 year (LiFePO4 battery: 3 years)</td></tr>', 1)

    # 2. Battery 组补电池质保
    i = s.index('<tr class="spec-group"><td colspan="2">Battery</td></tr>')
    a = s.index('<tr><td>Lifespan</td>', i)
    b = s.index('</tr>', a) + 5
    s = s[:b] + '\n                        <tr><td>Warranty</td><td>3 years (battery)</td></tr>' + s[b:]

    # 3. Why choose 文案
    s = s.replace('<li>5-year warranty backed by dedicated technical support</li>',
                  '<li>1-year tower warranty with 3-year LiFePO4 battery cover</li>', 1)

    # 4. FAQ 答案（JSON-LD）
    s = s.replace('certified and comes with a 3 years. Solar panels and LEDs are rated for long service life, backed by our technical support.',
                  'certified and come with a 1-year warranty; the LiFePO4 battery is covered for 3 years. Panels and LEDs are rated for long service life, backed by our technical support.', 1)

    # 5. FAQ 答案（可见区）
    s = s.replace('certified and comes with a <strong>3 years</strong>. Solar panels and LEDs are rated for long service life, backed by our technical support.',
                  'certified and come with a <strong>1-year warranty</strong>; the LiFePO4 battery is covered for <strong>3 years</strong>. Panels and LEDs are rated for long service life, backed by our technical support.', 1)

    # 6. FAQ 问句中的机型称呼修正
    s = s.replace('"name": "What certifications does the Solar light tower have and what is the warranty?"',
                  '"name": "What certifications does the Solar light tower have and what is the warranty?"')

    open(path, 'w', encoding='utf-8', newline='').write(s)
    print(path, 'updated')
