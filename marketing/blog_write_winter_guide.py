#!/usr/bin/env python3
"""Generate the winter solar street light guide using the site's canonical blog shell."""
import os
import re
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "blog", "solar-street-light-battery-life-replacement-guide-2026.html")
OUT = os.path.join(ROOT, "blog", "solar-street-light-winter-cold-weather-guide-2026.html")
SLUG = "solar-street-light-winter-cold-weather-guide-2026.html"
URL = "https://minglulighting.com/blog/" + SLUG
TITLE = "Winter Solar Street Lights: Battery & Panel Guide | Minglu"
DESC = ("Design solar street lights for winter: LiFePO4 charging limits, sub-zero capacity derating, "
        "snow-shedding tilt, MPPT checks and a worked autonomy example.")
H1 = "Solar Street Lights in Winter: Battery, Panel and Autonomy Design Guide"

with open(REF, "r", encoding="utf-8", newline="") as f:
    raw = f.read()
NL = "\r\n" if "\r\n" in raw else "\n"


def n(text):
    return text.replace("\r\n", "\n").replace("\n", NL)


# --- head meta replacement ---
def sub_once(text, pattern, repl):
    out, cnt = re.subn(pattern, repl, text, count=1)
    assert cnt == 1, pattern[:80]
    return out


raw = sub_once(raw, r"<title>.*?</title>", "<title>" + TITLE + "</title>")
raw = sub_once(raw, r'(<meta name="description" content=").*?(">)', r"\g<1>" + DESC + r"\g<2>")
for prop in ["og:title", "og:description", "og:url"]:
    val = {"og:title": TITLE, "og:description": DESC, "og:url": URL}[prop]
    raw = sub_once(raw, r'(<meta property="' + re.escape(prop) + r'" content=").*?(">)',
                   r"\g<1>" + val + r"\g<2>")
raw = sub_once(raw, r'(<meta name="twitter:title" content=").*?(">)', r"\g<1>" + TITLE + r"\g<2>")
raw = sub_once(raw, r'(<meta name="twitter:description" content=").*?(">)', r"\g<1>" + DESC + r"\g<2>")
raw = sub_once(raw, r'(<meta property="og:image" content=")[^"]+(">)',
               r"\g<1>https://minglulighting.com/assets/images/hero-slides/2.webp\g<2>")
raw = sub_once(raw, r'(<meta name="twitter:image" content=")[^"]+(">)',
               r"\g<1>https://minglulighting.com/assets/images/hero-slides/2.webp\g<2>")
for tag in ['<link rel="canonical" href="', '<link rel="alternate" hreflang="en" href="',
            '<link rel="alternate" hreflang="x-default" href="']:
    raw = sub_once(raw, re.escape(tag) + r'[^"]+(">)', tag + URL + r"\g<1>")

# --- structured data ---
schema_blocks = [
    {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": H1,
        "description": DESC,
        "image": "https://minglulighting.com/assets/images/hero-slides/2.webp",
        "datePublished": "2026-12-24",
        "dateModified": "2026-12-24",
        "author": {
            "@type": "Person",
            "name": "Siven Huang",
            "jobTitle": "Technical Lead, Minglu Lighting",
            "worksFor": {"@type": "Organization", "name": "Minglu Lighting"}
        },
        "publisher": {
            "@type": "Organization",
            "name": "Minglu Lighting",
            "logo": {"@type": "ImageObject", "url": "https://minglulighting.com/assets/images/logo.webp"}
        },
        "mainEntityOfPage": URL
    },
    {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://minglulighting.com"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": "https://minglulighting.com/blog.html"},
            {"@type": "ListItem", "position": 3, "name": H1, "item": URL}
        ]
    },
    {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": "Do solar street lights work in winter and snow?",
             "acceptedAnswer": {"@type": "Answer", "text": "Yes. Cold temperatures improve crystalline silicon panel efficiency, but shorter days, lower sun angle and snow cover reduce harvest. NREL snow modelling for fixed-tilt US arrays found annual losses of 0 to 16 percent in the continental United States and up to roughly 40 percent at some Alaskan sites. Steeper tilt reduces snow loss."}},
            {"@type": "Question", "name": "Can LiFePO4 batteries be charged below 0°C?",
             "acceptedAnswer": {"@type": "Answer", "text": "Standard graphite/LiFePO4 cells should not be charged below 0°C unless the pack has a qualified low-temperature charge strategy such as internal heating, a low-temperature-charge cell variant, or a BMS that enforces a temperature-based charge cutoff. Charging cold cells causes lithium plating, permanent capacity loss and safety risk."}},
            {"@type": "Question", "name": "How much extra battery capacity does a cold-climate solar street light need?",
             "acceptedAnswer": {"@type": "Answer", "text": "Size for the required nights of autonomy using the usable capacity at the lowest expected battery temperature, not the room-temperature nameplate rating. Many B2B specs apply a conservative cold-temperature derating factor, add a low-temperature charge cutoff, and verify the result with a winter commissioning test."}},
            {"@type": "Question", "name": "What panel tilt is best for snowy solar street light sites?",
             "acceptedAnswer": {"@type": "Answer", "text": "NREL snow modelling covers tilts from 10 to 45 degrees and shows faster snow shedding at steeper angles. In high-snow locations, specifying a steeper panel tilt, unobstructed lower edge and adequate ground clearance reduces loss. Confirm wind load on the pole before increasing tilt."}}
        ]
    }
]
schema_html = NL.join(
    '    <script type="application/ld+json">' + NL +
    json.dumps(b, ensure_ascii=False, indent=2).replace("\n", NL) + NL +
    '    </script>' for b in schema_blocks
)
s0 = raw.index('    <script type="application/ld+json">')
s1 = raw.index('    <link rel="preconnect" href="https://fonts.googleapis.com">')
raw = raw[:s0] + schema_html + NL + raw[s1:]

# --- H1 ---
raw = sub_once(raw, r"<h1>.*?</h1>", "<h1>" + H1 + "</h1>")

BODY = """<article class="blog-article">
    <div class="container">
        <div class="blog-article-meta">
            <span>2026-12-24</span><span>·</span><span>9 min</span><span>·</span><span>Technical Guide</span>
        </div>

        <p>Winter is when a poorly specified solar street light exposes itself. Panels can still produce on a clear cold morning, yet the light goes dark at 2 a.m. because the battery refused to accept charge below freezing, or because snow sat on a shallow panel for three days. Cold-weather reliability is a specification problem, not a miracle battery problem. This guide sets out the physics, the design limits and a worked sizing example that engineers and procurement teams can put directly into a tender.</p>

        <div class="takeaways">
            <strong>Key Takeaways</strong>
            <ul>
                <li>Cold air helps crystalline silicon panels convert light, but shorter days and snow cover dominate the winter energy budget.</li>
                <li>Standard graphite/LiFePO4 packs must not be charged below 0°C without a qualified BMS cutoff, internal heating or a low-temperature-charge cell design; sub-zero charging causes lithium plating.</li>
                <li>Size autonomy from usable capacity at the lowest expected battery temperature, not the 25°C nameplate figure.</li>
                <li>Steeper panel tilt sheds snow faster; NREL's fixed-tilt snow model covers 10–45° and finds lower annual losses at steeper angles.</li>
                <li>Require a winter commissioning record in the tender: charge cutoff temperature, low-temperature discharge check, tilt and snow-clearance verification.</li>
            </ul>
        </div>

        <h2>1. What Winter Actually Changes for a Solar Street Light</h2>
        <p>A solar street light is a small off-grid power system with four linked parts: panel, controller, battery and luminaire. Winter pushes each of them in a different direction. Treating "cold" as a single derating percentage misses the real failure modes.</p>
        <table class="spec-table">
            <thead><tr><th>Factor</th><th>Winter direction</th><th>Design consequence</th></tr></thead>
            <tbody>
                <tr><td>Panel conversion efficiency</td><td>Improves as cell temperature falls below 25°C</td><td>Not the bottleneck; do not oversize battery on the assumption that panels stop working in cold air</td></tr>
                <tr><td>Daylight duration and sun angle</td><td>Fewer peak sun hours; low-angle light</td><td>Primary cause of winter shortfall; size panel and luminaire dimming profile to the worst month, not the annual average</td></tr>
                <tr><td>Snow cover on the panel</td><td>Blocks irradiance entirely when covered</td><td>Model site snow loss; increase tilt and keep the lower edge clear</td></tr>
                <tr><td>Battery charge acceptance</td><td>Drops sharply below 0°C</td><td>Mandatory low-temperature charge cutoff or heating; otherwise lithium plating</td></tr>
                <tr><td>Battery usable discharge capacity</td><td>Falls at sub-zero temperatures</td><td>Apply a cold-temperature design factor to autonomy calculations</td></tr>
                <tr><td>Night length</td><td>Longer operating hours</td><td>Combine dimming schedules with motion sensing to hold energy budget</td></tr>
            </tbody>
        </table>
        <p>For a broader view of how panel and storage interact across the year, see our <a href="how-to-calculate-solar-street-light-battery-panel-size.html">battery and panel sizing guide</a>. For procurement context on how winter performance fits into municipal programmes, read <a href="future-of-solar-municipal-lighting-2026.html">municipal solar lighting trends</a>.</p>

        <h2>2. Why LiFePO4 Charging Below 0°C Is the Hard Limit</h2>
        <p>The most expensive winter failure is not weak sunlight. It is charging a cold lithium iron phosphate pack. Petzl and colleagues studied commercial graphite/LiFePO4 cells and showed that lithium plating occurs during charging at low temperature, high state of charge and high charge current; plated lithium permanently removes cyclable lithium and, in dendritic form, can create internal short-circuit risk <a href="https://sciencedirect.com/science/article/pii/S0378775313020387" rel="nofollow noopener" target="_blank">(Petzl et al., Journal of Power Sources, 2014)</a>.</p>
        <p>Post-mortem work by Rauhala and colleagues on commercial graphite/LiFePO4 cells cycled at room temperature, 0°C and −18°C found capacity fade driven by SEI growth and lithium plating, with graphite disordering and particle cracking appearing at −18°C, while the LiFePO4 cathode itself degraded minimally <a href="https://sciencedirect.com/science/article/pii/S2352152X18303694" rel="nofollow noopener" target="_blank">(Rauhala et al., Journal of Energy Storage, 2019)</a>. A physics-based cycle-life model by Liang and colleagues likewise found that capacity fading over −10°C to 50°C is temperature dependent, with the lowest fading near 20–30°C at 1C <a href="https://sciencedirect.com/science/article/pii/S0017931020335511" rel="nofollow noopener" target="_blank">(Liang et al., International Journal of Heat and Mass Transfer, 2020)</a>. A 2026 dual-criteria plating study across −10°C to 30°C and 1C to 5C confirmed that low temperature and high C-rate raise electrode overpotential by up to sixfold and developed plating-free SOC limits for BMS control <a href="https://sciencedirect.com/science/article/pii/S2352152X26041241" rel="nofollow noopener" target="_blank">(2026 plating assessment, ScienceDirect)</a>.</p>
        <h3>What to write into the specification</h3>
        <ul>
            <li><strong>Charge cutoff:</strong> the controller or BMS must inhibit charge when cell temperature is below 0°C, unless the pack is explicitly rated and verified for low-temperature charging.</li>
            <li><strong>Verified solution for sub-zero sites:</strong> specify either an internal battery heating system with its own power budget, or a cell/pack qualified for low-temperature charge with documented test data.</li>
            <li><strong>Charge rate control:</strong> keep charge current conservative at low temperature; the research above links high C-rate and low temperature directly to plating risk.</li>
            <li><strong>Temperature sensing:</strong> place the sensor inside the battery enclosure, not in the ambient air outside it. A sun-warmed pole cabinet can read above freezing while a cell at dawn sits below it.</li>
        </ul>
        <p>These are controller and battery requirements, not optional accessories. For the rest of the battery lifecycle, including replacement criteria and transport documents, see <a href="solar-street-light-battery-life-replacement-guide-2026.html">solar street light battery life and replacement</a>.</p>

        <h2>3. Derating Usable Capacity for Cold Nights</h2>
        <p>Nameplate watt-hours are usually quoted near 25°C. On a −15°C night, usable energy is lower even when the pack is healthy. Rather than inventing a universal percentage, use the cell supplier's discharge curve at your site's design temperature and apply a transparent engineering margin. The table below is a specification framework, not a measured capacity claim for any particular product.</p>
        <table class="spec-table">
            <thead><tr><th>Minimum expected cell temperature</th><th>Engineering approach</th><th>What the buyer should request</th></tr></thead>
            <tbody>
                <tr><td>Above 5°C</td><td>Room-temperature rating with normal aging margin</td><td>Standard LiFePO4 pack, MPPT controller, 2–3 nights autonomy</td></tr>
                <tr><td>0°C to −10°C</td><td>Apply supplier cold discharge curve; verify charge cutoff</td><td>BMS temperature cutoff, insulated enclosure, conservative autonomy margin</td></tr>
                <tr><td>−10°C to −25°C</td><td>Conservative cold derating plus controlled charging</td><td>Low-temperature-charge qualified pack or internal heating, verified charge test record</td></tr>
                <tr><td>Below −25°C</td><td>Project-specific thermal design</td><td>Heated insulated battery box, site energy budget for heating, factory acceptance test at design temperature</td></tr>
            </tbody>
        </table>
        <p>Notice the asymmetry: discharge derating reduces how long the light runs, while charge inhibition can prevent the battery from recovering the next morning at all. That is why charge acceptance, not discharge capacity, is the first item to verify in a cold-climate tender.</p>

        <h2>4. Panel Tilt, Snow Shedding and Short Winter Days</h2>
        <p>Cold temperatures raise crystalline silicon panel efficiency, so a clear winter morning can produce well relative to STC. The real losses come from reduced irradiance, short days and snow. NREL's <em>Integration, Validation, and Application of a PV Snow Coverage Model in SAM</em> (Ryberg and Freeman, 2017) implemented Marion's snow model and ran a national study across 239 locations <a href="https://docs.nlr.gov/docs/fy17osti/68705.pdf" rel="nofollow noopener" target="_blank">(NREL/TP-6A20-68705)</a>. Key findings relevant to street light poles:</p>
        <ul>
            <li>Annual snow losses for fixed-tilt systems ranged from 0% to 16% across the continental United States, with some Alaskan sites approaching 40%.</li>
            <li>At 20° tilt the median continental loss was 2.5%, versus 1.8% at tilt equal to latitude.</li>
            <li>Snow slides off sooner at steeper tilt: the model's sliding rate scales with the sine of tilt, giving roughly 7.2 sliding-eligible hours to clear a fully covered 45° array, 14.8 hours at 20° and 29 hours at 10°.</li>
            <li>The model assumes snow sliding as the dominant removal mechanism, is built for tilts of 10–45°, and its authors caution that results are suitable for annual rather than monthly estimates.</li>
        </ul>
        <p>For a solar street light, the panel is mounted high on a pole and is often small, so partial snow or ice at the lower frame edge can knock out a string while the rest of the panel is clear. Specify a tilt that encourages shedding without creating an excessive wind-catch area, and confirm the pole and foundation for the resulting wind load using our <a href="solar-street-light-pole-foundation-guide-2026.html">pole and foundation guide</a>. Enclosure sealing also matters when freeze–thaw cycles follow snow; see the <a href="solar-street-light-ip-ik-rating-guide-2026.html">IP and IK ratings guide</a>. General mounting sequence is covered in the <a href="solar-street-light-installation-guide.html">installation guide</a>.</p>

        <h2>5. Worked Example: 60 W LED Light at 45°N in January</h2>
        <p>The following is an illustrative engineering calculation to show the method, not a measured field result. Replace every assumption with your site's meteorological data and supplier curves before issuing a tender.</p>
        <table class="spec-table">
            <thead><tr><th>Input assumption</th><th>Value</th><th>Reasoning</th></tr></thead>
            <tbody>
                <tr><td>Average nightly LED draw</td><td>40 W × 10 h = 400 Wh</td><td>60 W fixture dimmed to a winter average to protect autonomy</td></tr>
                <tr><td>Required autonomy</td><td>2 nights = 800 Wh load</td><td>One full night plus one backup night</td></tr>
                <tr><td>Cold-temperature usable factor</td><td>0.80</td><td>Illustrative design margin; verify with cell discharge curve at design temperature</td></tr>
                <tr><td>Minimum nameplate storage</td><td>800 / 0.80 = 1,000 Wh</td><td>12.8 V × 78 Ah minimum; select 12.8 V 100 Ah (1,280 Wh) to include aging margin</td></tr>
                <tr><td>Worst-month peak sun hours</td><td>2.5 h/day</td><td>Assumed January value at 45°N; use local weather data</td></tr>
                <tr><td>Charge + snow allowance</td><td>0.72 combined</td><td>MPPT/wiring losses plus modeled snow and soiling allowance</td></tr>
                <tr><td>Required panel power</td><td>400 / (2.5 × 0.72) ≈ 222 W</td><td>Specify 250 W panel to recover two nights after a snow event</td></tr>
            </tbody>
        </table>
        <p>Notice what the arithmetic forces. At high latitude, a 60 W fixture cannot run at full output for ten hours on a small panel; winter-ready design means pairing a realistic dimming schedule with adequate storage and panel area. If the project instead requires full 60 W output with three nights of autonomy, the storage and panel both scale up substantially — and the buyer should compare that cost against hybrid grid backup rather than pretending a compact all-in-one unit can deliver it.</p>

        <h2>6. Cold-Climate Specification Checklist for Tenders</h2>
        <table class="spec-table">
            <thead><tr><th>Component</th><th>Requirement to state in the tender</th><th>Acceptance evidence</th></tr></thead>
            <tbody>
                <tr><td>Battery</td><td>LiFePO4 chemistry; usable Wh at stated minimum design temperature; 2–3 nights autonomy</td><td>Supplier discharge curve and capacity test record</td></tr>
                <tr><td>BMS / charge control</td><td>Charge inhibit below 0°C unless pack is low-temperature-charge qualified; conservative charge C-rate</td><td>BMS parameter sheet and factory test log</td></tr>
                <tr><td>Thermal design</td><td>Insulated battery enclosure; heating only where project temperature requires it, with its energy budget included</td><td>Enclosure drawing and winter power budget</td></tr>
                <tr><td>Controller</td><td>MPPT with battery temperature compensation and dimming/time profile</td><td>Controller datasheet and programmed schedule</td></tr>
                <tr><td>Panel &amp; mount</td><td>Tilt selected for snow shedding; lower edge clear of obstruction; wind load verified with pole</td><td>Mounting drawing and pole/foundation calculation</td></tr>
                <tr><td>Luminaire</td><td>IP65/IP66 sealed housing; low-temperature driver rating; dimming capability</td><td>Driver spec and IP test certificate</td></tr>
                <tr><td>Commissioning</td><td>Night burn-in, low-temperature charge check, logged cutoff threshold</td><td>Signed commissioning checklist per site</td></tr>
            </tbody>
        </table>
        <p>Browse the <a href="../category/solar-street-light.html">solar street light range</a> to compare fixture wattages and battery configurations, or <a href="../contact.html">contact Minglu Lighting</a> for a project-specific winter sizing sheet and quotation.</p>

        <h2>7. Commissioning and Winter Maintenance</h2>
        <ul>
            <li><strong>Pre-winter check:</strong> confirm the controller reads battery temperature inside the enclosure, verify the low-temperature charge cutoff setting and inspect enclosure gaskets before the first freeze.</li>
            <li><strong>Snow events:</strong> rely on passive shedding where tilt and clearance are correctly designed; follow the panel maker's rules before using any manual tool, and never scrape ice from glass.</li>
            <li><strong>After a cold spell:</strong> check whether lights dim early or fail to restart, which points to reduced usable capacity or an inhibited charge rather than a failed LED.</li>
            <li><strong>Record keeping:</strong> log ambient minimum, enclosure temperature, nightly runtime and any snow-cover duration. One winter of site data is worth more than a generic derating guess for the next tender.</li>
        </ul>

        <h2>8. Frequently Asked Questions</h2>
        <h3>Do solar street lights work in winter and snow?</h3>
        <p>Yes. Cold air improves panel conversion efficiency, but shorter days and snow cover reduce harvest. NREL's national fixed-tilt snow model found 0–16% annual loss across the continental United States and up to about 40% at some Alaskan sites; steeper tilt lowers the loss.</p>
        <h3>Can LiFePO4 batteries be charged below 0°C?</h3>
        <p>Standard graphite/LiFePO4 cells should not be charged below 0°C without a qualified low-temperature strategy. Cold charging drives lithium plating, permanent capacity loss and potential safety hazards. Require a BMS cutoff, internal heating or a low-temperature-charge qualified pack.</p>
        <h3>How much extra battery capacity does a cold-climate solar street light need?</h3>
        <p>Calculate autonomy from usable capacity at the lowest expected cell temperature, then add an aging margin. Many B2B designs apply a conservative cold derating factor and verify it with a winter or factory acceptance test rather than relying on the 25°C nameplate rating.</p>
        <h3>What panel tilt is best for snowy sites?</h3>
        <p>NREL's snow model covers tilts from 10° to 45° and shows faster shedding at steeper angles. Use a steeper tilt where snow persists, keep the panel's lower edge free of obstructions, and check pole wind load before increasing the tilted area.</p>

        <h2>9. Data Sources</h2>
        <ul class="note">
            <li>Ryberg, D. S. &amp; Freeman, J. (2017). <em>Integration, Validation, and Application of a PV Snow Coverage Model in SAM</em>, NREL/TP-6A20-68705. <a href="https://docs.nlr.gov/docs/fy17osti/68705.pdf" rel="nofollow noopener" target="_blank">docs.nlr.gov</a></li>
            <li>Petzl, M. et al. (2014). <em>Nondestructive detection, characterization, and quantification of lithium plating in commercial lithium-ion batteries</em>, Journal of Power Sources. <a href="https://sciencedirect.com/science/article/pii/S0378775313020387" rel="nofollow noopener" target="_blank">sciencedirect.com</a></li>
            <li>Rauhala, T. et al. (2019). <em>Low-temperature aging mechanisms of commercial graphite/LiFePO4 cells</em>, Journal of Energy Storage. <a href="https://sciencedirect.com/science/article/pii/S2352152X18303694" rel="nofollow noopener" target="_blank">sciencedirect.com</a></li>
            <li>Liang, J. et al. (2020). <em>Numerical analysis of capacity fading for a LiFePO4 battery under different current rates and ambient temperatures</em>, International Journal of Heat and Mass Transfer. <a href="https://sciencedirect.com/science/article/pii/S0017931020335511" rel="nofollow noopener" target="_blank">sciencedirect.com</a></li>
            <li><em>Dual-criteria framework for lithium plating assessment in graphite/LiFePO4 cells</em> (2026), ScienceDirect. <a href="https://sciencedirect.com/science/article/pii/S2352152X26041241" rel="nofollow noopener" target="_blank">sciencedirect.com</a></li>
        </ul>

        <h2>10. Conclusion</h2>
        <p>Winter-ready solar street lighting comes down to three habits: respect the 0°C charging boundary, size autonomy from cold usable capacity rather than nameplate watt-hours, and design panel tilt and site clearance for snow. Get those three right and a cold-climate fleet behaves predictably through January and for years afterward. Minglu Lighting supplies LiFePO4 solar street lights with MPPT control and configurable dimming for municipal and EPC projects across 30+ countries.</p>

        <div class="blog-article-cta">
            <h3>Planning a Cold-Climate Solar Street Light Project?</h3>
            <p>Send us your latitude, design minimum temperature, required operating hours and autonomy target. We will return a winter sizing sheet, specification clauses and a quotation within 24 hours.</p>
            <a href="../contact.html" class="btn-quote">Request a Winter Sizing Sheet</a>
        </div>
    </div>
</article>"""

a0 = raw.index('<article class="blog-article">')
a1 = raw.index('</article>', a0) + len('</article>')
raw = raw[:a0] + n(BODY) + raw[a1:]

with open(OUT, "w", encoding="utf-8", newline="") as f:
    f.write(raw)

print("WROTE", OUT, "bytes", len(raw.encode("utf-8")))
