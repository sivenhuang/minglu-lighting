"""Tighten category hero copy to <=2 lines, drop hero CTA buttons, add floating WhatsApp button."""
import re

NAMES = [
    'solar-street-light', 'solar-yard-light', 'solar-garden-light',
    'solar-pillar-light', 'solar-wall-light', 'solar-strip-light',
    'solar-table-chair', 'solar-flood-light', 'solar-light-tower',
    'led-street-light', 'led-flood-light', 'led-high-bay-light',
]

CSS = """/* Category hero: compact two-line description */
body .page-hero p{font-size:0.88rem;line-height:1.45;max-width:1000px;margin:0 auto}
@media(max-width:900px){body .page-hero p{font-size:0.8rem;line-height:1.4}}
"""

WA_FLOAT = """<!-- ===== WhatsApp Float Button ===== -->
<a href="https://wa.me/8618098910947" rel="nofollow noopener" class="whatsapp-float" target="_blank" id="whatsappFloat" aria-label="WhatsApp · 24h reply" title="WhatsApp · 24h reply">
    <svg viewBox="0 0 24 24" fill="currentColor"><path d="M17.47 14.64c-.27-.13-1.62-.8-1.87-.89-.25-.09-.43-.13-.62.13-.19.27-.75.89-.92 1.07-.17.18-.34.2-.62.07-.27-.13-1.15-.42-2.19-1.35-.81-.73-1.36-1.63-1.52-1.9-.17-.27 0-.42.13-.55.13-.13.27-.34.41-.52.13-.17.17-.27.27-.47.09-.2.04-.37 0-.5-.04-.13-.62-1.5-.85-2.06-.22-.54-.45-.47-.62-.48h-.52c-.17 0-.47.07-.7.37-.24.3-.92.9-.92 2.2s.94 2.56 1.07 2.73c.13.17 1.88 2.87 4.57 3.88.64.27 1.13.43 1.52.55.64.2 1.22.17 1.68.1.52-.08 1.62-.66 1.85-1.3.23-.63.23-1.17.16-1.3-.07-.13-.25-.2-.52-.33zM12.02 21.47c-1.14 0-2.27-.17-3.34-.5l-.24-.09-2.49.65.67-2.43-.16-.25A9.18 9.18 0 012.7 12.02C2.7 6.98 6.83 3 12.02 3c2.42 0 4.7.94 6.4 2.64a8.98 8.98 0 012.6 6.38c0 5.2-4.13 9.45-9 9.45z"/></svg>
</a>
"""

for name in NAMES:
    path = f'category/{name}.html'
    with open(path, 'r', encoding='utf-8', newline='') as f:
        s = f.read()
    nl = '\r\n' if '\r\n' in s else '\n'
    css = CSS.replace('\n', nl)
    wa = WA_FLOAT.replace('\n', nl)
    changed = []

    if '/* Category hero: compact two-line description */' not in s:
        assert '</style>' in s, path
        s = s.replace('</style>', css + '</style>', 1)
        changed.append('css')

    # Remove hero CTA button block only inside page-hero
    hero_m = re.search(r'(<section class="page-hero">.*?</section>)', s, re.S)
    assert hero_m, path
    hero = hero_m.group(1)
    new_hero = re.sub(
        r'[ \t]*<div class="cta-buttons"[^>]*>.*?</div>[ \t]*(?:\r?\n)?',
        '', hero, count=1, flags=re.S
    )
    if new_hero != hero:
        s = s[:hero_m.start(1)] + new_hero + s[hero_m.end(1):]
        changed.append('cta')

    if 'class="whatsapp-float"' not in s:
        assert '</body>' in s, path
        s = s.replace('</body>', wa + '</body>', 1)
        changed.append('float')

    if changed:
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(s)
    print(f'{name:24s} {",".join(changed) or "unchanged"}')
