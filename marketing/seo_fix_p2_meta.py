# -*- coding: utf-8 -*-
"""Fix 14 short meta descriptions, 1 overlong title, and a duplicated og:image URL."""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DESCRIPTIONS = {
    "blog/all-in-one-vs-split-solar-street-light-2026.html": "All-in-one vs split-type solar street lights compared on cost, battery life, installation and maintenance. B2B selection guide with a project checklist.",
    "category/led-flood-light.html": "Wholesale LED flood lights for stadiums, construction sites and outdoor areas. High-power IP66 rated fixtures with wide beam angles. Request a Minglu quote.",
    "category/led-high-bay-light.html": "LED high bay lights for warehouses, factories and industrial spaces. UFO and linear designs from 100W to 300W. Contact Minglu for B2B pricing.",
    "category/solar-flood-light.html": "Solar flood lights for area lighting, sports fields and security. High-lumen output with motion sensor and dusk-to-dawn options. Browse Minglu models.",
    "category/solar-light-tower.html": "Solar light towers for construction sites, events and emergency lighting. Portable high-power units with rapid deployment. Compare specs and contact Minglu.",
    "category/solar-pillar-light.html": "Solar pillar lights for gate posts, driveway entrances and outdoor pillars. Weather-resistant IP65 designs with automatic dusk-to-dawn operation. Get a quote.",
    "category/solar-table-chair.html": "Solar-powered outdoor tables and chairs with built-in lighting for cafes, resorts and parks. Durable weather-resistant designs. Contact Minglu for bulk supply.",
    "category/solar-wall-light.html": "Solar wall lights for building exteriors, courtyards and perimeter security. Wall-mounted designs with motion sensors and dusk-to-dawn control. Request a quote.",
    "product/p108.html": "Minglu ML7 LED street light (500W-1000W) with IP65/IP66 housing, high-efficiency LEDs, flicker-free output and a 5-year warranty. Request a quote or datasheet.",
    "product/p133.html": "UFO-E1 IP65 outdoor LED high bay light, 100W-200W, high lumen output with heat dissipation and flicker-free illumination. Certified for warehouses. Get a quote.",
    "product/p145.html": "UFO-E2 commercial LED high bay light, 100W-200W, IP65 waterproof, AC 120-277V with MW driver. High-efficiency industrial warehouse lighting. Contact Minglu.",
    "product/p146.html": "GP LED canopy and high bay light, 100W-200W, IP65 waterproof, AC 85-265V with MW driver. Certified for gas stations and industrial sites. Request a quote.",
    "product/p148.html": "Minglu TSP solar street light with 100W/150W/200W monocrystalline panel, LiFePO4 battery and MPPT controller. IP65/IP66, CE/RoHS/ISO9001. Get a quote.",
    "product/p58.html": "Minglu TX-36 and TX-48 solar flood lights with IP65/IP66 rating, efficient LED output, intelligent controller and dusk-to-dawn operation. Contact Minglu."
}

LONG_TITLE_FILE = "blog/solar-street-light-pole-foundation-guide-2026.html"
OLD_TITLE = "Solar Street Light Pole & Foundation Guide: Height, Wind Load and Cost 2026 | Minglu"
NEW_TITLE = "Solar Street Light Pole & Foundation Guide | Minglu"


def patch(rel, fn):
    p = os.path.join(ROOT, rel)
    with open(p, "r", encoding="utf-8", newline="") as f:
        s = f.read()
    new = fn(s)
    assert new != s, "no change: " + rel
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(new)


for rel, desc in DESCRIPTIONS.items():
    assert 140 <= len(desc) <= 160, (rel, len(desc))
    def repl(s, d=desc):
        pat = re.compile(r'(<meta\s+name="description"\s+content=")[^"]*(")', re.I)
        return pat.sub(lambda m: m.group(1) + d + m.group(2), s, count=1)
    patch(rel, repl)
    print("desc", len(desc), rel)


def fix_title(s):
    assert OLD_TITLE in s
    s = s.replace(OLD_TITLE, NEW_TITLE)
    s = s.replace("https://minglulighting.com/https://minglulighting.com/", "https://minglulighting.com/")
    return s
patch(LONG_TITLE_FILE, fix_title)
print("title", len(NEW_TITLE), LONG_TITLE_FILE)
