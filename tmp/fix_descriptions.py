# -*- coding: utf-8 -*-
"""统一清洗 34 个产品的描述（products-data + 分类页悬浮文案/JSON-LD + 产品页 meta/JSON-LD）"""
import re, json, os, sys

D = {
 'p63': "Minglu solar spot light for garden beds, yards, pathways and driveways. IP65/IP66 weatherproof, built-in sensor for automatic dusk-to-dawn, no mains wiring.",
 'p65': "Minglu solar powered garden lights: daylight charged, auto on at dusk. IP65/IP66 weatherproof and easy to mount, with zero electricity cost for gardens.",
 'p66': "Minglu garden solar light for outdoor landscapes and seating areas. Dusk-to-dawn light sensor, IP65/IP66 housing and no wiring or trenching needed.",
 'p70': "Minglu solar garden lamp for gardens, street-side planting strips and walkways. Intelligent controller, automatic dusk-to-dawn and IP65/IP66 weatherproof body.",
 'p71': "Minglu outdoor solar garden lights: sunlight charged, auto on at dusk, IP65/IP66 rated for rain and heat. Maintenance-free lighting for gardens and patios.",
 'p73': "Minglu solar light for garden borders and planting beds. Charges from daylight, switches on automatically every evening, and needs no cabling or power points.",
 'p75': "Minglu solar powered LED landscape lights for beds, shrub borders and landscape features. IP65/IP66 weatherproof, dusk-to-dawn control, tool-free installation.",
 'p76': "Minglu UFO solar garden light, 40W/50W, with motion sensor for outdoor walls and gardens. Integrated solar panel and battery, IP65/IP66, dusk-to-dawn operation.",
 'p84': "Minglu solar lawn light for yards and courts. Daylight charged with automatic dusk-to-dawn switching, IP65/IP66 weatherproof, no wiring - stake it and it runs.",
 'p77': "Minglu solar lawn light for garden lawns and flower beds. Solar powered with intelligent controller, automatic dusk-to-dawn and IP65/IP66 weatherproof housing.",
 'p82': "Minglu solar lawn light for walkways and paths. Built-in sensor switches it on at dusk, IP65/IP66 housing suits wet and dusty sites, no cables to bury.",
 'p94': "Minglu solar pillar light for gate posts, fences, walls and garden columns. Solar charged, dusk-to-dawn switching and IP65/IP66 weatherproofing.",
 'p90': "Minglu solar pillar light for fence posts and boundary walls. Integrated solar charging, light-sensor dusk-to-dawn control and IP65/IP66 rated housing.",
 'p107': "Minglu 150W LED street light for roads and outdoor areas. High-efficiency LED, excellent heat dissipation, flicker-free high-CRI output, IP65/IP66 rated.",
 'p105': "Minglu modular LED street light with a scalable modular LED engine for easier maintenance. IP65/IP66 rated, excellent heat dissipation, high-CRI output.",
 'p106': "Minglu modular LED street light, 6W to 100W, for streets, lanes and pathways. Modular LED modules, excellent heat dissipation, IP65/IP66 rated housing.",
 'p109': "Minglu shoebox LED street light, 50W-100W, for streets and parking lots. IP65/IP66 rated, excellent heat dissipation and flicker-free high-CRI output.",
 'p110': "Minglu energy-saving LED street light for roadway lighting. High-efficiency LED, excellent heat dissipation and flicker-free high-CRI light, IP65/IP66 rated.",
 'p112': "Minglu modular LED street light, 60W-100W, IP65 rated for outdoor areas. Modular design for easy service, excellent heat dissipation, high-CRI output.",
 'p127': "Minglu M2 LED flood light, 2W to 150W, for signage, billboards and general flood lighting. IP65/IP66 rated, excellent heat dissipation, bracket mounting.",
 'p144': "Minglu LFL-1 LED flood light for industrial and outdoor flood lighting. IP65/IP66 rated housing, efficient LED engine, excellent heat dissipation, easy mounting.",
 'p114': "Minglu 100W LED flood light with lens optics and 6000K daylight white output, IP66 and AC85-265V. High-power floodlighting for facades, yards and work areas.",
 'p115': "Minglu 150W LED flood light for outdoor and industrial flood lighting. High-efficiency LED, IP65/IP66 rated housing, excellent heat dissipation, easy mounting.",
 'p116': "Minglu 100W high-lumen LED flood light for outdoor flood lighting. Efficient LED with excellent heat dissipation, IP65/IP66 rated, flicker-free high-CRI light.",
 'p117': "Minglu energy-saving LED flood light, 100W/150W/200W, for factories, tunnels and outdoor sites. Detachable modular design, 6000K, aluminium alloy, IP65/IP66.",
 'p118': "Minglu 150W COB LED tunnel and flood light, IP66, AC85-265V, 150lm/W. High-power COB source with excellent heat dissipation for tunnels and industrial areas.",
 'p119': "Minglu 150W adjustable LED flood light for wall mounting on roads, gardens, parking lots and warehouses. IP65/IP66 rated, easy bracket and angle adjustment.",
 'p120': "Minglu 150lm/W LED flood light, 50W to 300W, IP66 and AC85-265V. High-efficacy floodlighting for large areas with excellent heat dissipation.",
 'p122': "Minglu 200W COB module LED flood light, IP66, 6000K and 150lm/W. Modular COB design for exterior flood lighting where high output and serviceability matter.",
 'p123': "Minglu 150W LED tunnel light, waterproof IP65/IP66 rated, for tunnels and underpasses. High-efficiency LED with excellent heat dissipation for long operation.",
 'p125': "Minglu 100W/120W solar LED flood light with dusk-to-dawn operation. Integrated solar panel and battery, no mains wiring, IP65/IP66 rated for remote sites.",
 'p126': "Minglu 200W LED flood light for industrial and outdoor flood lighting. High-efficiency LED, IP65/IP66 rated housing, excellent heat dissipation, high-CRI output.",
 'p128': "Minglu 100W LED security flood light, 12000lm, IP66, aluminium alloy body. Wide shadow-free beam for yards, driveways, loading bays and security lighting.",
 'p132': "Minglu UFO LED high bay light for basketball, tennis and badminton courts. High-output LED, excellent heat dissipation, IP65/IP66 rated, flicker-free high-CRI light.",
}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def rd(p):
    return open(os.path.join(ROOT, p), encoding='utf-8').read()
def wr(p, s):
    open(os.path.join(ROOT, p), 'w', encoding='utf-8', newline='\n').write(s)

report = []

# ---------- 1. products-data.js ----------
p = 'assets/js/products-data.js'
s = rd(p)
for pid, desc in D.items():
    i = s.find('{id:"%s"' % pid)
    assert i > 0, pid
    j = s.find('{id:"', i + 5)
    seg = s[i:j] if j > 0 else s[i:]
    m = re.search(r'description:"(?:[^"\\]|\\.)*"', seg)
    assert m, pid
    new_seg = seg[:m.start()] + 'description:' + json.dumps(desc) + seg[m.end():]
    s = s[:i] + new_seg + s[i + len(seg):]
    report.append(('data', pid, 1))
wr(p, s)

# ---------- 2. category pages ----------
import glob
for cp in sorted(glob.glob(os.path.join(ROOT, 'category/*.html'))):
    rel = os.path.relpath(cp, ROOT).replace('\\', '/')
    c = rd(rel)
    present = set(re.findall(r'product/(p\d+)\.html', c))
    pids = [x for x in present if x in D]
    if not pids:
        continue
    for pid in sorted(pids):
        desc = D[pid]
        marker = '../product/%s.html"' % pid
        k = c.find(marker)
        if k < 0:
            report.append((rel, pid, 'no-card'))
            continue
        start = c.rfind('<div class="product-card">', 0, k)
        nxt = c.find('<div class="product-card">', k)
        end = nxt if nxt > 0 else len(c)
        blk = c[start:end]
        ov = re.search(r'<div class="product-card-overlay"><p>.*?</p></div>', blk, re.S)
        if ov:
            new_blk = blk[:ov.start()] + '<div class="product-card-overlay"><p>%s</p></div>' % desc + blk[ov.end():]
            how = 'ov-replace'
        else:
            bd = re.search(r'(<div class="product-card-badge">.*?</div>)', blk, re.S)
            if not bd:
                report.append((rel, pid, 'no-badge'))
                continue
            new_blk = blk[:bd.end()] + '\n                        <div class="product-card-overlay"><p>%s</p></div>' % desc + blk[bd.end():]
            how = 'ov-insert'
        c = c[:start] + new_blk + c[end:]
        chunks = re.split(r'(?=\{\s*"@type": "Product",)', c)
        hit = 0
        for idx, ch in enumerate(chunks):
            if 'product/%s.html' % pid in ch:
                chunks[idx] = re.sub(r'"description": "(?:[^"\\]|\\.)*"',
                                     '"description": ' + json.dumps(desc), ch, count=1)
                hit += 1
        c = ''.join(chunks)
        report.append((rel, pid, '%s/json%d' % (how, hit)))
    wr(rel, c)

# ---------- 3. product pages ----------
for pid, desc in D.items():
    pp = 'product/%s.html' % pid
    t = rd(pp)
    n = 0
    for pat, repl in [
        (r'(<meta name="description" content=")(?:[^"]*)(")', None),
        (r'(<meta property="og:description" content=")(?:[^"]*)(")', None),
        (r'(<meta name="twitter:description" content=")(?:[^"]*)(")', None),
    ]:
        t, k = re.subn(pat, lambda m: m.group(1) + desc.replace('&', '&amp;') + m.group(2), t, count=1)
        n += k
    # JSON-LD: first Product description
    t, k = re.subn(r'("description": ")(?:[^"\\]|\\.)*(")', lambda m: m.group(1) + desc + m.group(2), t, count=1)
    n += k
    wr(pp, t)
    report.append((pp, pid, 'meta/json %d' % n))

for r in report:
    print('%-28s %-6s %s' % r)
print('total ids', len(D))
