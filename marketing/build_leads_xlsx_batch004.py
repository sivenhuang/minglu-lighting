# -*- coding: utf-8 -*-
"""Batch004 (2026-09-08) Minglu Lighting high-quality solar outdoor lighting leads.
Region split: Philippines(3) / Middle East(4) / Africa(3). Deduplicated vs Batch001-003.
"""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(OUT_DIR, "Minglu-Leads-Batch004-2026-09-08.xlsx")

# ---------- styling ----------
HEAD_FILL = PatternFill("solid", fgColor="0D9488")   # teal brand
HEAD_FONT = Font(bold=True, color="FFFFFF", size=10)
TITLE_FONT = Font(bold=True, size=14, color="0D9488")
SUB_FONT = Font(italic=True, size=9, color="555555")
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
THIN = Side(style="thin", color="DDDDDD")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
ALT_FILL = PatternFill("solid", fgColor="F5FBFA")

def style_header(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HEAD_FILL
        cell.font = HEAD_FONT
        cell.alignment = CENTER
        cell.border = BORDER

wb = Workbook()

# =========================================================
# Sheet 1: Top10 高质量客户
# =========================================================
ws = wb.active
ws.title = "Top10高质量客户"
headers = ["序号", "公司名称(EN)", "中文名/备注", "国家/地区", "城市", "公司类型",
           "主营太阳能产品", "成立年份", "规模/实力指标", "进口/采购特征",
           "采购联系人/角色", "WhatsApp", "电话", "邮箱", "官网",
           "公司简介", "质量评分(10)", "评分依据", "信息来源"]

ws.merge_cells("A1:S1")
ws["A1"] = "Minglu Lighting 太阳能户外照明 — 高质量客户开发清单 (Batch004 · 2026-09-08)"
ws["A1"].font = TITLE_FONT
ws.merge_cells("A2:S2")
ws["A2"] = "区域分布: 菲律宾 3 / 中东 4 / 非洲 3 | 全部为本地贸易商/进口商/分销商，已剔除中资海外分公司与同行工厂 | 与本批前3批(001-003)去重"
ws["A2"].font = SUB_FONT

hrow = 4
for i, h in enumerate(headers, 1):
    ws.cell(row=hrow, column=i, value=h)
style_header(ws, hrow, len(headers))

rows = [
    [1, "GlobeLED Philippines (Globeled Lighting Philippines Inc.)", "环球LED菲律宾",
     "菲律宾", "Mandaluyong, Metro Manila", "贸易商/分销商/批发商",
     "LED路灯、太阳能路灯、工矿灯、防爆灯、室内外照明", "2016",
     "服务超10,000家实体客户；代理Samsung/Philips/Osram/Meanwell；覆盖政府/教育/医疗/企业",
     "从国际品牌进口LED与照明产品，太阳能路灯在主销线",
     "销售部 Sales", "+63 928 511 1013 / +63 928 511 1087 / +63 921 216 2626",
     "(02) 8800 8181", "sales@globeled.com.ph", "www.globeledphilippines.com",
     "菲律宾LED与太阳能照明解决方案供应商，专注节能环保与清洁技术，服务住宅/商业/公共部门，覆盖全国。",
     "8.8", "成熟本地贸易商、万余客户、品牌代理、官网WhatsApp可直接触达、太阳能路灯在售",
     "globeledphilippines.com/contact-us; ofphilippines.com; listofcompaniesin.com"],

    [2, "Seacom, Inc.", "菲律宾SEACOM公司",
     "菲律宾", "Quezon City, Metro Manila", "批发商/进口商(机械与节能设备)",
     "太阳能电力、太阳能热力、太阳能路灯、充电控制器、热泵", "1949(1952注册)",
     "75年历史，全国性分支与经销网络，菲律宾老牌机械与可再生能源分销商",
     "从可靠伙伴进口，供应最广可再生能源产品组合(含路灯)",
     "采购/销售部", "待确认(暂无公开WhatsApp，建议邮件+电话双触达)",
     "(632) 722-2661 / 722-2140", "spvbseacom@gmail.com", "www.seacominc.com.ph",
     "1949年成立的菲律宾老牌机械与节能设备分销公司，全国性经销网络，提供完整太阳能电力/热力/风光解决方案。",
     "8.5", "历史久、规模大、全国网络、太阳能路灯在进口清单；缺直接WhatsApp",
     "energy.sourceguides.com; equipment10.com; contactnumbersph.com"],

    [3, "Maschinen & Technik, Inc. (MATEC)", "菲律宾MATEC(德资背景)",
     "菲律宾", "Muntinlupa (Alabang), Metro Manila", "批发商/系统集成商(德资)",
     "太阳能路灯、BIPV、住宅/商业光伏、太阳能水泵、微电网", "1979",
     "德国工商会成员，菲律宾光伏先驱，代理Trina/Canadian Solar/SMA/Jinko",
     "依托欧洲技术伙伴进口高端光伏组件与系统",
     "采购/工程部", "待确认",
     "+63 2 850 6450", "matec@matec.com.ph", "www.matec.com.ph",
     "具德国背景的菲律宾可再生能源技术供应商，光伏系统先驱，提供并网/离网/微电网及太阳能路灯。",
     "8.3", "德资技术背景、行业先驱、太阳能路灯在售、代理一线品牌；缺WhatsApp",
     "energy.sourceguides.com; enfsolar.com; businesslist.ph; ahk.de"],

    [4, "Solar Spectrum Systems", "光谱太阳能系统(沙特)",
     "中东", "Dammam (分支: 利雅得/吉达)", "批发进口商/分销商",
     "太阳能板、逆变器、蓄电池、太阳能照明设备(路灯/庭院灯)", "母司逾10年",
     "母公司United Industrial Chemicals客户含沙特阿美/SABIC/Marafiq；自称30,000+客户；三城分支",
     "从中东以外全球品牌进口太阳能设备(含照明)",
     "采购/销售 (sbd@solar-sa.com)", "+966 55 568 9100 / +966 54 236 0646",
     "+966 13 893 0395", "info@majaza.com.sa; sbd@solar-sa.com", "www.solar-sa.com",
     "沙特达曼的太阳能设备批发进口商与分销商，母公司为工业化学品供应商，客户含沙特阿美/萨比克，覆盖中东。",
     "9.0", "大型工业客户背书、三城分支、照明设备在列、移动号可WhatsApp；高质量",
     "solar-sa.com/About; majaza.com.sa/contact-us; enf.com.cn"],

    [5, "Stellar Group (Stellar General Trading LLC)", "星辰集团(迪拜)",
     "中东", "Dubai (分支RAK; 办事处阿曼/赞比亚/乌干达; 分支肯尼亚/尼日利亚/加纳/马里/马拉维)",
     "进口商/分销商(LED照明)",
     "LED路灯及太阳能照明(自有MHL/STELITE/HEMAT品牌)", "2005(照明2008起)",
     "自有品牌MHL覆盖UAE/GCC/非洲；70年经验管理团队；多地海外分支",
     "从中国/印度等地进口并分销LED照明，自有库存",
     "采购/合作 (sales@stellarllc.com)", "待确认(仅座机 +971 4 310 5600)",
     "+971 4 310 5600 / +971 4 341 8350 / +971 4 874 8256", "sales@stellarllc.com; info@stgroup.ae",
     "www.stellargroup.ae; www.stgroup.ae",
     "迪拜LED照明进口分销集团，自有MHL等品牌，覆盖海湾与非洲多国，含路灯与太阳能照明。",
     "8.6", "区域多国分支、自有品牌、LED路灯分销、进口体量大；缺WhatsApp",
     "stellargroup.ae/lighting-division; solar-get.com; abc-gcc.net; stgroup.ae"],

    [6, "Copex Solar Energy System & Trading L.L.C", "科佩克斯太阳能(迪拜)",
     "中东", "Dubai (Deira)", "太阳能系统贸易商/进口商",
     "太阳能路灯、太阳能板、逆变器、蓄电池、太阳能套件(200+产品)", "2012",
     "15+海外分支，2354+满意客户；与多国工厂合作",
     "合作国际工厂进口全系列太阳能产品(含路灯)",
     "采购/销售 (info@copexsolar.com)", "+971 55 117 2041 / +971 50 603 9933",
     "+971 4 223 9651 / +971 4 250 3745", "info@copexsolar.com", "www.copexsolar.com",
     "迪拜太阳能系统贸易商，12年经验，200+太阳能产品，全球15+分支，含太阳能路灯。",
     "8.4", "多国分支、产品广、路灯在列、有手机联系；规模中等但活跃",
     "copexsolar.com; yellowpages-uae.com; enfsolar.com"],

    [7, "JNC Solar", "JNC太阳能(阿治曼)",
     "中东", "Ajman (部分名录列Dubai)", "制造商/批发-零售供应商/出口商(MENA集成商)",
     "太阳能路灯、室内外LED、光伏组件、逆变器、移动灯塔", "2010",
     "MENA区域领先太阳能方案商与系统集成商",
     "进口并分销太阳能与LED照明产品(含路灯)",
     "采购/销售 (联系人 Ayma)", "+971 52 874 4944",
     "+971 52 874 4944", "info@jnc-llc.com", "www.jnc-llc.com",
     "阿联酋MENA区域领先太阳能方案与系统集成商，产品含太阳能路灯、室内外LED、光伏组件。",
     "8.2", "MENA区域定位、路灯在列、有手机联系；规模中等",
     "energy.sourceguides.com; company-listing.org; jnc-llc.com"],

    [8, "SolarWorld Africa (Pty) Ltd", "非洲太阳能世界(南非)",
     "非洲", "Cape Town (仓: 开普敦/德班/约堡)", "专业进口商/分销商(Tier 1)",
     "光伏组件、逆变器、储能、EV充电; 太阳能照明设备", "1984",
     "非洲大陆最资深太阳能分销商之一；Tier1代理ATESS/BYD/Huawei/SMA/Risen/Tesvolt；三仓；2024签东方日升120MW分销",
     "高端品牌独家/Tier1代理，大规模进口光伏与储能(含照明)",
     "采购/供应链 (Ursula du Toit); MD Gregor Kuepper", "待确认(仅座机 +27 21 421 8001)",
     "+27 21 421 8001", "via solarworld.co.za", "www.solarworld.co.za",
     "南非开普敦的资深太阳能进口分销商，1984年创立，Tier1代理多国际品牌，三仓覆盖南非。",
     "9.0", "40年资历、Tier1代理、大客户背书、三仓物流、照明在组合；缺WhatsApp",
     "solarworld.co.za; rocketreach.co; engineeringnews.co.za; hitechnewenergy.com"],

    [9, "Sinetech cc", "Sinetech(南非)",
     "非洲", "Randburg, Johannesburg", "直接进口商/出口商(制造/批发)",
     "一体化太阳能路灯(Optimal One/All-in-One)、逆变器、蓄电池", "1995",
     "南非领先太阳能产品直接进口商，3000+产品型号；16-25名员工",
     "直接进口太阳能与电力产品，含一体化太阳能路灯自有系列",
     "采购/销售部", "待确认(座机 +27 11 886 7874)",
     "+27 11 886 7874", "via sinetech.co.za", "www.sinetech.co.za",
     "南非约翰内斯堡Randburg的太阳能产品直接进口商，1995年创立，3000+型号，主打一体化太阳能路灯。",
     "8.5", "30年直接进口商、一体化路灯自有线、产品丰富；缺WhatsApp",
     "sinetech.co.za; energy.sourceguides.com; solar-get.com; yellosa.co.za"],

    [10, "Hiphen Solutions Services Limited", "Hiphen解决方案(尼日利亚)",
     "非洲", "Benin City (办事处: 拉各斯/阿布贾/哈科特港/贝宁城)", "批发商/进口商/分销商",
     "太阳能路灯、太阳能庭院灯、太阳能草坪灯、太阳能交通照明", "多年(多次获奖)",
     "多城市办事处，政府/非政府太阳能项目，认证工程团队，多次获奖",
     "进口并定制太阳能户外照明系统，供政府/市政项目",
     "销售/采购 (info@hiphensolutions.com)", "+234 703 514 6988 / +234 802 589 7223",
     "+234 703 514 6988 / +234 802 589 7223", "info@hiphensolutions.com", "www.hiphensolutions.com",
     "尼日利亚太阳能户外照明批发进口商，多城办事处，为多类政府项目供太阳能路灯。",
     "8.4", "多城网络、政府项目、官网WhatsApp验证、路灯在列；规模中等但契合度高",
     "nairadeals.ng; energy.sourceguides.com; apexmart.ng; hiphensolutions.com"],
]

r = hrow + 1
for ri, row in enumerate(rows):
    for ci, val in enumerate(row, 1):
        cell = ws.cell(row=r, column=ci, value=val)
        cell.alignment = WRAP
        cell.border = BORDER
        cell.font = Font(size=9)
        if ri % 2 == 1:
            cell.fill = ALT_FILL
    r += 1

# column widths
widths = [5, 30, 16, 9, 26, 22, 30, 12, 34, 28, 22, 24, 22, 24, 26, 40, 9, 34, 40]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = "A5"
ws.row_dimensions[hrow].height = 30

# =========================================================
# Sheet 2: 备选线索池
# =========================================================
ws2 = wb.create_sheet("备选线索池")
bheaders = ["公司名称", "国家/地区", "城市", "类型", "产品", "评分(10)", "未入选原因/备注", "来源"]
ws2.merge_cells("A1:H1")
ws2["A1"] = "备选线索池 (Backup Leads) — 本轮评估但未进入Top10，供后续批次或补充触达"
ws2["A1"].font = TITLE_FONT
for i, h in enumerate(bheaders, 1):
    ws2.cell(row=3, column=i, value=h)
style_header(ws2, 3, len(bheaders))

backups = [
    ["LEDGEN-TECH Corporation", "菲律宾", "Bacoor, Cavite", "制造商/直接进口商", "LED路灯、太阳能泛光、太阳能道钉", "8.0", "优质但偏制造+钢铁业务，进口照明体量较小，留待补充", "ledgentech.net; ofphilippines.com"],
    ["Inspiron Technologies Inc.", "菲律宾", "Taguig, BGC", "批发供应商/进口商", "LED照明、太阳能街道照明、太阳能庭院灯", "7.5", "进口商但体量信息有限", "energy.sourceguides.com"],
    ["Yanvi Solar (YANVI INTERNATIONAL TRADING FZE)", "中东-UAU", "Dubai", "制造商/供应商", "太阳能户外灯、LED、装饰灯批量", "7.8", "Dubai批发商，联系待补，留备选", "yanvisolar.com"],
    ["Fairyland Solar Light LLC", "中东-UAE", "Abu Dhabi", "进口商/批发商", "太阳能路灯、LED照明、混合系统", "7.6", "阿布扎比进口商，移动号971503122719", "energy.sourceguides.com"],
    ["Sun Fields General Trading LLC", "中东-UAE", "Dubai (Deira)", "经销商(Power On德国)", "光伏系统、组件、控制器、蓄电池", "7.4", "侧重组件非灯具，非洲/中东市场", "energy.sourceguides.com"],
    ["Greenthumb Solar Energy", "中东-UAE", "Dubai", "批发/进口/分销商", "太阳能路灯、庭院灯、导向灯、灯塔", "7.5", "迪拜供应商，电话0097142717217", "energy.sourceguides.com"],
    ["Green Power Solar Systems Ltd", "非洲-尼日利亚", "Jos, Plateau", "批发/进口/分销商", "太阳能路灯、LED、逆变器、蓄电池", "8.0", "17年最大供应商之一，留备选扩容", "energy.sourceguides.com"],
    ["Eco Multi Solutions Limited", "非洲-尼日利亚", "Lagos (Ikeja)", "批发/进口商", "太阳能街道照明、太阳能屋顶系统", "7.6", "西非可再生能源公司", "energy.sourceguides.com"],
    ["Affordable Solar Shop Ltd", "非洲-尼日利亚", "Abuja/Kano/Lagos/PH", "制造/批发/进口商", "全规格太阳能路灯(2-14m)、大量库存", "7.9", "库存大、MOQ折扣，留备选", "energy.sourceguides.com"],
    ["SOLA Group", "非洲-南非", "Cape Town", "EPC/项目开发商", "大型光伏电站(非灯具贸易)", "7.2", "偏EPC工程，非灯具采购商", "hitechnewenergy.com"],
    ["Rubicon Group", "非洲-南非", "南非", "可再生能源产品供应商", "含太阳能照明方案", "7.5", "信息有限，留备选", "hitechnewenergy.com"],
    ["Sollitech (Solar Lighting Systems & Power Technologies)", "中东-约旦", "Amman", "批发/进口商", "太阳能道路标记、广域太阳能照明、街道照明", "7.3", "约旦细分市场，留增量", "energy.sourceguides.com"],
    ["Acemco s.a.l.", "中东-黎巴嫩", "Beirut", "零售/批发/进口/分销", "太阳能照明系统、太阳能路灯、LED", "7.4", "黎巴嫩30年，留增量市场", "energy.sourceguides.com"],
]
r = 4
for ri, row in enumerate(backups):
    for ci, val in enumerate(row, 1):
        cell = ws2.cell(row=r, column=ci, value=val)
        cell.alignment = WRAP
        cell.border = BORDER
        cell.font = Font(size=9)
        if ri % 2 == 1:
            cell.fill = ALT_FILL
    r += 1
bwidths = [34, 16, 24, 24, 34, 9, 38, 34]
for i, w in enumerate(bwidths, 1):
    ws2.column_dimensions[get_column_letter(i)].width = w
ws2.freeze_panes = "A4"

# =========================================================
# Sheet 3: 评分口径与说明
# =========================================================
ws3 = wb.create_sheet("评分口径与说明")
ws3.merge_cells("A1:B1")
ws3["A1"] = "评分口径、客户筛选标准与执行说明 (Batch004)"
ws3["A1"].font = TITLE_FONT
notes = [
    ("质量评分维度", "公司规模与资历(成立年/员工/分支网络) 30% · 进口/分销体量及照明品类匹配度 30% · 本地化与项目背书(政府/大客户) 20% · 联系方式可触达性(WhatsApp/手机) 20%"),
    ("评分区间", "8.5-10 = 优先开发(A级) · 8.0-8.4 = 重点跟进(B级) · 7.0-7.9 = 备选储备(C级)"),
    ("客户类型偏好", "优先本地贸易商/进口商/分销商(EPC与纯制造商非首选)；已剔除中资海外分公司与同行工厂"),
    ("WhatsApp可信度分级", "高=官网 wa.me/WhatsApp 链接直接验证(如GlobeLED、Hiphen)；中高=官网/黄页公开手机号(多为WhatsApp可用，如Solar Spectrum/JNC/Copex)；待确认=仅座机，需邮件+电话双触达(Seacom/MATEC/Stellar/SolarWorld/Sinetech)"),
    ("去重说明", "本批10家全部未出现在Batch001(08-04)、Batch002(08-07)、Batch003(08-27)清单中"),
    ("区域策略", "菲律宾3(贸易商为主) / 中东4(进口分销商) / 非洲3(资深进口商+政府项目商)"),
    ("首轮开发建议", "高可信WhatsApp客户(GlobeLED、Hiphen、Solar Spectrum、JNC、Copex)用WhatsApp首触+目录；座机客户用邮件+电话双触达，并索取采购/供应链负责人WhatsApp"),
    ("信息源约束", "全部信源为非中文网站(官网/行业目录/LinkedIn类)，符合用户要求；具体来源见各表'信息来源'列"),
    ("数据时效", "搜索与抓取日期 2026-09-08；联系方式可能变动，批量发送前建议二次核验官网"),
]
r = 3
for k, v in notes:
    ws3.cell(row=r, column=1, value=k).font = Font(bold=True, size=10, color="0D9488")
    ws3.cell(row=r, column=1).alignment = WRAP
    ws3.cell(row=r, column=1).border = BORDER
    c = ws3.cell(row=r, column=2, value=v)
    c.alignment = WRAP
    c.border = BORDER
    c.font = Font(size=9)
    ws3.row_dimensions[r].height = 46
    r += 1
ws3.column_dimensions["A"].width = 22
ws3.column_dimensions["B"].width = 95

os.makedirs(OUT_DIR, exist_ok=True)
wb.save(OUT)
print("SAVED:", OUT)
print("Sheets:", wb.sheetnames)
print("Top10 rows:", len(rows), "| Backup rows:", len(backups))
