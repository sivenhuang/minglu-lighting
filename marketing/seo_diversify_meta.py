#!/usr/bin/env python3
"""Diversify duplicated product meta (title + description) using real spec data.

Only touches SEO meta tags in <head>: title, og:title, twitter:title,
meta description, og:description, twitter:description.
Does NOT touch H1, body copy, or JSON-LD product name (keeps data.js consistency).

Usage:
  python marketing/seo_diversify_meta.py            # dry-run preview
  python marketing/seo_diversify_meta.py --apply    # write back
"""
import re, sys

APPLY = '--apply' in sys.argv

# pid -> (title, description)
# Titles <= 60 chars, descriptions <= 160 chars. All claims from spec table.
META = {
 'p2':  ("TR248 All-in-One Solar Street Light 180lm/W | Minglu",
         "Minglu TR248 all-in-one solar street light: Philips SMD3030 LEDs at 180 lm/W, 5V/45W panel, 3.2V/60Ah LiFePO4 battery. IP65 rated for outdoor road lighting."),
 'p8':  ("TR248 Solar Street Light 200lm/W SMD5050 | Minglu",
         "Minglu TR248 solar street light: Philips SMD5050 LEDs at 200 lm/W, selectable 5V/30W-60W panel and 3.2V/45Ah-75Ah battery. IP65 all-in-one design for streets."),

 'p77': ("SG-5 Solar Lawn Light 9W IP65 for Gardens | Minglu",
         "Minglu SG-5 solar lawn light: 9W Philips SMD3030 LEDs at 180 lm/W, aluminum housing, 5V/8W panel and 4.4Ah battery. IP65 rated for garden lawns and flower beds."),
 'p82': ("SG-5 Solar Lawn Light Dusk to Dawn 9W | Minglu",
         "Minglu SG-5 solar lawn light with dusk-to-dawn switching, 9W Philips SMD3030 LEDs and an IP65 aluminum body. Solar charged, cordless and easy to install."),
 'p84': ("SG-5 Aluminum Solar Lawn Light for Yards | Minglu",
         "Minglu SG-5 aluminum solar lawn light for yards and courts. A 5V/8W panel charges the 4.4Ah battery to power 9W, 180 lm/W LEDs from dusk till dawn. IP65 build."),

 'p78': ("SG-2 Solar Lawn Light 9W IP65 Garden | Minglu",
         "Minglu SG-2 solar lawn light: 9W Philips SMD3030 LEDs at 180 lm/W, 5V/8W panel and 4400mAh battery. IP65 aluminum housing for garden lawns, no wiring needed."),
 'p79': ("SG-2 Solar Lawn Light 4400mAh Battery | Minglu",
         "Minglu SG-2 solar lawn light pairs a 4.4Ah battery with a 5V/8W mono panel for cordless use. 9W, 180 lm/W Philips LEDs and IP65 protection suit lawns and patios."),
 'p80': ("SG-2 Solar Lawn Light Dusk to Dawn | Minglu",
         "Minglu SG-2 solar lawn light switches on at dusk and off at dawn. Powered by a 5V/8W panel and 4.4Ah battery, its 9W IP65 aluminum fixture suits outdoor landscapes."),

 'p86': ("SG-2 Solar Pillar Light 9W for Gate Posts | Minglu",
         "Minglu SG-2 solar pillar light for gate posts and fence columns: 9W Philips LEDs at 180 lm/W, 5V/8W panel, 4.4Ah battery. Dusk-to-dawn lighting in IP65 aluminum."),
 'p91': ("SG-2 Solar Pillar Light IP65 Fence Light | Minglu",
         "Built for fences and boundary walls, the Minglu SG-2 solar pillar light uses a 5V/8W panel, 3.7V/4.4Ah battery and 9W Philips LEDs. IP65 aluminum construction."),
 'p92': ("SG-2 Solar Pillar Light Aluminum Column | Minglu",
         "Minglu SG-2 solar pillar light for garden columns and walls. Aluminum housing, 9W 180 lm/W Philips LEDs, 5V/8W charging and a 4.4Ah battery give IP65 lighting."),

 'p87': ("SG-3 Solar Pillar Light 9W IP65 Gate Post | Minglu",
         "Minglu SG-3 solar pillar light brings 9W, 180 lm/W Philips LEDs to gate posts and columns. Solar charged via a 5V/8W panel with a 4.4Ah battery, in IP65 aluminum."),
 'p90': ("SG-3 Solar Pillar Light Dusk to Dawn | Minglu",
         "The Minglu SG-3 solar pillar light turns on at dusk. Its 5V/8W panel, 3.7V/4.4Ah battery and 9W Philips LEDs sit in an IP65 aluminum body for outdoor use."),

 'p88': ("SG-1 Solar Pillar Light 9W Aluminum | Minglu",
         "Minglu SG-1 solar pillar light with a durable aluminum body, 9W Philips SMD3030 LEDs at 180 lm/W and a 5V/8W panel. IP65 design for fence posts and gates."),
 'p89': ("SG-1 Solar Pillar Light Dusk to Dawn IP65 | Minglu",
         "Minglu SG-1 solar pillar light offers automatic dusk-to-dawn operation with no wiring. A 3.7V/4.4Ah battery, 5V/8W panel and 9W Philips LEDs suit column lighting."),

 'p93': ("SG-9 Solar Pillar Light 9W Garden Column | Minglu",
         "Minglu SG-9 solar pillar light for garden columns and entry posts. 9W Philips LEDs at 180 lm/W, 5V/8W charging, a 4.4Ah battery and IP65 aluminum housing."),
 'p94': ("SG-9 Solar Pillar Light IP65 Fence Post | Minglu",
         "Minglu SG-9 solar pillar light mounts on fence posts and walls. Solar powered by a 5V/8W panel with dusk-to-dawn control, 9W Philips LEDs and an IP65 body."),

 'p95': ("LS2 Solar Strip Light 360 Degree 10m-40m | Minglu",
         "Minglu LS2 solar strip light with 360-degree illumination in 10m/20m/30m/40m lengths. A 5V/12W-25W panel and 3.2V/15Ah-30Ah battery power 30W LEDs. IP65."),
 'p96': ("LS2 Solar Strip Light 180 Degree 30W IP65 | Minglu",
         "Minglu LS2 solar strip light with a focused 180-degree beam and 30W Philips LEDs. Choose 5V/12W or 25W panels and 3.2V/15Ah or 30Ah batteries. IP65 for outdoors."),
}

def apply_meta(s, title, desc):
    # title
    s = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', s, count=1, flags=re.S)
    # og:title / twitter:title
    s = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1)+title+m.group(2), s, count=1)
    s = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")', lambda m: m.group(1)+title+m.group(2), s, count=1)
    # descriptions
    s = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1)+desc+m.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1)+desc+m.group(2), s, count=1)
    s = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")', lambda m: m.group(1)+desc+m.group(2), s, count=1)
    return s

# validate uniqueness & length
titles = [t for t,_ in META.values()]
descs  = [d for _,d in META.values()]
print(f'entries={len(META)} unique_titles={len(set(titles))} unique_descs={len(set(descs))}')
over = [(p,len(t),'title') for p,(t,d) in META.items() if len(t)>60]
over += [(p,len(d),'desc') for p,(t,d) in META.items() if len(d)>165]
if over:
    print('OVER LIMIT:')
    for x in over: print(' ',x)

changed = 0
for pid,(title,desc) in META.items():
    path = f'product/{pid}.html'
    s = open(path, encoding='utf-8').read()
    new = apply_meta(s, title, desc)
    if APPLY and new != s:
        open(path,'w',encoding='utf-8',newline='').write(new)
        changed += 1
    if not APPLY:
        old_t = re.search(r'<title>(.*?)</title>', s, re.S)
        print(f'{pid}: {len(title):2}/{len(desc):3}  OLD[{old_t.group(1)[:38] if old_t else "?"}] -> {title}')

if APPLY:
    print(f'APPLIED: {changed} files written')
else:
    print('(dry-run; use --apply to write)')
