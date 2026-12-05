# -*- coding: utf-8 -*-
"""Generate Minglu-Lighting high-quality lead sheet (Batch003, 2026-08-27).
Region mix: Philippines 3 / Middle East 4 / Africa 3.
All leads are NEW vs Batch001 (2026-08-04) and Batch002 (2026-08-07).
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = r"E:\WorkBuddy\minglu-lighting\marketing\Minglu-Leads-Batch003-2026-08-27.xlsx"

# ---------- Top 10 ----------
# fields: rank, company, region, country, city, biz_type, year, scale,
#         match, import_signal, whatsapp, email, website, contact, profile, score, source, notes
LEADS = [
    (1, "VMAX LIGHTING UAE", "Middle East", "UAE", "Dubai",
     "Distributor / Stockist / Project Supplier", "2007", "1,001-5,000 (LinkedIn); 20+ overseas centers",
     "Solar Garden Light, Solar Wall Light, Solar Street Light (project)",
     "Importer-distributor; holds CN brands VMAX/MODI; UAE ready stock, bulk wholesale",
     "+971 55 211 1773", "info@uc-lighting.com", "vmaxhome.ae / uc-lighting.com",
     "Sales team (bulk inquiry form)",
     "Largest commercial lighting operator in Middle East; UAE warehouses + Al Ain/Abu Dhabi branches; wholesale to retailers, contractors, resellers",
     9.0, "vmaxhome.ae; linkedin.com/company/vmax-lighting-uae; contactout.com",
     "Bulk WhatsApp inquiry page live; number from ContactOut. CN-origin brands but UAE-local stockist = strong bulk buyer. Verify wa.me before outreach."),
    (2, "Eco Shift Corporation", "Philippines", "Philippines", "Mandaluyong (Metro Manila)",
     "LED Manufacturer + Importer", "2011", "51-500 employees",
     "Solar Street Light, Solar Flood Light, LED Street Light",
     "Imports LED fixtures/components; works with global innovative manufacturers; sells solar street/flood",
     "+63 917 888 0722", "customerservice@ecoshiftcorp.com", "ecoshiftcorp.com",
     "Emerson Tan (Manager); Sales",
     "Proud Filipino LED maker, aims to be largest LED supplier in PH; strong LGU/barangay street-light projects; 50,000h+ product focus",
     9.0, "ecoshiftcorp.com; businesslist.ph; solar-get.com",
     "Mobile is WhatsApp-capable. Targets gov LGUs = recurring volume. Local manufacturer-importer, not a CN subsidiary."),
    (3, "Wilkins Engineering Limited", "Africa", "Ghana", "Accra",
     "EPC / System Integrator / Importer", "Est. oldest local EPC", "SME, Accra+Kumasi engineers",
     "Solar Street Light (galvanized pole + Li battery)",
     "Imports solar street-light systems for gov/World Bank/donor projects",
     "+233 577 887 838", "sales@wilkinsengineering.com", "wilkinsengineering.com",
     "Sales Manager",
     "One of the oldest solar & power EPCs in Ghana; World Bank-compliant; delivered 200+ street lights (Kumasi, gov partnership)",
     8.8, "wilkinsengineering.com; sunlurio.com; greenbuildingafrica.co.za; jinkosolar.com",
     "Mobile from company profile PDF. Donor-funded = lower payment risk, larger lots. Local Ghanaian EPC, not CN."),
    (4, "Truelite Energy Innovations", "Middle East", "UAE", "Dubai (Al Quoz 4)",
     "Manufacturer / Wholesale Supplier / Importer", "2007 (US-incorporated)", "Global, 100k+ installations, 20+ countries",
     "Solar Street Light, Solar Garden Light, Solar Flood Light, LED Street Light",
     "Imports from CN factories (Zhuhai); distributor across MENA; ISO-certified facilities",
     "+971 4 388 3377 (landline)", "info@truelite.us", "truelitesolar.com",
     "Sales Office Dubai",
     "Pioneer smart integrated solar lighting; 100k+ installations in 100+ countries; TEP partner network; 12 global patents",
     8.7, "truelitesolar.com; grnled.com; emsolargroup.com",
     "Tel is landline; WhatsApp not published on site. Send email + ask WA on first contact. Strong MENA importer."),
    (5, "Translight Solar Limited", "Africa", "Ghana", "Accra (East Legon)",
     "Solar EPC / Retail-Commercial Supplier", "2015", "25 (RocketReach); 200+ jobs created",
     "Solar Street Light, Solar Flood Light (via systems)",
     "Imports solar components/systems for residential+commercial",
     "+233 504 249 229", "info@translightsolar.com", "translightsolar.com",
     "Robert Kojo Orhin (Sales & Mktg Mgr)",
     "Ghana's leading solar provider; 2,500+ systems, 7MW installed; clients Melcom, Ashesi Univ; Energy Commission certified",
     8.6, "translightsolar.com; enfsolar.com; rocketreach.co",
     "Mobile from ENF Solar. Leading local brand, growing B2B/commercial = good street-light volume."),
    (6, "Flaretech Solar Technology", "Philippines", "Philippines", "Marikina (Manila/Cebu/Davao)",
     "Solar Assembler / Installer / Importer", "~2017 (7+ yrs)", "50+ staff, 300+ projects",
     "Solar Street Light (10-100W integrated), Solar Flood Light (30-300W)",
     "Imports inverters (Growatt) + solar LED components; locally designs/assembles",
     "+63 917 708 6297", "flaretech.cebu@philsilkroad.com", "flaretechsolartechnology.com",
     "Sales (Manila/Cebu/Davao branches)",
     "Philippines' first locally produced solar LED lights by Filipino engineers; LGU + corporate projects; lifetime after-sales",
     8.5, "flaretechsolartechnology.com; ofphilippines.com; enfsolar.com",
     "Mobile is WhatsApp-capable. Local brand, LGU pipeline = recurring import need."),
    (7, "Luxury Light Fittings & Fixtures Trading L.L.C", "Middle East", "UAE", "Dubai / Abu Dhabi",
     "Lighting Trader / Retailer (importer)", "1980 (Syria/Lebanon); UAE 2013", "201-500; 1600+ SKU, 100k clients",
     "Solar Garden Light, Solar Street Light, Solar Wall Light",
     "Imports best global lighting brands; solar lights in range",
     "+971 52 832 4620", "leah@luxurylight.ae", "luxurylight.ae",
     "Leah Arazas (Admin & Sales); Jessa Lajara (Sales Rep)",
     "Long-established lighting trader; branches Deira, DragonMart2, Capital Mall Abu Dhabi, Sharjah wh; 3-yr warranty",
     8.5, "luxurylight.ae; localemirates.com; complore.org",
     "WhatsApp from localemirates/2gis. Regional trader with multi-branch stock = solid B2B buyer."),
    (8, "Solar Hub PH", "Philippines", "Philippines", "Cagayan de Oro",
     "Solar Solutions Distributor / Reseller", "n/a", "SME, nationwide delivery",
     "Solar Street Light (all-in-one), Solar Flood Light, Solar Garden/Wall",
     "Imports all-in-one solar units + components from CN; turnkey reseller",
     "+63 947 364 5850", "info@solarhub.ph", "solarhub.ph",
     "Sales",
     "Leading nationwide solar solutions provider; strict QA, warranties; residential+commercial; strong Mindanao base",
     8.3, "solarhub.ph; ofphilippines.com; solar-get.com",
     "Mobile is WhatsApp-capable. Nationwide reseller = steady replenishment orders."),
    (9, "Al Ghandi Electronics", "Middle East", "UAE", "Dubai",
     "Electronics / Solar Outdoor Retailer-Importer", "n/a", "Established UAE retailer",
     "Solar Street Light, Solar Outdoor Light, Solar Flood Light",
     "Imports solar outdoor lighting (German-standard) lines",
     "+971 54 4490 610", "contact@alghandielectronics.ae", "alghandielectronics.com",
     "Customer Care / WhatsApp line",
     "Well-known UAE electronics group; solar outdoor/street light category; explicit WhatsApp support channel",
     8.2, "alghandielectronics.com",
     "WhatsApp explicitly published on site = highest trust. Retailer-importer, good for mid-volume."),
    (10, "Continental Lighting", "Africa", "Ghana", "Accra (Osu)",
     "LED & Solar Lighting Supplier / Installer", "n/a", "2 branches nationwide",
     "Solar Street Light, Solar Garden Light, LED Street Light",
     "Imports LED/solar lighting; designs+installs electro-mechanical systems",
     "+233 273 744 744", "n/a", "n/a (directory listing)",
     "Sales",
     "Prominent Ghanaian LED & solar supplier; international-standard solar street-lighting projects; 2 branches",
     8.0, "led-street-light.com (Suneco directory); sunlurio.com",
     "Mobile is WhatsApp-capable. Verify website/email via direct outreach; solid local Ghana trader."),
]

# ---------- Backup pool ----------
BACKUP = [
    ("LEDGEN-TECH Corporation", "Philippines", "Bacoor, Cavite", "Manufacturer & Direct Importer",
     "Solar road stud, solar flood, street-light poles", "+63 464 767 045 (landline)", "ledgentech.net"),
    ("Solar Sky", "Philippines", "Mandaue, Cebu", "Distributor",
     "Solar street light, solar wall, solar flood", "Directory only", "ofphilippines.com"),
    ("DMB Solar Lights", "Philippines", "Angeles, Pampanga", "Reseller",
     "Solar street light", "Directory only", "solar-get.com"),
    ("Kanz Al Bina General Trading LLC", "UAE", "Deira, Dubai", "General Trading (solar SKUs)",
     "Solar chandelier, wall, street lights", "TradeDubai chat", "tradedubai.ae"),
    ("Yanvi Solar (Yanvi Intl Trading FZE)", "UAE", "Sharjah", "Online Solar/LED Supplier",
     "Solar LED, solar EPC", "Directory only", "emsolargroup.com"),
    ("SMM Equipments", "UAE", "Deira, Dubai", "Equipment + Solar Lighting (since 2024)",
     "Solar street/flood/post/wall lights", "Directory only", "emsolargroup.com"),
    ("Formost Solar Energy Equipment SP LLC", "UAE", "Abu Dhabi (Musaffah)", "Solar Products Supplier",
     "Solar inverters, panels, lighting", "Directory only", "emsolargroup.com"),
    ("SunPower Innovations", "Ghana", "Accra (Spintex)", "Renewable EPC",
     "Solar street lights, municipal", "+233 30 330 2755 (landline)", "sunlurio.com"),
    ("Suka Solar Ghana", "Ghana", "Accra (East Legon)", "Solar Solutions Provider (since 2009)",
     "Ultra-bright solar street light", "+233 302 909 078", "led-street-light.com"),
    ("Strategic Power Solutions (SPS)", "Ghana", "Tema", "Local Panel Manufacturer + Installer",
     "Solar street lighting (local content)", "Directory only", "sunlurio.com"),
    ("Illuminate Africa Now", "Ghana", "Accra (Spintex)", "Ghanaian LED Assembler",
     "LED solar street lights (local assembly)", "No public phone", "illuminateafricanow.com"),
    ("Best Solar Limited", "Ghana", "Tamale", "Solar EPC (since 2002)",
     "Solar street lights, pumping", "Directory only", "ensun.io"),
]

# ---------- styling ----------
HEAD_FILL = PatternFill("solid", fgColor="0D9488")
SUB_FILL = PatternFill("solid", fgColor="F59E0B")
HEAD_FONT = Font(bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(bold=True, size=14, color="0D9488")
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center")
THIN = Side(style="thin", color="CCCCCC")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

wb = Workbook()

# ===== Sheet 1: Top10 =====
ws = wb.active
ws.title = "Top10高质量客户"
cols = ["排名", "公司名称", "区域", "国家", "城市", "业务类型", "成立年份", "规模/人数",
        "匹配明路产品", "进口信号", "WhatsApp", "邮箱", "官网", "采购/决策人",
        "公司简介", "质量评分", "信息来源", "备注"]
ws.append(cols)
for c in range(1, len(cols) + 1):
    cell = ws.cell(row=1, column=c)
    cell.fill = HEAD_FILL; cell.font = HEAD_FONT; cell.alignment = CENTER; cell.border = BORDER
for lead in LEADS:
    ws.append(list(lead))
    r = ws.max_row
    for c in range(1, len(cols) + 1):
        cell = ws.cell(row=r, column=c); cell.alignment = WRAP; cell.border = BORDER
    ws.cell(row=r, column=1).alignment = CENTER
    ws.cell(row=r, column=16).alignment = CENTER
    sc = ws.cell(row=r, column=16)
    if sc.value >= 8.7: sc.font = Font(bold=True, color="0D9488")
widths = [5, 30, 11, 10, 16, 22, 14, 22, 30, 30, 18, 26, 26, 20, 44, 8, 34, 40]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = "A2"
ws.row_dimensions[1].height = 30

# ===== Sheet 2: Backup =====
ws2 = wb.create_sheet("备选线索池")
bcols = ["公司名称", "区域", "城市", "业务类型", "主营太阳能户外产品", "联系方式", "来源"]
ws2.append(bcols)
for c in range(1, len(bcols) + 1):
    cell = ws2.cell(row=1, column=c); cell.fill = SUB_FILL; cell.font = HEAD_FONT; cell.alignment = CENTER; cell.border = BORDER
for b in BACKUP:
    ws2.append(list(b))
    r = ws2.max_row
    for c in range(1, len(bcols) + 1):
        cell = ws2.cell(row=r, column=c); cell.alignment = WRAP; cell.border = BORDER
bw = [30, 11, 18, 26, 34, 24, 30]
for i, w in enumerate(bw, 1):
    ws2.column_dimensions[get_column_letter(i)].width = w
ws2.freeze_panes = "A2"

# ===== Sheet 3: Scoring & notes =====
ws3 = wb.create_sheet("评分口径与说明")
ws3["A1"] = "Minglu Lighting 高质量客户评分口径（Batch003 · 2026-08-27）"
ws3["A1"].font = TITLE_FONT
rubric = [
    ("维度", "权重说明"),
    ("公司规模/人数", "本地团队、分支、员工数；越大越稳（EPC/分销网优先）"),
    ("进口额/采购信号", "是否持续进口中国太阳能灯具、是否有本地库存与批发渠道"),
    ("产品匹配度", "与明路 12 类（路灯/花园灯/壁灯/泛光/LED路灯等）重合度"),
    ("本地属性", "优先本地贸易商/分销商/EPC，剔除中资海外分公司与同行工厂"),
    ("决策触达", "WhatsApp 可验证度（官网 wa.me > 公开手机号 > 仅固话）"),
    ("区域分布", "菲律宾 3 / 中东 4 / 非洲 3，共 10 家，全部为新增去重客户"),
]
r = 3
for row in rubric:
    ws3.append(list(row))
    for c in range(1, 3):
        cell = ws3.cell(row=r, column=c); cell.alignment = WRAP; cell.border = BORDER
    r += 1
ws3.cell(row=3, column=1).font = Font(bold=True)
ws3.cell(row=3, column=2).font = Font(bold=True)
r += 1
notes = [
    "去重：本批次 10 家均未出现在 Batch001（2026-08-04）与 Batch002（2026-08-07）。",
    "评分 0-10，>=8.7 标绿为优先开发对象（VMAX、Eco Shift、Wilkins、Truelite）。",
    "WhatsApp 分级：官网明确公布（Al Ghandi、Luxury Light、VMAX 表单、Eco Shift/Solar Hub/Flaretech/Continental 公开手机号）为高中可信；Truelite 仅固话，首轮邮件+WA 双触达并索取 WA。",
    "信源约束：全部为非中文网站（公司官网、LinkedIn、当地目录 businesslist.ph / ofphilippines.com / localemirates.com / enfsolar.com / greenbuildingafrica.co.za 等），符合用户要求。",
    "辩证提示：VMAX 持有中国品牌但在 UAE 本地备货，属区域分销商；Truelite 为美国品牌中东分支；均为真实本地买家，非中资工厂。",
    "建议：首轮以 WhatsApp 模板（英文/西语）突出明路 12 类太阳能户外灯 + 工厂价 + 快交期 + CE/RoHS，配官网链接 minglulighting.com。",
]
for n in notes:
    ws3.cell(row=r, column=1, value="· " + n).alignment = WRAP
    r += 1
ws3.column_dimensions["A"].width = 30
ws3.column_dimensions["B"].width = 70

wb.save(OUT)
print("SAVED:", OUT)
print("Top10 rows:", len(LEADS), "| Backup rows:", len(BACKUP))
