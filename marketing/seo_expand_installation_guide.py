# -*- coding: utf-8 -*-
"""Expand commercial installation guide with permits, tools, pole spacing
reference, commissioning/handover, and a Quick Answer block."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "blog", "solar-street-light-installation-guide.html")
with open(P, "r", encoding="utf-8", newline="") as f:
    s = f.read()

QUICK_ANSWER = """
        <div class="quick-answer" style="background:#f0fdfa;border-left:4px solid #0d9488;padding:18px 22px;margin:24px 0;border-radius:6px;">
            <h2 style="margin-top:0;">Quick Answer: How to Install Commercial Solar Street Lights</h2>
            <p>For a standard commercial project, installation follows seven steps: (1) survey solar access, soil and pole spacing; (2) obtain permits and confirm the photometric layout; (3) pour and cure reinforced foundations; (4) ground and protect the pole against lightning; (5) assemble the luminaire, panel and battery; (6) configure the MPPT controller and dimming schedule; (7) run dusk-to-dawn, charging and ground-resistance tests, then hand over commissioning records. Typical pole spacing is 3 to 4 times the mounting height, adjusted to the target road lux and local sun hours.</p>
        </div>
"""

PERMITS_AND_TOOLS = """
        <h2>Permits, Codes and Engineering Sign-Off</h2>
        <p>Commercial and municipal solar street light installation usually requires documentation before any excavation begins. Confirm these items with the local authority and project engineer:</p>
        <ul>
          <li><strong>Right-of-way and excavation permits</strong> — Required for road verges, sidewalks and public land; include traffic-control plans where lanes are affected.</li>
          <li><strong>Photometric design</strong> — An IES/LDT file and DIALux or equivalent layout showing average lux, uniformity and spill light for the road class.</li>
          <li><strong>Structural check</strong> — Verify foundation dimensions and anchor-bolt grade against local wind speed, soil bearing capacity and pole height.</li>
          <li><strong>Electrical and grounding code</strong> — Even off-grid systems must meet local low-voltage, grounding and lightning-protection rules; hybrid solar/grid projects may need utility approval.</li>
          <li><strong>Import and product compliance</strong> — Keep CE, RoHS, ISO 9001 and IP/IK test reports on file for site inspection.</li>
        </ul>

        <h2>Tools, Lifting Equipment and Crew</h2>
        <p>Plan the correct equipment before the crew arrives on site. Missing lifting gear is the most common cause of installation delays.</p>
        <table class="spec-table">
          <thead><tr><th>Category</th><th>Typical Items</th><th>Notes</th></tr></thead>
          <tbody>
            <tr><td>Civil works</td><td>Excavator or auger, concrete mixer, level, template, rebar cage, anchor bolts</td><td>Check soil and groundwater before digging</td></tr>
            <tr><td>Lifting</td><td>Crane or boom truck, slings, tag lines, lifting eye</td><td>Rated above total pole and luminaire weight</td></tr>
            <tr><td>Assembly</td><td>Torque wrench, socket set, screwdrivers, ladder or aerial platform</td><td>Torque anchor nuts to specification</td></tr>
            <tr><td>Electrical</td><td>Multimeter, clamp meter, insulation tester, earth-resistance tester, crimp tool</td><td>Calibrated instruments for commissioning</td></tr>
            <tr><td>Safety</td><td>Helmets, gloves, hi-vis, safety boots, traffic cones and barriers</td><td>Exclusion zone under suspended loads</td></tr>
          </tbody>
        </table>

        <h2>Pole Height and Spacing Reference</h2>
        <p>Spacing is driven by luminaire output, beam angle, mounting height and required road uniformity. Use the photometric design as the final authority; the figures below are planning ranges for commercial all-in-one and split solar street lights.</p>
        <table class="spec-table">
          <thead><tr><th>Nominal Power</th><th>Mounting Height</th><th>Typical Pole Spacing</th><th>Common Application</th></tr></thead>
          <tbody>
            <tr><td>30W - 50W</td><td>3 - 5 m</td><td>10 - 15 m</td><td>Parking lanes, pathways, campus roads</td></tr>
            <tr><td>60W - 100W</td><td>5 - 7 m</td><td>15 - 20 m</td><td>Residential streets, compound roads</td></tr>
            <tr><td>120W - 180W</td><td>7 - 9 m</td><td>20 - 25 m</td><td>Commercial avenues, secondary roads</td></tr>
            <tr><td>200W - 300W</td><td>9 - 12 m</td><td>25 - 35 m</td><td>Main roads, industrial parks, parking lots</td></tr>
          </tbody>
        </table>
        <p>In the Northern Hemisphere, tilt the solar panel toward true south; in the Southern Hemisphere, toward true north. Match the tilt angle to site latitude and verify that no pole, building or tree shades the panel between 9:00 and 15:00 year-round.</p>
"""

COMMISSIONING = """
        <h2>Commissioning, Documentation and Handover</h2>
        <p>A documented handover protects both the installer and the asset owner, and makes warranty claims straightforward. Record the following for every pole:</p>
        <ul>
          <li><strong>As-built layout</strong> — Final pole coordinates, mounting height, panel azimuth and tilt, foundation dimensions.</li>
          <li><strong>Asset register</strong> — Pole and luminaire serial numbers, wattage, battery chemistry, controller firmware and installation date.</li>
          <li><strong>Commissioning sheet</strong> — Open-circuit panel voltage, charged battery voltage, charging current, dusk activation time, dimming profile and ground resistance.</li>
          <li><strong>Night walk test</strong> — Verify uniformity, dark spots, glare and motion-sensor response after at least one full charge cycle.</li>
          <li><strong>O&amp;M schedule</strong> — Panel cleaning interval (typically every 6 to 12 months in dusty areas), battery inspection, terminal torque check and spare-parts list.</li>
          <li><strong>Warranty and support contacts</strong> — Keep product certificates, test reports and supplier contact details with the handover pack.</li>
        </ul>
"""

anchor1 = '        <p>Proper installation is the single biggest factor'
assert anchor1 in s
s = s.replace(anchor1, QUICK_ANSWER.lstrip("\n") + "\n" + anchor1, 1)

anchor2 = '        <h2>Step 1: Foundation Preparation</h2>'
assert anchor2 in s
s = s.replace(anchor2, PERMITS_AND_TOOLS.lstrip("\n") + "\n" + anchor2, 1)

anchor3 = '        <h2>Common Installation Mistakes</h2>'
assert anchor3 in s
s = s.replace(anchor3, COMMISSIONING.lstrip("\n") + "\n" + anchor3, 1)

old_desc = "Foundation, anchor bolts, panel orientation, wiring and testing for commercial solar street light installation. Avoid common site mistakes."
new_desc = "Commercial solar street light installation guide: permits, foundations, pole spacing, wiring, commissioning and handover checklist. Avoid common site mistakes."
assert old_desc in s
s = s.replace(old_desc, new_desc, 1)

with open(P, "w", encoding="utf-8", newline="") as f:
    f.write(s)

from bs4 import BeautifulSoup
d = BeautifulSoup(s, "html.parser")
print("words:", len(d.get_text(" ", strip=True).split()), "desc_len:", len(new_desc))
print("h2:", [h.get_text(" ", strip=True) for h in d.find_all("h2")])
