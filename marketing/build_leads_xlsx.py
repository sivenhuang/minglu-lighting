# -*- coding: utf-8 -*-
"""Minglu Lighting 海外太阳能户外照明贸易商线索表生成器 (Batch 001)"""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = r"E:\WorkBuddy\minglu-lighting\marketing\Minglu-Leads-Batch001-2026-08-04.xlsx"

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
    dict(score="9.3", name="Megalight (Megasamsotite Inc.)", loc="菲律宾 / San Pedro, Laguna",
         typ="进口分销 + 项目供应商", year="—",
         scale="全国 5 大仓库：Valenzuela、Laguna、Cebu、Cagayan de Oro、Davao；覆盖吕宋/维萨亚/棉兰老全境；卡车整批配送，接受整柜级采购",
         biz="太阳能路灯 + 4.5~12m 钢灯杆 + 热熔标线漆 + 道路配件；客户为 DPWH（公共工程与公路部）、各级 LGU、地产开发商、总承包商",
         wa="+63 918 400 1878", wa_conf="高（官网 wa.me 链接）",
         tel="+63 917 114 2043", mail="（官网表单，邮箱未公开）", person="待确认（建议先接销售/报价窗口）",
         web="https://megalight.ph",
         fit="太阳能路灯 54 款 + LED 路灯 9 款 + 灯杆配套，与其 DPWH 合规采购需求高度重合",
         entry="以 DPWH 规格符合性切入：主动提供 IP65/IK08/CE/RoHS 报告 + LM80 + 海运测试报告；报 8m/9m/10m 杆配 60W-200W 全套 FOB 价",
         src="megalight.ph 官网；ofphilippines.com 企业档案"),

    dict(score="9.2", name="Ezdan Lights and Solar Solutions LLC", loc="阿联酋 / 迪拜 Al Quoz",
         typ="LED与太阳能照明方案商 / 进口分销", year="1995（30 年）",
         scale="服务 UAE、阿曼、沙特三国市场；长期承接政府与基建项目；官网明确写明产品向多国信誉制造商采购（典型进口买家画像）",
         biz="一体化太阳能路灯、太阳能地柱灯、投光灯、太阳能警示闪灯、太阳能测速标志、LED 系统；客户含政府机构、地产开发商、酒店零售、承包商",
         wa="+971 50 779 4971", wa_conf="中高（LinkedIn 官方帖标注为批量订单联系号）",
         tel="+971 4 271 3287", mail="info@ezdanlights.com", person="待确认（LinkedIn 公司页可定位采购/项目经理）",
         web="https://ezdanlights.com",
         fit="太阳能路灯/庭院灯/投光灯全线可对接；其太阳能警示灯与地柱灯品类明路可作补充供应",
         entry="强调海湾高温高尘工况适配（IP65 + 铝压铸 + 磷酸铁锂）；以 5 年质保 + 阿联酋本地化包装切入，先寄 1-2 套样灯做对比测试",
         src="ezdanlights.com 官网 about/contact 页；LinkedIn 官方帖（2 篇）"),

    dict(score="9.0", name="LUXN LED (LUXN Brand)", loc="南非 / Gauteng 豪登省",
         typ="B2B 照明电气批发商（自有品牌 + 进口）", year="10 年以上",
         scale="南非本土知名照明品牌，官网明确写明「我们从中进口的公司持续创新」，属直接进口方；供应南非本地大量公司，并向邻国（纳米比亚/博茨瓦纳/津巴布韦等）分销",
         biz="太阳能投光灯、太阳能路灯、太阳能户外灯、LED 220V 路灯、高棚灯、面板灯及电气配件；渠道客户为经销商（Reseller）与终端企业",
         wa="+27 67 965 7189", wa_conf="中（官网公开手机号，南非手机号普遍开通 WhatsApp）",
         tel="—", mail="enquiries@luxn.co.za", person="待确认（官网表单区分 Reseller / End-user）",
         web="https://www.luxn.co.za",
         fit="太阳能投光/路灯 + LED 投光 16 款 + 高棚灯 4 款 与其 SKU 结构几乎一一对应，可做 OEM 贴牌",
         entry="主打 OEM 贴牌（LUXN 自有品牌），提供中性包装 + 定制铭牌；用「相同规格对比现有供应商降本 X%」的比价表切入",
         src="luxn.co.za 官网首页/关于我们；securitywholesale.co.za 分销商产品页佐证其品牌流通度"),

    dict(score="9.0", name="Al Fatah International Trading LLC", loc="阿联酋 / 迪拜（阿布扎比、哈伊马角设分公司）",
         typ="大型建材综合贸易商（多品类进口）", year="1998（27 年）",
         scale="自称 UAE 最大建材供应商之一；迪拜总部 + 阿布扎比 + 哈伊马角三地分公司均带仓库；采购来源覆盖印/意/英/美/德/西/希/巴/中/马/土等十余国，进口体量与外汇能力强",
         biz="排水系统、黏土屋面、管阀件、太阳能户外照明（现代理 Truelite）、地漏、自动门、幕墙地板等；项目案例含哈利法塔、谢赫扎耶德大清真寺",
         wa="+971 4 338 3377", wa_conf="高（官网按钮标注 Call/WhatsApp）",
         tel="+971 4 338 3377", mail="（官网表单）", person="待确认（建议按 Solar Lighting 品类线找品类采购）",
         web="http://fatahint.com",
         fit="其太阳能户外照明目前单一依赖 Truelite，明路可作为第二供应源提供性价比替代与更宽 SKU（庭院/草坪/柱头/条形灯）",
         entry="以「第二供应源 + 更宽产品线」定位，避免与 Truelite 正面比价；先切庭院灯/草坪灯/柱头灯等 Truelite 不强的细分",
         src="fatahint.com 官网首页"),

    dict(score="8.9", name="Atlas United Trading (AUT)", loc="沙特阿拉伯 / 东部省（区号 013，达曼-胡拜尔一带）",
         typ="太阳能产品分销商（含海外仓）", year="约 2013（12 年）",
         scale="自述为沙特领先太阳能产品分销商之一；2018 年起运营海外仓（说明有稳定进口批量与备货能力）；关联主体 Atlas Group (atlasbco.com)",
         biz="AIO 一体化太阳能路灯（S02/S03/L01/L02 + 自清洁款）、AIT 分体式路灯、投光灯、庭院灯、景观灯、地埋灯、步道灯、灯笼灯、柱头灯、装饰灯、三防灯、太阳能球泡、壁灯、地板灯、LED 路灯",
         wa="待确认（建议先邮件/电话索取销售经理手机）", wa_conf="低（官网仅公开固话）",
         tel="+966 13 812 6767 / +966 13 812 6868", mail="sales@aut.com.sa / sales@atlasbco.com", person="待确认（Sales 部门）",
         web="https://aut.com.sa/solar-system",
         fit="产品目录与明路 10 大类几乎完全重叠（路灯/庭院/草坪/柱头/条形/投光/灯塔/LED路灯/LED投光/高棚），是最理想的整柜型对口客户",
         entry="沙特 SASO/SABER 认证是硬门槛，开场即说明可配合办理；以其自清洁款与 L 系列大功率路灯为切入做对标报价",
         src="aut.com.sa 官网 solar-system / contact 页"),

    dict(score="8.8", name="PTL Solar FZ LLC", loc="阿联酋 / 迪拜 Jebel Ali IMPZ",
         typ="分销商 / 批发商（自贸区公司）", year="2005（20 年）",
         scale="主销市场明确为「非洲 + 中东」，是典型的转口贸易枢纽型买家；已获 ISO 9001:2008 与 ISO 14001:2004 双认证；与大型国际可再生能源企业建立战略合作",
         biz="太阳能路灯、太阳能广告牌灯、太阳能投光灯及道路/机场/海事/油气/电信/商业/政府/军方/农村发展等场景的整体太阳能方案",
         wa="待确认（建议致电总机索取 Director 手机）", wa_conf="低（目录站仅公开固话）",
         tel="+971 4 439 0044", mail="（需通过官网/领英获取）", person="Mr. Prabbish Thomas — Director（决策人级别，含金量高）",
         web="ptlsolar.com（站点当前抓取受限，建议领英搜 PTL Solar）",
         fit="太阳能路灯 + 投光灯 + 灯塔，且其非洲转口业务与明路目标市场重合，一个客户可打开多国出货",
         entry="以「Jebel Ali 自贸区备货 + 转口非洲」为共同利益点；直接找 Director 谈年度框架协议与阶梯价，而非单柜报价",
         src="listofcompaniesin.com PTL Solar 企业档案页"),

    dict(score="8.7", name="SolarShop Africa", loc="肯尼亚 / 内罗毕（大内罗毕都会区）",
         typ="太阳能产品分销 + EPC 一体", year="10 年以上",
         scale="备货 1500+ SKU、40+ 品牌，自称肯尼亚选择面最广；线上商城 + 内罗毕实体展厅 + 认证工程师团队；覆盖住宅/商业/机构/开发商全客群",
         biz="Jinko/JA/Trina/Longi 组件、Growatt/Deye/Victron/华为逆变器、锂电与铅酸储能、太阳能热水、太阳能户外与路灯、光伏水泵、便携电源",
         wa="+254 722 699 112", wa_conf="中高（肯尼亚 Safaricom 号段，官网公开，WhatsApp 普及率极高）",
         tel="+254 722 699 112", mail="sales@solarshop.co.ke", person="待确认（采购/品类经理）",
         web="https://solarshop.co.ke",
         fit="其户外与路灯品类相对薄弱（主力在组件/逆变器/储能），明路 89 款灯具可直接补齐其照明货架",
         entry="以「补齐照明品类、一站式采购」切入；提供 KEBS/PVoC 认证配合承诺，先做混装柜（路灯+庭院灯+投光灯）降低其试单风险",
         src="solarshop.co.ke 关于我们页 + 官网 tel/mailto 抓取"),

    dict(score="8.5", name="BrightLux LED & Solar", loc="菲律宾 / 马尼拉都会区",
         typ="LED与太阳能系统供应商 / 进口商", year="25 年经营",
         scale="2024 年 Golden Globe Annual Awards for Business Excellence「最佳高品质太阳能 LED 路灯」奖；服务 Class A 级客户多年；承诺 36 小时响应 / 72 小时维修；供应商池全部为 ISO 认证厂",
         biz="BrightLux 自有品牌 LED 灯具（Bridgelux/Cree 芯片 + Meanwell 电源）与太阳能系统（组件/逆变器/支架/线缆）；太阳能 LED 路灯为获奖主打品类",
         wa="+63 917 144 8661 / +63 917 851 7462 / +63 917 866 3265", wa_conf="中（官网公开多个 Globe 手机号，菲律宾手机普遍开通 WhatsApp/Viber）",
         tel="+63 (2) 8470-6669 / +63 (2) 8633-6610", mail="sales@brightluxled.com.ph；brightluxledsales@gmail.com", person="待确认（Sales 部门，多号并列说明有专职销售团队）",
         web="https://www.brightluxled.com.ph",
         fit="自有品牌 + ISO 供应商池 = 明确的 OEM 采购模式，明路可直接作为其太阳能路灯 OEM 代工方",
         entry="强调 OEM 能力：可按 BrightLux 规格定制灯体、丝印品牌、匹配 Bridgelux/Cree 芯片；先提供 1 款获奖对标机型的复刻报价",
         src="brightluxled.com.ph 官网 why-choose-us / contact 页"),

    dict(score="8.2", name="Bim-Solar（Bimergy Quintessential Ltd 子公司）", loc="尼日利亚 / 拉各斯 Ikosi",
         typ="太阳能系统供应商 / 进口分销", year="团队 15 年以上经验",
         scale="明确写明「整合国际与本地 OEM 合作进行设备采购：日本、中国、越南、加拿大、尼日利亚」——已在做多国比价采购；提供 5 年设备质保、15 年组件质保；规划多社区门店与售后中心",
         biz="K-tech 混合逆变器、太阳能路灯、太阳能风扇、太阳能灯具、太阳能冰柜、发电机、纳米技术电池、管式电池、锂电、单晶组件",
         wa="+234 803 838 4141", wa_conf="高（官网 wa.me 链接）",
         tel="+234 802 310 9462", mail="info@bimsolar247energy.com；bimsolar247energy@gmail.com", person="待确认（建议直接 WhatsApp 询采购负责人）",
         web="https://www.bimsolar247energy.com",
         fit="太阳能路灯是其现有品类；明路可补充庭院灯/草坪灯/柱头灯，切入其「品质 + 5 年质保」定位",
         entry="尼日利亚客户价格敏感但重质保：以「5 年质保可承诺 + 提供备件包」拉开与低价同行差距；先谈 20-50 套试单再谈整柜",
         src="bimsolar247energy.com 官网首页（含 wa.me 链接抓取）"),

    dict(score="8.2", name="AMS Solar International Trading", loc="菲律宾 / 宿务 Consolacion（另设中国香港办事处）",
         typ="可再生能源系统商 / 批发零售进口商", year="2012 年 12 月",
         scale="菲律宾本土可再生能源系统提供商；同时批发与零售全系列 LED 照明与太阳能 LED 路灯系统；中国香港办事处与 Alin Cargo Express 共用主体——已具备成熟的中国采购与货代通道，沟通与物流成本低",
         biz="并网/离网太阳能与风电系统整装、太阳能与风机部件供应、LED 照明批发零售、太阳能 LED 路灯系统",
         wa="+63 917 596 6263（Globe 手机）", wa_conf="中（官网公开手机号）",
         tel="+63 32 429 0599；中国香港 +852 5688 8743", mail="（官网表单）", person="待确认（中国香港办事处可用中文沟通，优先突破口）",
         web="https://ams-solar.com",
         fit="LED 照明 + 太阳能路灯批发是其主营，明路 89 款 SKU 可直接做其菲律宾市场货架补充",
         entry="从中国香港办事处（+852 5688 8743）用中文切入，绕开英文邮件低响应率；以「深圳/中山提货 + 其自有货代出运」降低其采购摩擦",
         src="ams-solar.com 官网 about-us / contact-us 页"),
]

BACKUP = [
    ("Prolux International", "阿联酋 / 迪拜", "太阳能路灯与组件库存商（stockist）", "+971 50 869 5355（官网 WhatsApp 链接，已验证）", "https://proluxintl.com", "定位为 UAE 太阳能路灯/组件/逆变器现货库存商，备货型采购，适合做常备库存补货"),
    ("Munira Lighting（Al Hatimi Trading FZE）", "阿联酋 / 沙迦", "灯具与元器件进口分销", "+971 55 223 9299（官网公开手机）", "https://www.muniralighting.com", "从中/日/美/韩多国采购，主推 All-in-Two 太阳能路灯，最长 5 年质保，比价型买家"),
    ("Dandy Solutions Ltd", "肯尼亚 / 内罗毕", "太阳能安防投光灯批发商", "+254 748 246 998", "https://dandysolutions.co.ke", "自称内罗毕太阳能安防投光灯领先批发供应商，另有路灯/庭院灯/组件/逆变器"),
    ("Suntech Electronics", "肯尼亚 / 内罗毕", "太阳能产品零售+批发", "+254 793 656 025（官网 wa.me，已验证）", "https://suntechelectronics.co.ke", "500+ SKU、覆盖 47 郡，全站以 WhatsApp 成交，响应快但单量偏小"),
    ("Putian Solar", "尼日利亚 / 拉各斯 Alaba 国际市场", "太阳能路灯品牌供应商", "+234 706 839 9801（官网 wa.me，已验证）", "https://putiansolar.com", "专注一体化太阳能路灯，服务公共与私营项目，位于西非最大电子电气批发市场"),
    ("Emebest Electrical & Solar World", "尼日利亚 / 拉各斯 Alaba 国际市场", "电气与太阳能材料进口批发", "+234 706 998 1764（官网 wa.me，已验证）", "http://www.emebestsolar.com", "自述「直接进口，不做假货」，全国配送，太阳能路灯为在售品类"),
    ("Sunfor Technologies (Pty) Ltd", "南非 / Randburg", "LED与太阳能灯具本地制造+进口", "+27 11 791 5008（座机）；shannon@sunfor.co.za", "https://www.sunfor.co.za", "本地组装为主（本地含量 60-70%），部分部件进口；已出货刚果金等非洲项目，可做部件/半成品供应"),
    ("Illuminate Africa Now Limited", "加纳 / 阿克拉 Spintex Road", "LED组装厂 + renewable 方案商", "+233 30 394 2232（座机，手机待挖）", "https://illuminateafricanow.com", "100% 加纳本土持股，自有 LED 组装线三班倒生产，需要持续进口零部件与整灯"),
    ("Anchor General Trading", "阿联酋 / 迪拜 Damascus St.", "太阳能与新能源产品分销", "+971 50 646 7533（CEO Kamran Ghani 手机）", "—", "覆盖中东与巴基斯坦市场，产品含太阳能路灯与投光灯，决策人直联"),
    ("Vista Eco Solutions", "阿联酋 / 迪拜 Sheikh Zayed Rd", "可再生能源承包商", "+971 4 456 0075；沙特 +966 53 809 0327", "https://www.vista-eco.com", "UAE/KSA/GCC 项目型承包商，LED 与太阳能路灯为其产品线之一，适合项目配套供货"),
    ("Solar Global Suppliers", "南非 / 伊丽莎白港", "太阳能灯具进口分销", "官网标注支持 WhatsApp 咨询（号码需表单获取）", "https://solarglobalsuppliers.co.za", "自有仓库全国配送，主打路灯/花园灯/安防灯/景观灯，规模中等"),
]

METHOD = [
    ("筛选口径", "只保留「本地贸易商 / 进口分销商 / 批发商 / 项目供应商」，主动剔除中国背景的海外分公司与同行工厂（如 Amaoso、Aurora Nigeria、Bingsolar 等），避免把竞争对手当客户。"),
    ("评分维度（满分 10）", "① 公司规模与网点数（仓库/分公司/覆盖国家）30%  ② 进口能力与采购证据（明写进口/多国采购/海外仓/自有货代）30%  ③ 品类匹配度（与明路 10 大类重合度）20%  ④ 联系可达性（WhatsApp/决策人可否直联）20%"),
    ("WhatsApp 可信度分级", "高＝官网/官方页面直接给出 wa.me 或 api.whatsapp.com 链接，或按钮明写 Call/WhatsApp；中高＝官方社媒/领英帖标注为业务联系号且为手机号段；中＝官网公开手机号（当地 WhatsApp 普及率高，大概率可通）；低＝仅有固话，需二次索取。"),
    ("重要提示", "表中所有号码均来自公开渠道抓取，未做真人拨测。首次触达建议先发文字自我介绍 + 产品目录 PDF，不要直接发语音或大图，避免被标记为垃圾信息。"),
    ("数据来源原则", "全部使用企业官网、官方领英、当地黄页与英文 B2B 目录；未采用任何中文来源与中国 B2B 平台数据。"),
    ("下一批建议方向", "① 中东补：阿曼马斯喀特、卡塔尔多哈、科威特的 Trading LLC；② 非洲补：坦桑尼亚达累斯萨拉姆、乌干达坎帕拉、科特迪瓦阿比让、埃塞俄比亚亚的斯亚贝巴；③ 菲律宾补：宿务与达沃的本地五金电气批发商（DPWH 承包商供应链）。"),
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

    # ---- Sheet1 Top10 ----
    ws = wb.active
    ws.title = "Top10高质量客户"
    ws["A1"] = "明路照明 · 海外太阳能户外照明贸易商线索表（第 001 批 / 2026-08-04）"
    ws["A1"].font = TITLE_FONT
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(HEADERS))
    ws.row_dimensions[1].height = 26
    ws["A2"] = "覆盖区域：菲律宾 3 家 · 中东 4 家 · 非洲 3 家   |   全部为当地贸易商/进口分销商，已剔除中资海外分公司与同行工厂"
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
        # WhatsApp hyperlink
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

    # ---- Sheet2 backup ----
    ws2 = wb.create_sheet("备选线索池")
    bh = [("公司名称", 34), ("国家/城市", 24), ("类型", 26), ("WhatsApp / 电话", 34), ("官网", 34), ("备注", 56)]
    ws2["A1"] = "备选线索池（第 001 批未入选 Top10，可作为下一轮补位）"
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

    # ---- Sheet3 method ----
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
