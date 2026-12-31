#!/usr/bin/env python3
"""B5: upgrade the 12 live category pages into commercial landing pages.

Idempotent. Only touches category/*.html (excludes the canonical redirect stub
category/solar-lawn-light.html), preserves Hero / filter bar / product grid /
WhatsApp float, and fixes the shared CTA contrast and footer placeholder link.
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT_DIR = os.path.join(ROOT, 'category')
START = '<!-- B5:COMMERCIAL-START -->'
END = '<!-- B5:COMMERCIAL-END -->'

# Real catalog counts from assets/js/products-data.js
CONFIG = {
    'solar-street-light': {
        'count': 27, 'power': '30W – 200W (all-in-one and all-in-two)', 'ip': 'IP65',
        'scenarios': [
            ('Municipal roads & rural electrification', 'All-in-one poles avoid trenching and grid connection; dusk-to-dawn control with MPPT charging.', 'p134'),
            ('Parking lots & industrial parks', 'Higher lumen packages and split battery cabinets for wide-area uniformity and longer autonomy.', 'p138'),
            ('Smart monitoring & security zones', 'Camera-integrated models combine road illumination with site surveillance on one pole.', 'p137'),
        ],
        'specs': [
            ('Rated power', '30W / 50W / 60W / 80W – 100W / 80W – 200W', 'Match pole height and required lux; confirm per model.'),
            ('Battery & control', 'LiFePO4 battery options with MPPT / auto dusk-to-dawn', 'Specify required backup nights (autonomy) in your RFQ.'),
            ('Ingress protection', 'IP65 (per catalog specifications)', 'Confirm IK rating and salt-spray requirement for coastal sites.'),
            ('Configurations', 'All-in-one and all-in-two (split) solar street lights', 'Split designs ease battery service on large municipal rolls.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'Project-specific test reports available on request.'),
        ],
        'faq': [
            ('What information do you need to quote a solar street light project?', 'Share project location, road width and pole height, required operating hours per night, backup days, quantity, and any certification or IK/IP requirements. We then propose models and a formal quotation.'),
            ('Do you supply all-in-one and split (all-in-two) systems?', 'Yes. The 27-model solar street light range covers both integrated all-in-one units and split configurations with separate battery and panel mounting.'),
            ('Can you support OEM branding and project-specific optics?', 'OEM/ODM support covers housing finish, logo, label, packaging, and optic or control options subject to order volume. Send your drawing or specification for engineering review.'),
        ],
        'guides': ['how-to-choose-solar-street-lights', 'solar-street-light-price-guide-2026', 'solar-street-light-wholesale-import-guide-2026'],
        'related': ['solar-flood-light', 'led-street-light'],
    },
    'led-high-bay-light': {
        'count': 4, 'power': '100W – 200W', 'ip': 'IP65',
        'scenarios': [
            ('Warehouse aisles & racking', 'UFO and linear high bay formats deliver uniform vertical illuminance for picking and safety compliance.', 'p145'),
            ('Factories & production lines', 'IP65 housings handle dust and washdown zones while reducing legacy HID maintenance.', 'p133'),
            ('Sports courts & indoor arenas', 'High-lumen optics suit basketball, tennis and badminton court lighting layouts.', 'p132'),
        ],
        'specs': [
            ('Rated power', '100W / 150W / 200W', 'Select by mounting height and target lux; see spacing guide.'),
            ('Housing style', 'UFO and GP linear high bay designs', 'UFO for point-array layouts; linear for continuous aisle runs.'),
            ('Ingress protection', 'IP65 (per catalog specifications)', 'Confirm ambient temperature and chemical exposure for heavy industry.'),
            ('Compliance', 'CE, RoHS, ISO 9001 quality system', 'Provide local electrical and photometric standards in your inquiry.'),
            ('Project support', 'Layout calculation and OEM/ODM options', 'Share ceiling height, grid spacing and reflectance for a proposal.'),
        ],
        'faq': [
            ('How do I select wattage and quantity for a warehouse lighting retrofit?', 'Start with mounting height, aisle width, target lux and the existing fixture count. Our engineering team can prepare a layout and lumen calculation before quotation.'),
            ('Do you offer UFO and linear high bay lights?', 'Yes. Both UFO and GP linear styles are available in the high bay range, including IP65 outdoor-grade models.'),
            ('Can fixtures be supplied with project certifications and private labeling?', 'We manufacture under ISO 9001 with CE and RoHS compliance. Private label, label files and packaging customization are available for B2B orders.'),
        ],
        'guides': ['led-high-bay-light-buying-guide-2026', 'led-high-bay-light-spacing-guide-2026', 'ufo-vs-linear-led-high-bay-light-2026'],
        'related': ['led-flood-light', 'led-street-light'],
    },
    'led-flood-light': {
        'count': 12, 'power': '50W – 1000W', 'ip': 'IP66',
        'scenarios': [
            ('Stadiums & sports fields', 'High-lumen 150 lm/W modules and wide beam options for uniform field illumination.', 'p120'),
            ('Tunnels & infrastructure', 'IP66 waterproof housings rated for continuous duty in demanding outdoor environments.', 'p118'),
            ('Perimeter security & building facades', 'Adjustable wall-mount and COB flood fixtures for directional area lighting.', 'p119'),
        ],
        'specs': [
            ('Rated power', '50W / 100W / 120W / 150W / 200W / 250W / 300W / 1000W', 'Confirm exact model availability for high-power orders.'),
            ('Efficacy & color temperature', 'Up to 150 lm/W; 6000K daylight white options', 'Other CCT options available on request.'),
            ('Ingress protection', 'IP66 (per catalog specifications)', 'Suitable for exposed outdoor and tunnel installations.'),
            ('Voltage', 'AC85–265V options', 'Confirm local grid voltage and surge protection needs.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'Beam-angle and photometric data available per model.'),
        ],
        'faq': [
            ('Which beam angle should I specify for a flood light project?', 'Narrow beams suit long-distance facade or signage lighting; wide beams cover yards and fields. Send mounting height and throw distance and we will recommend optics.'),
            ('Can Minglu replace existing metal halide or halogen floodlights?', 'Yes. We can match lumen output and mounting pattern for retrofit projects and provide a wattage comparison before quoting.'),
            ('What is the minimum order quantity for LED flood lights?', 'MOQ depends on model and customization. Send your target quantity and we will confirm pricing, lead time and shipping terms.'),
        ],
        'guides': ['led-flood-light-buying-guide-2026', 'led-flood-light-beam-angle-guide', 'led-flood-light-retrofit-halogen-metal-halide-2026'],
        'related': ['solar-flood-light', 'led-high-bay-light'],
    },
    'led-street-light': {
        'count': 8, 'power': '50W – 300W (selected models up to 1000W)', 'ip': 'IP65',
        'scenarios': [
            ('Urban roads & highways', 'Modular SMD street lanterns with 60W–300W options for roadway uniformity.', 'p112'),
            ('Parking lots & shoebox areas', 'DLC/ETL-listed shoebox style fixtures for commercial site owners.', 'p109'),
            ('HPS / metal halide retrofits', 'Direct replacement LED heads with 5-year warranty on listed models.', 'p107'),
        ],
        'specs': [
            ('Rated power', '50W / 60W / 100W / 150W / 200W / 250W / 300W', 'Selected high-power models reach 500W–1000W.'),
            ('Construction', 'Modular SMD LED street light heads and shoebox fixtures', 'Modular build simplifies field service.'),
            ('Ingress protection', 'IP65 (per catalog specifications)', 'Confirm surge protection and operating temperature.'),
            ('Warranty', '5 years on listed models', 'Confirm exact warranty terms on the product datasheet.'),
            ('Certifications', 'CE, RoHS, ISO 9001; DLC/ETL options on selected models', 'Provide project compliance list with your inquiry.'),
        ],
        'faq': [
            ('Do your LED street lights support North American DLC / ETL requirements?', 'Selected shoebox models are listed with DLC/ETL/CETL. Share your utility rebate or specification sheet so we can match the exact model.'),
            ('How do I choose between 100W, 150W and 200W street lights?', 'Base the choice on pole height, mounting height, spacing and target lux. We can run a layout check against your road cross-section.'),
            ('Can you provide OEM labeling and project documentation?', 'Yes. We support private label, photometric files and shipment documentation for contractor and distributor orders.'),
        ],
        'guides': ['led-street-light-buying-guide-2026', 'led-street-light-wattage-guide', 'led-street-light-retrofit-hps-metal-halide-2026'],
        'related': ['solar-street-light', 'led-flood-light'],
    },
    'solar-garden-light': {
        'count': 14, 'power': 'Low-watt solar landscape fixtures', 'ip': 'IP65 / IP68',
        'scenarios': [
            ('Garden pathways & walkways', 'Low-profile lawn and path lights outline walkways without trenching or mains wiring.', 'p78'),
            ('Landscape accents & planting beds', 'Spot and ground lights highlight trees, facade edges and landscape features.', 'p63'),
            ('Community & resort landscaping', 'Bulk landscape packages with consistent color temperature and battery performance.', 'p153'),
        ],
        'specs': [
            ('Fixture types', 'Solar lawn lights, spot lights, ground and buried lights', 'Select by mounting method: stake, surface or in-ground.'),
            ('Ingress protection', 'IP65 / IP68 depending on model', 'IP68 buried models suit ground and wet-zone installation.'),
            ('Power & control', 'Integrated solar panel, rechargeable battery, automatic dusk-to-dawn', 'Confirm runtime and backup nights before bulk order.'),
            ('Applications', 'Garden, patio, pathway, driveway, lawn', 'See spacing guide for uniform path illumination.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'Color temperature and finish options available per model.'),
        ],
        'faq': [
            ('How should solar garden lights be spaced along a pathway?', 'Spacing depends on fixture lumen output, path width and surrounding ambient light. Our garden light spacing guide gives layout rules, and we can review your site plan.'),
            ('Do these lights work without wiring or an electrician?', 'Yes. Each unit charges by day and turns on automatically at dusk, so installation is a simple ground stake or surface mount.'),
            ('Can you customize color temperature, finish or packaging for landscape projects?', 'OEM/ODM options include finish, label and carton design for distributor and landscaping contractor orders.'),
        ],
        'guides': ['solar-garden-light-spacing-guide-2026', 'commercial-solar-garden-light-buyers-guide', 'solar-garden-lights-vs-low-voltage-landscape-lighting-2026'],
        'related': ['solar-yard-light', 'solar-pillar-light'],
    },
    'solar-flood-light': {
        'count': 2, 'power': '100W – 200W', 'ip': 'IP65',
        'scenarios': [
            ('Area & security lighting', 'High-lumen solar flood fixtures illuminate yards, gates and perimeters off-grid.', 'p97'),
            ('Sports fields & outdoor courts', 'High-capacity battery and panel packages for evening play without grid supply.', 'p58'),
        ],
        'specs': [
            ('Rated power', '100W – 200W (per catalog specifications)', 'Confirm lumen output and coverage area per model.'),
            ('Battery & control', 'LiFePO4 battery with MPPT control on listed models', 'Specify required backup nights and winter daylight factor.'),
            ('Ingress protection', 'IP65 (per catalog specifications)', 'Confirm mounting height and wind load for pole or wall install.'),
            ('Sensor options', 'Motion sensor and dusk-to-dawn options', 'Motion sensing extends runtime on security applications.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'Datasheets available for project submittals.'),
        ],
        'faq': [
            ('How many backup nights can a solar flood light provide?', 'Autonomy depends on battery capacity, nightly operating hours and local peak sun hours. Tell us your location and required runtime and we will size the battery and panel.'),
            ('Are motion sensors and dusk-to-dawn control available?', 'Yes, listed models support motion sensing and automatic dusk-to-dawn operation to conserve battery charge.'),
            ('Can Minglu supply a complete solar flood lighting package for a project?', 'We supply fixtures, panels, batteries and mounting hardware as a matched package, with quotation support for contractors and distributors.'),
        ],
        'guides': ['solar-flood-light-buying-guide-2026', 'solar-flood-light-battery-autonomy-guide-2026', 'led-flood-light-vs-solar-flood-light'],
        'related': ['led-flood-light', 'solar-street-light'],
    },
    'solar-yard-light': {
        'count': 9, 'power': '40W – 50W', 'ip': 'IP65',
        'scenarios': [
            ('Parks & residential communities', 'Functional area lighting for shared yards and common grounds without civil wiring work.', 'p55'),
            ('Resorts & commercial campuses', 'Coordinated decorative and functional fixtures across paths and open lawns.', 'p65'),
            ('Driveways & outdoor gathering areas', 'Dusk-to-dawn operation with higher output than decorative path lights.', 'p70'),
        ],
        'specs': [
            ('Rated power', '40W – 50W options', 'Suited to wider yard coverage than low-watt garden path lights.'),
            ('Ingress protection', 'IP65 (per catalog specifications)', 'Confirm installation height and exposure conditions.'),
            ('Control', 'Solar charging with automatic dusk-to-dawn operation', 'Specify backup nights for cloudy or high-latitude sites.'),
            ('Fixture styles', 'Multiple SG-series decorative and functional housings', 'Ask for the model sheet to compare dimensions and finish.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'OEM finish and packaging available for volume orders.'),
        ],
        'faq': [
            ('What is the difference between solar yard lights and solar garden lights?', 'Yard lights are typically higher-output functional fixtures (40W–50W in this range) for open common areas, while garden lights are lower-profile decorative path and landscape units.'),
            ('Can solar yard lights replace wired landscape lighting?', 'In many parks, resorts and residential communities yes, because no trenching or mains supply is needed. Run an autonomy check against your nightly hours first.'),
            ('Do you offer bulk pricing for property developers and distributors?', 'Yes. Send quantity, destination country and target specification for a project quotation and lead time.'),
        ],
        'guides': ['commercial-solar-garden-light-buyers-guide', 'solar-garden-light-spacing-guide-2026'],
        'related': ['solar-garden-light', 'solar-pillar-light'],
    },
    'solar-pillar-light': {
        'count': 9, 'power': '5W / 8W', 'ip': 'IP65',
        'scenarios': [
            ('Gate posts & driveway entrances', 'Cap-mounted lanterns mark entrances with warm 3000K light and no wiring.', 'p89'),
            ('Fence & perimeter pillars', 'Weather-resistant housings for repeated posts along boundary walls.', 'p91'),
            ('Courtyards & garden architecture', 'Consistent warm-white accent across pillars and deck edges.', 'p94'),
        ],
        'specs': [
            ('Rated power', '5W / 8W', 'Select by pillar size and desired accent brightness.'),
            ('Color temperature', '3000K warm white options', 'Confirm CCT availability for each SG-series model.'),
            ('Ingress protection', 'IP65 (per catalog specifications)', 'Suitable for exposed outdoor pillar and gate installations.'),
            ('Mounting', 'Post-cap and pillar-top styles', 'Provide post dimensions to confirm fit.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'OEM finish and carton labeling available.'),
        ],
        'faq': [
            ('How do I confirm a solar pillar light fits my gate post?', 'Send the post width and cap dimensions. We will match the SG-series base size and confirm mounting before quoting.'),
            ('Are warm-white options available?', 'Yes, 3000K warm white is listed on models in this range; confirm exact CCT on the selected model datasheet.'),
            ('Can these be ordered in matched sets for a perimeter project?', 'Yes. We can quote matched quantities with consistent finish and color temperature across all pillars.'),
        ],
        'guides': ['solar-garden-light-spacing-guide-2026', 'solar-street-light-ip-ik-rating-guide-2026'],
        'related': ['solar-wall-light', 'solar-garden-light'],
    },
    'solar-wall-light': {
        'count': 3, 'power': 'Model-dependent (see datasheets)', 'ip': 'Confirm per model',
        'scenarios': [
            ('Building exteriors & courtyards', 'Wall-mounted solar luminaires add facade and entry illumination without wiring.', 'p142'),
            ('Garage & fence security', 'Motion-sensing options deter unwanted access around perimeter walls.', 'p31'),
            ('Outdoor utility areas', 'Dusk-to-dawn operation for walkways, storage yards and service doors.', 'p143'),
        ],
        'specs': [
            ('Fixture types', 'SG-2, TX-07 and SW-1 wall-mounted models', 'Compare size, beam spread and sensor layout on the model sheet.'),
            ('Control', 'Motion sensor and dusk-to-dawn options', 'Confirm sensor range and nightly runtime with engineering.'),
            ('Ingress protection', 'Confirm IP rating on the selected model datasheet', 'Required for exposed coastal or washdown locations.'),
            ('Mounting', 'Exterior wall and fence mounting', 'Provide wall orientation and shading notes for panel sizing.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'Datasheets available for project submittals.'),
        ],
        'faq': [
            ('Will a solar wall light charge if mounted in shade?', 'Panel exposure matters. Share wall orientation and nearby obstructions so we can suggest a model or separate-panel arrangement.'),
            ('Do you offer motion sensor wall lights?', 'Motion sensor and dusk-to-dawn control options are available on selected solar wall models.'),
            ('Can I order a mixed carton of wall light models?', 'Mixed models are possible for project orders. Send target quantities and we will confirm packing and pricing.'),
        ],
        'guides': ['solar-flood-light-buying-guide-2026', 'solar-street-light-ip-ik-rating-guide-2026'],
        'related': ['solar-pillar-light', 'solar-flood-light'],
    },
    'solar-light-tower': {
        'count': 2, 'power': 'High-power portable units (see datasheets)', 'ip': 'Confirm per model',
        'scenarios': [
            ('Construction sites', 'Rapid-deployment temporary lighting for night shifts and remote worksites.', 'p98'),
            ('Events & emergency response', 'Mobile area lighting where grid power is unavailable or unreliable.', 'p154'),
        ],
        'specs': [
            ('Models', 'Solar light tower and XY-350', 'Confirm mast height, lumen output and runtime per model.'),
            ('Power source', 'Integrated solar charging with battery storage', 'Specify nightly operating hours and site solar conditions.'),
            ('Deployment', 'Portable / towable configurations', 'Confirm transport and site access requirements.'),
            ('Applications', 'Construction, events, emergency lighting', 'Ask for a site-specific equipment proposal.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'Documentation available for tender submissions.'),
        ],
        'faq': [
            ('Can a solar light tower run through the night without a generator?', 'Runtime depends on battery capacity, lamp load and local sun hours. Share nightly hours and location so we can verify autonomy.'),
            ('What information is needed for a light tower quotation?', 'Provide quantity, required mast height, area to illuminate, nightly runtime, and delivery destination.'),
            ('Do you support OEM branding and tender documentation?', 'Yes. We provide product documentation and can discuss branding and customization for B2B orders.'),
        ],
        'guides': ['solar-flood-light-battery-autonomy-guide-2026', 'future-of-solar-municipal-lighting-2026'],
        'related': ['solar-flood-light', 'led-flood-light'],
    },
    'solar-strip-light': {
        'count': 3, 'power': 'Model-dependent (see datasheets)', 'ip': 'IP65',
        'scenarios': [
            ('Decorative outdoor accents', 'Flexible solar LED strips for balconies, railings and landscape edging.', 'p96'),
            ('RGB ambient lighting', 'Color-changing strip option for hospitality and leisure spaces.', 'p147'),
        ],
        'specs': [
            ('Fixture types', 'Solar strip light and RGB strip light', 'Select single-color or RGB version by application.'),
            ('Ingress protection', 'IP65 on listed models', 'Confirm exposure level before outdoor installation.'),
            ('Control', 'Solar charging with automatic dusk operation', 'Confirm runtime and controller functions per model.'),
            ('Applications', 'Decorative and ambient outdoor lighting', 'Provide length and mounting surface for a proposal.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'Packaging and label customization available.'),
        ],
        'faq': [
            ('Are RGB solar strip lights available?', 'Yes, an RGB model is listed in this category. Confirm length, controller and IP rating on the product page.'),
            ('Can solar strip lights be used outdoors year-round?', 'Listed models carry IP65 protection; confirm local weather exposure and installation method with our team.'),
            ('What quantity should I specify for a decorative lighting order?', 'Send total run length or quantity and target market, and we will propose model, packing and lead time.'),
        ],
        'guides': ['solar-garden-lights-vs-low-voltage-landscape-lighting-2026'],
        'related': ['solar-garden-light', 'solar-wall-light'],
    },
    'solar-table-chair': {
        'count': 3, 'power': 'Integrated solar lighting (see datasheets)', 'ip': 'Confirm per model',
        'scenarios': [
            ('Cafes & hospitality terraces', 'Solar chairs and tables with built-in lighting for evening seating areas.', 'p149'),
            ('Resorts & parks', 'Weather-resistant outdoor furniture sets that combine seating and ambient light.', 'p150'),
        ],
        'specs': [
            ('Models', 'Solar table SS-2202; solar chairs SS-2302 / SS-2303', 'Ask for dimensional and material sheets before tender.'),
            ('Lighting', 'Integrated solar-powered illumination', 'Confirm color temperature and nightly runtime per model.'),
            ('Materials', 'Weather-resistant outdoor construction', 'Confirm UV and corrosion requirements for your market.'),
            ('Applications', 'Cafes, resorts, parks and patios', 'Suitable for bulk hospitality and landscape procurement.'),
            ('Certifications', 'CE, RoHS, ISO 9001 factory quality system', 'OEM branding and carton options available.'),
        ],
        'faq': [
            ('Can the solar table and chair models be ordered as matched sets?', 'Yes. Tell us the target mix of tables and chairs and we will quote them as a project package.'),
            ('Does the built-in light turn on automatically at dusk?', 'Integrated solar lighting is designed for automatic evening operation; confirm exact control spec on the selected model.'),
            ('Do you support hospitality project branding or custom finishes?', 'OEM/ODM options can be discussed for volume orders. Send your reference image or specification.'),
        ],
        'guides': ['commercial-solar-garden-light-buyers-guide'],
        'related': ['solar-garden-light', 'solar-yard-light'],
    },
}

TDK_OVERRIDES = {
    'led-high-bay-light': (
        'LED High Bay Lights for Warehouses | Minglu',
        'IP65 UFO and linear LED high bay lights (100W-200W) for warehouses and factories. CE, RoHS, ISO 9001; OEM/ODM quoting. Contact Minglu.'
    ),
    'solar-yard-light': (
        'Solar Yard Lights 40W-50W Manufacturer | Minglu',
        'Solar yard lights for parks, resorts and residential communities. 40W-50W IP65 models with automatic dusk-to-dawn control. Request a Minglu project quote.'
    ),
    'solar-flood-light': (
        'Solar Flood Lights 100W-200W | Minglu',
        'Solar flood lights (100W-200W, IP65) for area lighting, sports fields and security. LiFePO4 battery autonomy and motion sensor options. Get a quote.'
    ),
}

STYLE = """<style id="b5-style">
.b5-wrap{margin-top:56px;display:flex;flex-direction:column;gap:36px}
.b5-block{background:rgba(15,23,42,.72);border:1px solid rgba(255,255,255,.08);border-radius:16px;padding:36px}
.b5-block h2{font-size:1.45rem;font-weight:800;color:#f1f5f9;margin-bottom:8px;letter-spacing:-.01em}
.b5-intro{font-size:.92rem;color:#94a3b8;margin-bottom:24px;max-width:820px}
.b5-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:18px}
.b5-card{background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.07);border-radius:12px;padding:22px}
.b5-card h3{font-size:1.02rem;color:#4ade80;margin-bottom:10px;font-weight:700}
.b5-card p{font-size:.88rem;color:#cbd5e1;line-height:1.6;margin-bottom:14px}
.b5-card a{font-size:.85rem;font-weight:600;color:#4ade80;text-decoration:none}
.b5-card a:hover{text-decoration:underline}
.b5-table-scroll{overflow-x:auto}
.b5-table{width:100%;border-collapse:collapse;font-size:.88rem;min-width:620px}
.b5-table th,.b5-table td{text-align:left;padding:12px 14px;border-bottom:1px solid rgba(255,255,255,.08);vertical-align:top}
.b5-table th{color:#4ade80;font-weight:700;background:rgba(34,197,94,.06)}
.b5-table td{color:#cbd5e1}
.b5-table td:first-child{color:#f1f5f9;font-weight:600;white-space:nowrap}
.b5-copy{color:#cbd5e1;font-size:.92rem;line-height:1.75}
.b5-list{margin:14px 0 0 20px;color:#cbd5e1;font-size:.9rem;line-height:1.8}
.b5-faq{display:flex;flex-direction:column;gap:12px}
.b5-faq details{background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.07);border-radius:10px;padding:14px 18px}
.b5-faq summary{cursor:pointer;color:#f1f5f9;font-weight:650;font-size:.95rem}
.b5-faq details p{margin-top:10px;color:#cbd5e1;font-size:.88rem;line-height:1.7}
.b5-links{list-style:none;display:flex;flex-wrap:wrap;gap:12px;margin-top:18px}
.b5-links a{display:inline-block;padding:9px 16px;border-radius:50px;border:1px solid rgba(74,222,128,.3);color:#4ade80;font-size:.85rem;font-weight:600;text-decoration:none}
.b5-links a:hover{background:rgba(34,197,94,.12)}
@media(max-width:768px){.b5-block{padding:24px 18px}.b5-block h2{font-size:1.25rem}}
</style>"""


def esc(s):
    return html.escape(s, quote=True)


def build_blocks(slug, cfg):
    name = slug.replace('-', ' ').title()
    cta_line = ('Typical B2B procurement scenarios and recommended models across the '
                '%d-model %s range.' % (cfg['count'], name.lower()))
    scenarios = []
    for title, body, pid in cfg['scenarios']:
        scenarios.append(
            '<div class="b5-card"><h3>%s</h3><p>%s</p>'
            '<a href="../product/%s.html">View recommended model &rarr;</a></div>'
            % (esc(title), esc(body), esc(pid))
        )
    rows = []
    for label, value, note in cfg['specs']:
        rows.append('<tr><td>%s</td><td>%s</td><td>%s</td></tr>'
                    % (esc(label), esc(value), esc(note)))
    faqs = []
    for q, a in cfg['faq']:
        faqs.append('<details><summary>%s</summary><p>%s</p></details>' % (esc(q), esc(a)))
    links = []
    for g in cfg['guides']:
        bpath = os.path.join(ROOT, 'blog', g + '.html')
        bt = ''
        with open(bpath, 'r', encoding='utf-8', errors='ignore') as bf:
            bm = re.search(r'<title>(.*?)</title>', bf.read(), re.S)
            if bm:
                bt = re.sub(r'\s*\|\s*Minglu.*$', '', bm.group(1)).strip()
        links.append('<li><a href="../blog/%s.html">Guide: %s</a></li>'
                     % (esc(g), esc(bt or g.replace('-', ' ').title())))
    for c in cfg['related']:
        links.append('<li><a href="%s.html">Category: %s</a></li>'
                     % (esc(c), esc(c.replace('-', ' ').title())))

    return '\n'.join([
        START,
        '<div class="b5-wrap">',
        '<section class="b5-block"><h2>Applications &amp; Buyer Scenarios</h2>',
        '<p class="b5-intro">%s</p>' % esc(cta_line),
        '<div class="b5-cards">%s</div></section>' % ''.join(scenarios),
        '<section class="b5-block"><h2>Specification &amp; Selection Matrix</h2>',
        '<p class="b5-intro">Key parameters to confirm before issuing an RFQ. Values reflect the current Minglu catalog; final configuration is confirmed per model.</p>',
        '<div class="b5-table-scroll"><table class="b5-table"><thead><tr><th>Parameter</th><th>Catalog range / options</th><th>Selection note</th></tr></thead><tbody>%s</tbody></table></div></section>' % ''.join(rows),
        '<section class="b5-block"><h2>Compliance, Warranty &amp; OEM/ODM</h2>',
        '<p class="b5-copy">Minglu Lighting manufactures %s products under an ISO 9001 quality system with CE and RoHS compliance. '
        'Ingress protection, warranty period and photometric data vary by model and are confirmed on the product datasheet before order confirmation. '
        'B2B buyers can request spec sheets, test reports, installation guidance and project quotations.</p>' % esc(name.lower()),
        '<ul class="b5-list">'
        '<li>Quality &amp; compliance: ISO 9001 factory system; CE / RoHS documentation available on request.</li>'
        '<li>OEM/ODM: housing finish, logo, label, packaging and selected optical or control options subject to order volume.</li>'
        '<li>Quotation inputs: quantity, destination country, application layout, target hours per night and any local certification requirements.</li>'
        '<li>Commercial terms: MOQ, lead time, Incoterms and warranty are confirmed in the formal quotation.</li>'
        '</ul></section>',
        '<section class="b5-block"><h2>Buying FAQ</h2><div class="b5-faq">%s</div></section>' % ''.join(faqs),
        '<section class="b5-block"><h2>Related Guides &amp; Categories</h2>',
        '<p class="b5-intro">Deep-dive selection guides and adjacent product categories for %s buyers.</p>' % esc(name.lower()),
        '<ul class="b5-links">%s</ul></section>' % ''.join(links),
        '</div>',
        END,
    ])


def build_faq_ld(cfg):
    return ('<script type="application/ld+json" id="b5FaqLd">\n'
            + json.dumps({
                '@context': 'https://schema.org',
                '@type': 'FAQPage',
                'mainEntity': [
                    {'@type': 'Question', 'name': q,
                     'acceptedAnswer': {'@type': 'Answer', 'text': a}}
                    for q, a in cfg['faq']
                ],
            }, ensure_ascii=False, indent=2)
            + '\n</script>')


def upgrade(path, slug):
    cfg = CONFIG[slug]
    with open(path, 'r', encoding='utf-8', newline='') as f:
        s = f.read()
    nl = '\r\n' if '\r\n' in s else '\n'

    # remove any previous B5 injection for idempotency
    s = re.sub(re.escape(START) + r'.*?' + re.escape(END) + r'\s*', '', s, flags=re.S)
    s = re.sub(r'<style id="b5-style">.*?</style>\s*', '', s, flags=re.S)
    s = re.sub(r'<script type="application/ld\+json" id="b5FaqLd">.*?</script>\s*', '', s, flags=re.S)

    # 1. style + FAQ JSON-LD in head
    inject = STYLE.replace('\n', nl) + nl + build_faq_ld(cfg).replace('\n', nl)
    assert '</head>' in s, path
    s = s.replace('</head>', inject + nl + '</head>', 1)

    # 2. commercial content before the shared quote CTA
    anchor = '<div style="text-align:center;margin-top:48px;'
    assert anchor in s, path
    blocks = build_blocks(slug, cfg).replace('\n', nl)
    s = s.replace(anchor, blocks + nl + nl + anchor, 1)

    # 3. keep the CTA title dark on its pale green panel; only update fixed MOQ wording
    s = s.replace('color:#f1f5f9;font-size:1.25rem;', 'color:#0f172a;font-size:1.25rem;')
    s = s.replace('Contact us for competitive pricing, spec sheets, and lead times. Flexible MOQ starting from 10 units.',
                  'Contact us for competitive pricing, spec sheets, and lead times. MOQ and delivery terms are confirmed in your formal quotation.')

    # 4. fix footer placeholder link
    s = re.sub(r'<a href="#">(Address: [^<]+)</a>', r'<span>\1</span>', s)

    # 5. TDK overrides for the 3 pages whose descriptions were misaligned
    if slug in TDK_OVERRIDES:
        title, desc = TDK_OVERRIDES[slug]
        s = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(title), s, count=1, flags=re.S)
        s = re.sub(r'(<meta name="description" content=")[^"]*(">)',
                   lambda m: m.group(1) + esc(desc) + m.group(2), s, count=1)
        s = re.sub(r'(<meta property="og:description" content=")[^"]*(">)',
                   lambda m: m.group(1) + esc(desc) + m.group(2), s, count=1)
        s = re.sub(r'(<meta name="twitter:description" content=")[^"]*(">)',
                   lambda m: m.group(1) + esc(desc) + m.group(2), s, count=1)
        # og/twitter titles stay aligned with title
        s = re.sub(r'(<meta property="og:title" content=")[^"]*(">)',
                   lambda m: m.group(1) + esc(title) + m.group(2), s, count=1)
        s = re.sub(r'(<meta name="twitter:title" content=")[^"]*(">)',
                   lambda m: m.group(1) + esc(title) + m.group(2), s, count=1)

    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    return len(s)


def main():
    # validate internal links used in config
    for slug, cfg in CONFIG.items():
        for g in cfg['guides']:
            assert os.path.isfile(os.path.join(ROOT, 'blog', g + '.html')), 'missing blog: ' + g
        for r in cfg['related']:
            assert os.path.isfile(os.path.join(ROOT, 'category', r + '.html')), 'missing category: ' + r
        for _, _, pid in cfg['scenarios']:
            assert os.path.isfile(os.path.join(ROOT, 'product', pid + '.html')), 'missing product: ' + pid

    for slug in sorted(CONFIG):
        path = os.path.join(CAT_DIR, slug + '.html')
        assert os.path.isfile(path), 'missing category: ' + slug
        size = upgrade(path, slug)
        print('UPGRADED %-24s %7d bytes' % (slug + '.html', size))
    print('Total: %d category pages upgraded.' % len(CONFIG))


if __name__ == '__main__':
    main()
