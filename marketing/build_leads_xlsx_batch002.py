# -*- coding: utf-8 -*-
"""Minglu Lighting 海外太阳能户外照明贸易商线索表生成器 (Batch 002 / 补跑 8/6 周四批)"""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = r"E:\WorkBuddy\minglu-lighting\marketing\Minglu-Leads-Batch002-2026-08-07.xlsx"

HDR_FILL = PatternFill("solid", fgColor="0F172A")
HDR_FONT = Font(name="Microsoft YaHei", size=10, bold=True, color="FACC15")
CELL_FONT = Font(name="Microsoft YaHei", size=9)
LINK_FONT = Font(name="Microsoft YaHei", size=9, color="1D4ED8", underline="single")
TITLE_FONT = Font(name="Microsoft YaHei", size=14, bold=True, color="0F172A")
THIN = Side(style="thin", color="CBD5E1")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
ALT = PatternFill("solid", fgColor="F1F5F9")
A_TOP = Alignment(vertical="top", wrap_text=True)

HEADERS = [
    ("序号", 6), ("综合评分", 9), ("公司名称", 26), ("国家/城市", 15), ("公司类型", 16),
    ("成立年份", 9), ("规模 / 进口能力线索", 34), ("主营与客户结构", 34),
    ("WhatsApp（点击直达）", 22), ("WhatsApp 可信度", 13), ("固话 / 其他电话", 20),
    ("邮箱", 26), ("采购/决策联系人", 18), ("官网", 30),
    ("与明路产品匹配点", 30), ("开发切入建议", 34), ("信息来源", 30),
]

LEADS = [
    dict(score="7.7", name="California Electronics (Cebu)", loc="菲律宾 / 宿务",
         typ="离网太阳能灯进口商（维萨亚斯群岛）", year="—",
         scale="中维萨亚斯主要进口商，立足宿务辐射中部海岛乡镇，离网太阳能灯常年稳定补货，重复订单稳",
         biz="离网太阳能灯、太阳能路灯/庭院灯，供应偏远海岛乡镇亮化；兼营消费电子",
         wa="+63 917 311 9641", wa_conf="中（官网公开手机号，Globe/Smart 号段普遍开 WA）",
         tel="+63 32 261 7949", mail="calelectronics@yahoo.com", person="待确认（建议 WhatsApp 直联销售）",
         web="https://www.california-electronics.com",
         fit="太阳能路灯/庭院灯/离网灯与明路 10 大类高度重合，海岛工况适配 IP65+磷酸铁锂",
         entry="以「海岛离网项目稳定补货」切入，提供混装柜（路灯+庭院+草坪）降首单风险，邮件+WhatsApp 双触达",
         src="california-electronics.com/contact-us；suntop-lighting.com 菲十大太阳能灯经销商指南"),

    dict(score="8.2", name="Stealth Ventures Corp.", loc="菲律宾 / 奎松市（马尼拉都会区）",
         typ="照明方案商 / 太阳能灯供应商（进口分销）", year="2005（20 年）",
         scale="51-200 人，菲头部照明方案商，项目含 Okada Manila、NAIA T1、多家机场与商场；L&E/Thorn 菲独家代理",
         biz="市政道路与别墅景观太阳能照明，勘测+安装全链条；户外灯、智能照明、太阳能灯",
         wa="+63 919 088 3458", wa_conf="中高（官网联系页公开手机号，标注 Mobile/Viber）",
         tel="+63 2 8260 8023 / +63 2 8352 4219", mail="info@stealthventures.com.ph", person="待确认（销售/项目部门）",
         web="https://stealthventures.com.ph",
         fit="市政与别墅景观太阳能路灯/庭院灯与明路高度匹配，项目型采购适合整柜供货",
         entry="以 DPWH/市政景观项目为场景，提供 IP65+磷酸铁锂+定制杆件；用代理品牌做对标降本",
         src="stealthventures.com.ph/contact-us；top.org.ph 菲照明供应商榜"),

    dict(score="8.2", name="Lightforce Corporation", loc="菲律宾 / 奎松市 Cubao",
         typ="照明进口商/批发商/零售商（全国连锁）", year="2009（16 年）",
         scale="全国多分支（Cubao/国会大道/Makati/Subic/Dagupan），主要供应商之一，代理 CHNT 太阳能路灯与投光灯",
         biz="住宅/商业/工业照明灯具、LED、装饰灯；CHNT 太阳能路灯与投光灯分销；勘测与安装",
         wa="+63 905 516 1689", wa_conf="中（官网多分支公开手机号，菲号段普遍开 WA）",
         tel="+63 2 8709 2609", mail="mainbranch_cubao@lightforcecorp.com", person="待确认（采购/品类经理）",
         web="https://lightforcecorp.com",
         fit="已分销 CHNT 太阳能路灯/投光灯，明路可作第二供应源或 OEM 替代，SKU 重合度高",
         entry="以「第二供应源+更宽 SKU（庭院/草坪/柱头/条形灯）」定位；先报价对标 CHNT 同规格降本",
         src="lightforcecorp.com/pages/contact-us；solar-get.com 菲太阳能路灯公司榜"),

    dict(score="7.1", name="New Step Solar & LED Lighting", loc="阿联酋 / 迪拜 Al Warsan",
         typ="太阳能照明产品分销商", year="—",
         scale="迪拜建材商城实体店（Al Warsan 3），面向住宅/商业/交通场景",
         biz="太阳能道路标记（穿透雾 LED）、园林与街灯系统、太阳能地砖、太阳能热水器、LED 灯",
         wa="+971 56 341 7409", wa_conf="中（官网抓到两个手机号，迪拜手机普遍开 WA）",
         tel="+971 4 255 9775", mail="sales@newstep.ae", person="待确认（Sales 部门）",
         web="https://www.step.ae",
         fit="太阳能路灯/园林灯/道路标记与明路户外线重合，交通安防类可补充",
         entry="以「交通安防太阳能标记+路灯」组合切入，强调高温工况适配；邮件+WhatsApp 双触达",
         src="aeconline.ae New Step 企业页；step.ae 官网抓取"),

    dict(score="8.3", name="Elettrico Lighting", loc="阿联酋 / 迪拜 Al Quoz",
         typ="GCC 头部照明分销商（进口+设计+安装）", year="1979（约 46 年，Al Wafa 集团）",
         scale="迪拜 400㎡展厅+仓库，300+ 灯具品类，项目覆盖 Dubai Hills、Expo 2020 地铁站；利雅得/安曼设分公司",
         biz="室内外照明设计/供应/安装，街灯、景观、运动场照明；代理 Philips/Sylvania/Unilamp",
         wa="+971 50 559 1633", wa_conf="中高（公开手机 +971 50 559 1633，另标 WhatsApp +971 4 2211333）",
         tel="+971 4 221 1333", mail="info@elettricolighting.com", person="Mohammad Khalil — Managing Director（决策人）",
         web="https://www.elettricolighting.com",
         fit="街灯与户外照明为其强项，明路太阳能路灯可作其绿色照明补充线",
         entry="找 Mohammad Khalil 或项目采购，以「迪拜高温 IP65+5 年质保」对标现有供应商；年度框架协议切入",
         src="elettricolighting.com 联系页；wholesalemanagers.com 企业档案；crunchbase"),

    dict(score="7.9", name="Orbix International LLC", loc="阿联酋 / 沙迦 Emirates Industrial City",
         typ="钢材灯杆+太阳能产品贸易商（进口出口）", year="—",
         scale="工程师团队运营，供应源来自土耳其/德国/中国，客户群跨中东与非洲",
         biz="工业/商业/户外 LED、太阳能路灯/花园灯/壁灯、钢灯杆（八角/中悬/圆/方/CCTV 杆）",
         wa="+971 50 345 8270", wa_conf="中高（官网公开手机号 +971 50 345 8270，沙迦手机普遍开 WA）",
         tel="+971 48 86 2725", mail="sales@poles.ae / info@orbix.ae", person="待确认（Sales 部门）",
         web="https://www.poles.ae",
         fit="太阳能路灯+灯杆一体供应，与明路「灯体+杆件」组合高度契合，可做整杆方案",
         entry="以「灯杆+灯具一体供货」差异化切入（多数供应商只供灯不供杆）；邮件+WhatsApp 双触达",
         src="poles.ae/about.html 抓取；solarstreetlights.ae"),

    dict(score="7.6", name="Garden Lights LLC", loc="阿联酋 / 阿布扎比 Musaffah",
         typ="高端照明产品供应商（进口分销）", year="2005（20 年）",
         scale="阿布扎比/迪拜展厅+沙特/卡塔尔分公司，BROADWAY-UK、BRIGHTON 中东/亚洲独家代理，服务王宫/机场 T3",
         biz="太阳能路灯、围栏与地柱灯、装饰/景观/街灯；3D/VR 照明设计",
         wa="待确认（仅固话）", wa_conf="低（官网/目录仅公开固话 +971 2 550 6999）",
         tel="+971 2 550 6999 / +971 4 234 3414（迪拜）", mail="sales@gardenlightsuae.com", person="Mohamed Fayaz — Managing Director（决策人）",
         web="https://gardenlightsuae.com",
         fit="太阳能路灯为其产品线之一，明路可作第二供应源补充庭院/草坪细分",
         entry="找 Mohamed Fayaz 或品类采购，以「独家代理之外更宽 SKU+性价比」定位；先邮件探决策链",
         src="gardenlightsuae.com/contact；rocketreach 企业档案"),

    dict(score="8.0", name="Green Camel Investments Ltd", loc="肯尼亚 / 内罗毕",
         typ="户外太阳能灯领先供应商（进口分销）", year="2011（13+ 年）",
         scale="内罗毕基地，库存 30+ 型号、4 大类别，服务住宅/庄园/企业/政府项目，全国配送",
         biz="太阳能路灯 40-300W、太阳能墙灯/花园灯/泛光灯，LiFePO4+IP67，本地工程团队免费勘测",
         wa="+254 719 646 842", wa_conf="高（官网 wa.me/254719646842 链接已验证）",
         tel="+254 202 418 161 / 0706 636 597", mail="info@thegreencamelltd.com", person="待确认（采购/品类经理，WhatsApp 直联优先）",
         web="https://www.thegreencamelltd.com",
         fit="太阳能路灯/泛光/花园灯与明路 10 大类几乎一一对应，可作肯尼亚货架补充",
         entry="以「wa.me 直联+免费勘测对标」快速建立信任；提供 KEBS/PVoC 认证配合，先做混装试单",
         src="thegreencamelltd.com/solar-lights-kenya.html（wa.me 抓取验证）"),

    dict(score="8.0", name="Green Power Solar Systems Ltd (GPSolars)", loc="尼日利亚 / 乔斯（多城）",
         typ="可再生能源系统最大供应商（进口分销）", year="17+ 年",
         scale="自称尼日利亚最大 RE 供应商，批发+进口+分销，太阳能路灯/组件/逆变器/电池全品类",
         biz="太阳能组件、逆变器、控制器、节能灯具、LED、太阳能路灯、冰箱、深循环电池、风机",
         wa="+234 802 402 1102", wa_conf="中（商业目录公开手机号，尼日利亚手机普遍开 WA）",
         tel="+234 802 402 1102", mail="（官网 gpsolars.com 表单，邮箱未公开）", person="待确认（Sales 部门）",
         web="http://www.gpsolars.com",
         fit="太阳能路灯为其在售主力，明路可补庭院/草坪/柱头灯，切入其全国分销网",
         entry="尼日利亚重质保与付款条款：以「5 年质保+备件包+LC/预付款灵活」拉开差距；先 20-50 套试单",
         src="energy.sourceguides.com 尼日利亚太阳能企业榜；greenpower.vercel.app"),

    dict(score="7.1", name="One Sun Integrated Ventures Ltd", loc="尼日利亚 / 拉各斯",
         typ="太阳能产品授权经销商/制造商（批发）", year="—",
         scale="尼日利亚可靠太阳能批发商之一，分销中心+全球代表，覆盖便携灯到商业级安防照明",
         biz="太阳能路灯、安防投光灯、太阳能热水器、充电宝、监控，批发+零售",
         wa="+234 090 9323 4864", wa_conf="中（官网公开两个尼日利亚手机号，普遍开 WA）",
         tel="+234 080 3357 9772 / +1 917 6687 475（美国）", mail="info@onesunintegrated.com", person="待确认（采购/批发部门）",
         web="https://onesunintegrated.com",
         fit="太阳能路灯与安防投光灯与明路重合，批发+零售双通道适合中小批量铺货",
         entry="以「批发价+样品测试」切入，强调明路 IP65+磷酸铁锂适配尼日利亚电网不稳；WhatsApp 直联",
         src="onesunintegrated.com/pages/about（电话抓取）"),
]

BACKUP = [
    ("Phimax Solar (Wetop Marketing Corp)", "菲律宾 / 宿务", "光伏批发商（一体化太阳能路灯+投光）", "待确认（宿务头部批发商，覆盖米沙鄢五金店）", "https://www.suntop-lighting.com/en/new/new-0-410.html", "小批量+整柜兼顾，适合做维萨亚斯群岛补位"),
    ("Edward Marcs Philippines, Inc.", "菲律宾 / 马尼拉", "能源企业（省级供电局亮化项目）", "待确认（1984 年老牌，大额工程单）", "—", "省级政府 rural lighting tender 大额订单，需走投标/代理"),
    ("Solar Empire Renewables", "菲律宾 / 马尼拉", "户用花园灯连锁分销", "待确认（Lazada/Shopee 双渠道）", "—", "散户+中小工程兼顾，适合平价壁灯/草坪灯铺货"),
    ("PHILERGY German Solar", "菲律宾 / 马尼拉", "德资光伏集团照明事业部", "待确认（高端工程太阳能灯）", "—", "高端别墅/园区项目，价格敏感度低但门槛高"),
    ("Photonergy Inc.", "菲律宾 / 吕宋", "进口代理（中国采购）", "待确认（分销 Rizal/Antipolo 建材市场）", "—", "已从中国采购，可作现成替代供应源"),
    ("Szzt South Africa", "南非 / Newcastle", "太阳能 LED 路灯进口", "待确认（官网待补）", "https://szzt.co.za", "南非当地进口商，太阳能 LED 路灯在售"),
    ("Dbreak Solutions", "南非 / Meyerton", "太阳能 LED 路灯供应商", "待确认（go4worldbusiness 金级会员）", "https://www.go4worldbusiness.com/suppliers/africa/all/suppliers/solar-lights.html", "金级会员，太阳能路灯在售，可开发"),
    ("Oneclin Solar Technologies", "肯尼亚 / 内罗毕", "太阳能水泵/泛光进口", "待确认（含安装服务）", "https://www.go4worldbusiness.com", "泛光灯+水泵，可补充明路投光灯线"),
    ("Affordable Solar Shop Ltd", "尼日利亚 / 阿布贾-拉各斯", "太阳能路灯制造/批发", "待确认（+234 806 689 5402）", "http://www.affordablesolarshop.com", "制造商+批发，MOQ 100 有折扣，适合批量"),
    ("Anova Integrated Systems", "尼日利亚 / 伊凯亚", "进口/项目执行（ECN, NDDC）", "待确认（+234 1 8719173）", "http://www.anova-system.com", "政府项目执行方，太阳能路灯在售"),
    ("Global Telmart Resources", "尼日利亚 / 阿布贾", "进口分销商", "待确认（+234 803 306 1638）", "http://www.globaltelmart.com", "仅可信品牌，进口+分销，太阳能路灯在售"),
]

METHOD = [
    ("筛选口径", "只保留「本地贸易商 / 进口分销商 / 批发商 / 项目供应商」，主动剔除中资海外分公司与同行工厂，避免把竞争对手当客户。本批为 8/6 周四漏跑补回，全部为新客，未与第 001 批重复。"),
    ("评分维度（满分 10）", "① 公司规模与网点数（仓库/分公司/覆盖国家）30%  ② 进口能力与采购证据（明写进口/多国采购/海外仓）30%  ③ 品类匹配度（与明路 10 大类重合度）20%  ④ 联系可达性（WhatsApp/决策人可否直联）20%"),
    ("WhatsApp 可信度分级", "高＝官网/官方页面直接给出 wa.me 链接（Green Camel 已验证）；中高＝官方联系页/商业目录标注为业务联系号且为手机号段；中＝官网公开手机号（当地 WhatsApp 普及率高）；低＝仅有固话，需二次索取。"),
    ("重要提示", "表中号码均来自公开渠道抓取，未做真人拨测。首次触达建议先发文字自我介绍 + 产品目录 PDF，不要直接发语音或大图，避免被标记为垃圾信息。"),
    ("数据来源原则", "全部使用企业官网、官方领英、当地黄页与英文 B2B 目录；未采用任何中文来源与中国 B2B 平台数据。"),
    ("与第 001 批衔接", "第 001 批已覆盖 Megalight/Ezdan/LUXN/Al Fatah/AUT/PTL/SolarShop/BrightLux/Bim-Solar/AMS Solar。本批为其补位，区域仍按菲律宾 3 · 中东 4 · 非洲 3 均衡分配。"),
]


def style_header(ws, headers, row=1):
    for i, (h, w) in enumerate(headers, 1):
        c = ws.cell(row=row, column=i, value=h)
        c.fill = HDR_FILL
        c.font = HDR_FONT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[row].height = 32


def main():
    wb = Workbook()

    ws = wb.active
    ws.title = "Top10高质量客户"
    ws["A1"] = "明路照明 · 海外太阳能户外照明贸易商线索表（第 002 批 / 2026-08-07 · 补跑 8/6 周四批）"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(HEADERS))
    ws.row_dimensions[1].height = 26
    ws["A2"] = "覆盖区域：菲律宾 3 家 · 中东 4 家 · 非洲 3 家   |   补跑批次（8/6 周四漏跑补回），全部为新客，未与第 001 批重复；已剔除中资海外分公司与同行工厂"
    ws["A2"].font = Font(name="Microsoft YaHei", size=9, italic=True, color="475569")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(HEADERS))

    style_header(ws, HEADERS, row=3)
    ws.freeze_panes = "C4"

    for idx, d in enumerate(LEADS, 1):
        r = 3 + idx
        vals = [idx, d["score"], d["name"], d["loc"], d["typ"], d["year"], d["scale"], d["biz"],
                d["wa"], d["wa_conf"], d["tel"], d["mail"], d["person"], d["web"],
                d["fit"], d["entry"], d["src"]]
        for ci, v in enumerate(vals, 1):
            c = ws.cell(row=r, column=ci, value=v)
            c.font = CELL_FONT
            c.alignment = A_TOP
            c.border = BORDER
            if idx % 2 == 0:
                c.fill = ALT
        wa_digits = "".join(ch for ch in d["wa"] if ch.isdigit())
        if len(wa_digits) >= 10 and "待确认" not in d["wa"]:
            first = d["wa"].split("/")[0].strip()
            fd = "".join(ch for ch in first if ch.isdigit())
            cell = ws.cell(row=r, column=9)
            cell.hyperlink = f"https://wa.me/{fd}"
            cell.font = LINK_FONT
        wc = ws.cell(row=r, column=14)
        if str(wc.value).startswith("http"):
            wc.hyperlink = wc.value
            wc.font = LINK_FONT
        ws.cell(row=r, column=1).alignment = Alignment(horizontal="center", vertical="top")
        sc = ws.cell(row=r, column=2)
        sc.alignment = Alignment(horizontal="center", vertical="top")
        sc.font = Font(name="Microsoft YaHei", size=11, bold=True,
                       color="16A34A" if float(d["score"]) >= 9 else "CA8A04")
        ws.row_dimensions[r].height = 118

    ws.auto_filter.ref = f"A3:{get_column_letter(len(HEADERS))}{3+len(LEADS)}"

    ws2 = wb.create_sheet("备选线索池")
    bh = [("公司名称", 34), ("国家/城市", 24), ("类型", 26), ("WhatsApp / 电话", 34), ("官网", 34), ("备注", 56)]
    ws2["A1"] = "备选线索池（第 002 批未入选 Top10，可作为下一轮补位）"
    ws2["A1"].font = TITLE_FONT
    ws2.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(bh))
    style_header(ws2, bh, row=2)
    for i, row in enumerate(BACKUP, 1):
        r = 2 + i
        for ci, v in enumerate(row, 1):
            c = ws2.cell(row=r, column=ci, value=v)
            c.font = CELL_FONT
            c.alignment = A_TOP
            c.border = BORDER
            if i % 2 == 0:
                c.fill = ALT
        wc = ws2.cell(row=r, column=5)
        if str(wc.value).startswith("http"):
            wc.hyperlink = wc.value
            wc.font = LINK_FONT
        ws2.row_dimensions[r].height = 46
    ws2.freeze_panes = "A3"

    ws3 = wb.create_sheet("评分口径与说明")
    mh = [("项目", 22), ("说明", 130)]
    ws3["A1"] = "筛选方法、评分口径与触达提示"
    ws3["A1"].font = TITLE_FONT
    ws3.merge_cells(start_row=1, start_column=1, end_row=1, end_column=2)
    style_header(ws3, mh, row=2)
    for i, (k, v) in enumerate(METHOD, 1):
        r = 2 + i
        for ci, val in enumerate((k, v), 1):
            c = ws3.cell(row=r, column=ci, value=val)
            c.font = CELL_FONT
            c.alignment = A_TOP
            c.border = BORDER
            if i % 2 == 0:
                c.fill = ALT
        ws3.row_dimensions[r].height = 62
    ws3.freeze_panes = "A3"

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print("SAVED:", OUT)


if __name__ == "__main__":
    main()
