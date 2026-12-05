# -*- coding: utf-8 -*-
"""Consolidate all leads from the scheduled 获客 automation and draft per-customer outreach.
Rules: exclude PH Megalight; channel priority = verified mobile WhatsApp, then email, then web/phone.
"""
import openpyxl, glob, re, html, json, datetime

FILES = sorted(glob.glob('E:/WorkBuddy/minglu-lighting/marketing/Minglu-Leads-Batch*.xlsx'))
EXCLUDE = ['megalight', 'megasamsotite']
WA_OUR = 'wa.me/8618098910947'
EMAIL_OUR = 'minglulighting@gmail.com'

def norm_key(name):
    n = name.lower()
    n = re.sub(r'\(.*?\)|（.*?）', '', n)
    n = re.sub(r'\b(inc|llc|corp|co|ltd|limited|fze|pte|group|holding|international|trading|philippines|uae|ghana|kenya|nigeria|dubai)\b', '', n)
    return re.sub(r'[^a-z0-9]+', '', n)

def derive_region(country):
    c = (country or '').lower()
    if any(k in c for k in ['philipp','cebu','manila','quezon','laguna','mandaluyong','cavite','pampanga','菲律宾','宿务','马尼拉','奎松']):
        return '菲律宾'
    if any(k in c for k in ['uae','dubai','abu','sharjah','oman','saudi','阿联酋','迪拜','沙迦','阿布扎比','阿曼','沙特','中东']):
        return '中东'
    if any(k in c for k in ['ghana','kenya','nigeria','accra','nairobi','africa','加纳','肯尼亚','尼日利亚','南非','埃及','坦桑','乌干达','非洲']):
        return '非洲'
    return '其他'

def get(row, header, key):
    for i, h in enumerate(header):
        if h and key in str(h):
            return row[i] if i < len(row) else None
    return None

def s(v):
    return str(v).strip() if v is not None else ''

def clean_name(t):
    t = t.replace('\u2014', ',').replace('\u2013', ',')
    t = re.sub(r'（[^）]*[\u4e00-\u9fff][^）]*）', '', t)
    t = re.sub(r'\([^)]*[\u4e00-\u9fff][^)]*\)', '', t)
    t = re.sub(r'[\u4e00-\u9fff]', '', t)
    t = re.sub(r'\s*,\s*', ', ', t)
    return re.sub(r'\s+', ' ', t).strip(' ,;|-')

def any_email(*parts):
    blob = ' '.join(str(p) for p in parts if p)
    m = re.search(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', blob)
    return m.group(0) if m else ''

def any_phone(text):
    if not text:
        return ''
    m = re.findall(r'\+\d[\d\s\-()]{7,20}', str(text))
    return re.sub(r'\s+', ' ', m[0]).strip() if m else ''

# ---------------- mobile validation ----------------
# Whitelist approach: only known mobile prefixes count as WhatsApp reachable.
# Everything else (landline, 待确认, directory-only) is treated as not verified.
MOBILE_RULES = [
    r'^9715[024568]\d{7}$',                 # UAE
    r'^9665\d{8}$',                          # Saudi Arabia
    r'^2547\d{8}$',                          # Kenya
    r'^233(?:2[0-9]|5[0-9])\d{7}$',         # Ghana
    r'^234(?:70|80|81|90|91)\d{8}$',        # Nigeria
    r'^27[678]\d{8}$',                       # South Africa
    r'^639\d{9}$',                           # Philippines
]

def is_mobile(d):
    if d.startswith('2340'):                # drop redundant trunk zero
        d = '234' + d[4:]
    return any(re.match(p, d) for p in MOBILE_RULES)

def extract_mobiles(text):
    """Return list of (display, wa_link) for verified mobile numbers only."""
    if not text:
        return []
    raw = str(text)
    out = []
    for cand in re.findall(r'\+\d[\d\s\-()]{7,20}', raw):
        d = re.sub(r'\D', '', cand)
        if not is_mobile(d):
            continue
        if d.startswith('2340'):
            d = '234' + d[4:]
        disp = re.sub(r'\s+', ' ', cand).strip()
        if disp not in [x[0] for x in out]:
            out.append((disp, 'wa.me/' + d))
    return out

def extract_email(text):
    if not text:
        return ''
    m = re.search(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', str(text))
    return m.group(0) if m else ''

# ---------------- product / hook ----------------
PROD_MAP = [
    ('太阳能路灯', 'solar street lights'), ('路灯杆', 'light poles'), ('灯杆', 'light poles'),
    ('太阳能庭院灯', 'solar garden lights'), ('太阳能花园灯', 'solar garden lights'),
    ('庭院灯', 'garden lights'), ('花园灯', 'garden lights'), ('草坪灯', 'lawn lights'),
    ('太阳能投光灯', 'solar flood lights'), ('投光灯', 'flood lights'),
    ('太阳能壁灯', 'solar wall lights'), ('壁灯', 'wall lights'),
    ('地柱灯', 'bollard lights'), ('景观灯', 'landscape lights'), ('工矿灯', 'high bay lights'),
    ('路灯', 'street lights'), ('太阳能', 'solar'), ('照明', 'lighting'), ('灯', 'lights'),
]

def translate_match(cn):
    if not cn:
        return None
    t = cn
    for a, b in PROD_MAP:
        t = t.replace(a, b)
    if re.search(r'[\u4e00-\u9fff]', t):
        return None
    t = re.sub(r'\s+', ' ', t).strip(' ;,，、')
    return t or None

HOOK_RULES = [
    (['dpwh','lgu','world bank','donor','tender','government','gov ','municipal','public works','政府','市政','投标','公共工程','捐资','援助'],
     'government and tender street-lighting projects'),
    (['ready stock','in stock','stockist','warehouse','warehouses','wholesale','bulk','container','库存','现货','备货','仓库','整柜','批发'],
     'ready-stock wholesale distribution'),
    (['epc','contractor','turnkey','installation','engineering','project supplier','工程','承包','施工','安装'],
     'EPC and project supply'),
    (['off-grid','island','rural','remote','海岛','离网','偏远','乡镇','乡村'],
     'off-grid and island installations'),
    (['high temp','high-heat','dust','desert','gulf','高温','高尘','海湾','沙漠'],
     'high-heat and high-dust Gulf conditions'),
    (['hotel','resort','mall','retail','hospitality','酒店','商场','零售','度假'],
     'hospitality and retail lighting projects'),
    (['oem','private label','own brand','exclusive','自有品牌','独家代理','贴牌'],
     'private-label and OEM programs'),
    (['distributor','dealer','reseller','dealer network','分销','代理','经销'],
     'dealer and reseller networks'),
]

def derive_hook(signals):
    t = signals.lower()
    for keys, phrase in HOOK_RULES:
        if any(k in t for k in keys):
            return phrase
    return 'solar and LED outdoor lighting distribution'

REGION_EN = {'中东': 'the Middle East', '菲律宾': 'the Philippines', '非洲': 'Africa', '其他': 'your region'}

# ---------------- extract all customers ----------------
seen = {}
for f in FILES:
    batch = re.search(r'Batch(\d+)', f).group(1)
    wb = openpyxl.load_workbook(f, data_only=True)
    for ws in wb.worksheets:
        title = ws.title
        rows = list(ws.iter_rows(values_only=True))
        hdr = None
        for r in rows:
            cells = [c for c in r if c is not None]
            if cells and any(k in str(cells[0]) for k in ['公司名称', '排名', '序号']):
                hdr = r
                break
        if not hdr:
            continue
        is_top = 'Top10' in title
        priority = 'Top10' if is_top else ('备选' if '备选' in title else None)
        if priority is None:
            continue
        for r in rows:
            if r == hdr or not any(c is not None for c in r):
                continue
            company = get(r, hdr, '公司名称')
            if not company:
                continue
            ct = str(company)
            if any(x in ct for x in ['公司名称','备选线索池','高质量客户','明路照明','本轮评估','未入选','可作为','线索表','备用','评分口径','Top10']):
                continue
            if any(x in ct.lower() for x in EXCLUDE):
                continue
            ckey = norm_key(ct)
            if is_top:
                country = get(r, hdr, '国家') or get(r, hdr, '国家/城市') or get(r, hdr, '国家/地区')
                city = get(r, hdr, '城市')
                ctype = get(r, hdr, '公司类型') or get(r, hdr, '业务类型')
                contact_raw = get(r, hdr, 'WhatsApp')
                phone = get(r, hdr, '电话') or get(r, hdr, '固话')
                email_raw = get(r, hdr, '邮箱')
                website = get(r, hdr, '官网')
                contact = get(r, hdr, '采购') or get(r, hdr, '联系人')
                match = get(r, hdr, '匹配') or get(r, hdr, '主营')
                score = get(r, hdr, '评分')
                signals = ' '.join(s(x) for x in [
                    get(r, hdr, '规模'), get(r, hdr, '进口'), get(r, hdr, '主营'),
                    get(r, hdr, '简介'), get(r, hdr, '开发切入'), get(r, hdr, '备注'),
                    match, ctype,
                ])
            else:
                country = get(r, hdr, '国家') or get(r, hdr, '国家/地区') or get(r, hdr, '区域')
                city = get(r, hdr, '城市')
                ctype = get(r, hdr, '类型') or get(r, hdr, '业务类型')
                contact_raw = get(r, hdr, 'WhatsApp') or get(r, hdr, '联系方式') or get(r, hdr, '电话')
                phone = None
                email_raw = None
                website = get(r, hdr, '官网')
                contact = None
                match = get(r, hdr, '主营') or get(r, hdr, '产品')
                score = get(r, hdr, '评分')
                signals = ' '.join(s(x) for x in [
                    get(r, hdr, '备注'), get(r, hdr, '未入选'), get(r, hdr, '来源'),
                    match, ctype,
                ])
            rec = {
                'batch': batch, 'priority': priority, 'company': ct.strip(),
                'country': s(country), 'city': s(city),
                'region': derive_region(s(country) or ct),
                'type': s(ctype), 'wa_raw': s(contact_raw), 'phone': s(phone),
                'email_raw': s(email_raw), 'website': s(website),
                'contact': s(contact) if contact and '待确认' not in s(contact) else '',
                'match': s(match), 'score': s(score), 'signals': signals.strip(),
            }
            if ckey in seen:
                if rec['priority'] == 'Top10' and seen[ckey]['priority'] != 'Top10':
                    seen[ckey] = rec
                elif rec['batch'] not in seen[ckey]['batch']:
                    seen[ckey]['batch'] += ',' + rec['batch']
            else:
                seen[ckey] = rec

customers = list(seen.values())

# ---------------- channel decision + letters ----------------
def letter_wa(c):
    co = clean_name(c['company'])
    greet = clean_name(c['contact']) if c['contact'] else f"{co} team"
    lines = [
        f"Hi {greet},",
        f"Siven from Minglu Lighting, Shenzhen. We build solar street, garden and flood lights, CE/RoHS/ISO9001 certified, 3-year warranty, FOB factory direct.",
        f"Our {c['match_en']} line is built for {c['hook']}. Samples and a tailored FOB quote are ready.",
        f"Reply here or ping {WA_OUR}.",
        f"Siven Huang, Minglu Lighting",
    ]
    return "\n".join(lines)

def letter_email(c):
    co = clean_name(c['company'])
    greet = clean_name(c['contact']) if c['contact'] else f"{co} procurement team"
    body = [
        f"Subject: {co} x Minglu Lighting | solar street and flood lights, FOB",
        "",
        f"Dear {greet},",
        f"Siven Huang, Minglu Lighting, Shenzhen, China. We manufacture solar street lights, garden and pillar lights, and LED flood lights. CE/RoHS/ISO9001 certified, 3-year warranty.",
        f"Our {c['match_en']} range is built for {c['hook']} in {c['region_en']}. FOB factory direct, OEM/ODM, mixed containers to keep first-order risk low.",
        f"Send your target specs and volume and I will return a tailored quote. Catalog on request.",
        f"WhatsApp {WA_OUR} | {EMAIL_OUR}",
        f"Siven Huang\nMinglu Lighting",
    ]
    return "\n".join(body)

for c in customers:
    mobiles = extract_mobiles(c['wa_raw'])
    c['wa_display'] = mobiles[0][0] if mobiles else ''
    c['wa_link'] = mobiles[0][1] if mobiles else ''
    c['wa_alt'] = ' | '.join(x[0] for x in mobiles[1:])
    c['email'] = extract_email(c['email_raw']) or any_email(c['wa_raw'], c['phone'], c['signals'])
    if not c['phone']:
        c['phone'] = any_phone(c['wa_raw'])
    c['match_en'] = translate_match(c['match']) or 'solar and LED outdoor lighting'
    c['hook'] = derive_hook(c['signals'])
    c['region_en'] = REGION_EN.get(c['region'], 'your region')
    c['ltr_wa'] = letter_wa(c)
    c['ltr_email'] = letter_email(c)
    if mobiles:
        c['primary'] = 'WhatsApp'
        c['channel_note'] = 'Mobile number verified against known mobile prefixes'
    elif c['email']:
        c['primary'] = 'Email'
        c['channel_note'] = 'No verified mobile. Source lists landline or unconfirmed number'
    else:
        c['primary'] = 'Web / Phone'
        c['channel_note'] = 'No verified mobile or email. Use website form or phone to request a contact'
    c['send_wa'] = bool(mobiles)
    c['send_email'] = bool(c['email']) or not mobiles

customers.sort(key=lambda x: (0 if x['priority'] == 'Top10' else 1, {'WhatsApp': 0, 'Email': 1, 'Web / Phone': 2}[x['primary']], x['batch']))

n_wa = sum(1 for c in customers if c['primary'] == 'WhatsApp')
n_em = sum(1 for c in customers if c['primary'] == 'Email')
n_web = sum(1 for c in customers if c['primary'] == 'Web / Phone')
print(f"Total unique customers (Megalight excluded): {len(customers)}")
print(f"Channel: WhatsApp {n_wa} | Email {n_em} | Web/Phone {n_web}")
print("Top10:", sum(1 for c in customers if c['priority'] == 'Top10'))
print("备选:", sum(1 for c in customers if c['priority'] == '备选'))
print("Regions:", {r: sum(1 for c in customers if c['region'] == r) for r in set(c['region'] for c in customers)})
print("Distinct hooks:", len(set(c['hook'] for c in customers)))

# ---------------- HTML ----------------
def esc(v): return html.escape(str(v))

today = datetime.date.today().isoformat()
rows_html = []
for i, c in enumerate(customers, 1):
    color = '#0d9488' if c['priority'] == 'Top10' else '#f59e0b'
    wa_cell = f'<a href="https://{c["wa_link"]}" target="_blank">{esc(c["wa_display"])}</a>' if c['wa_link'] else 'n/a'
    site = f'<a href="{esc(c["website"])}" target="_blank">site</a>' if c['website'] else 'n/a'
    rows_html.append(f"""<tr>
<td>{i}</td><td><span class="badge" style="background:{color}">{c['priority']}</span></td>
<td><b>{esc(c['company'])}</b><br><small>{esc(c['country'])}{(' / ' + esc(c['city'])) if c['city'] else ''} · {c['region']}</small></td>
<td>{esc(c['type'])}</td><td>{wa_cell}</td><td>{esc(c['email']) or 'n/a'}</td><td>{site}</td>
<td><span class="pri">{c['primary']}</span></td><td>{esc(c['hook'])}</td></tr>""")

cards_html = []
for i, c in enumerate(customers, 1):
    color = '#0d9488' if c['priority'] == 'Top10' else '#f59e0b'
    ch_color = {'WhatsApp': '#0d9488', 'Email': '#2563eb', 'Web / Phone': '#b45309'}[c['primary']]
    blocks = []
    if c['send_wa']:
        blocks.append(f"""<div class="ltr"><div class="ltr-head"><span class="ch" style="color:#0e7490">WhatsApp (primary)</span><button onclick="copy(this)">Copy</button></div><pre>{esc(c['ltr_wa'])}</pre></div>""")
    if c['send_email']:
        label = 'Email (primary)' if c['primary'] == 'Email' else ('Email (fallback template)' if c['primary'] == 'WhatsApp' else 'Email (template, no verified address yet)')
        blocks.append(f"""<div class="ltr"><div class="ltr-head"><span class="ch" style="color:#1d4ed8">{label}</span><button onclick="copy(this)">Copy</button></div><pre>{esc(c['ltr_email'])}</pre></div>""")
    alt = f"<br><small>Alt mobile: {esc(c['wa_alt'])}</small>" if c['wa_alt'] else ''
    cards_html.append(f"""<div class="card">
<div class="card-title"><span class="num">{i}</span><b>{esc(c['company'])}</b>
<span class="badge" style="background:{color}">{c['priority']}</span>
<span class="badge" style="background:{ch_color}">{c['primary']}</span>
<span class="meta">{esc(c['country'])}{(' / ' + esc(c['city'])) if c['city'] else ''} · Batch {c['batch']} · {esc(c['type'])}</span></div>
<div class="anchor">Anchor: <b>{esc(c['hook'])}</b> · Product fit: {esc(c['match_en'])} · {esc(c['channel_note'])}</div>
<div class="contact-line">WA {esc(c['wa_display']) or 'n/a'} | Tel {esc(c['phone']) or 'n/a'} | Email {esc(c['email']) or 'n/a'} | Web {esc(c['website']) or 'n/a'}{alt}</div>
{''.join(blocks)}</div>""")

html_doc = f"""<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>明路照明 客户开发汇总 {today}</title>
<style>
*{{box-sizing:border-box}}
body{{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;margin:0;background:#f5f7f8;color:#1a2b2b}}
header{{background:#0d9488;color:#fff;padding:22px 28px}}
header h1{{margin:0;font-size:20px}} header p{{margin:6px 0 0;font-size:13px;opacity:.92}}
.wrap{{max-width:1180px;margin:0 auto;padding:24px}}
.summary{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:18px}}
.stat{{background:#fff;border:1px solid #e2e8e8;border-radius:10px;padding:12px 18px;min-width:130px}}
.stat b{{display:block;font-size:22px;color:#0d9488}} .stat span{{font-size:12px;color:#667}}
.note{{font-size:12.5px;color:#555;background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:11px 14px;margin-bottom:18px;line-height:1.6}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;font-size:12.5px}}
th,td{{padding:9px 10px;text-align:left;border-bottom:1px solid #eef2f2;vertical-align:top}}
th{{background:#134e4a;color:#fff;font-weight:600}} tr:hover{{background:#f0fdfa}}
.badge{{color:#fff;border-radius:5px;padding:2px 7px;font-size:11px;font-weight:600}}
.pri{{font-weight:600;font-size:12px}}
h2{{font-size:16px;color:#134e4a;margin:26px 0 10px}}
.card{{background:#fff;border:1px solid #e2e8e8;border-radius:10px;padding:14px 16px;margin-bottom:12px}}
.card-title{{font-size:15px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
.num{{background:#0d9488;color:#fff;border-radius:50%;width:22px;height:22px;display:inline-flex;align-items:center;justify-content:center;font-size:12px}}
.meta{{font-size:12px;color:#667;font-weight:400}}
.anchor{{font-size:12px;color:#0f766e;background:#f0fdfa;border-left:3px solid #0d9488;padding:6px 10px;margin-top:8px}}
.contact-line{{font-size:12px;color:#445;margin:8px 0;padding:7px 10px;background:#f8fafa;border-radius:6px}}
.ltr{{margin-top:8px;border:1px solid #e2e8e8;border-radius:8px;overflow:hidden}}
.ltr-head{{display:flex;justify-content:space-between;align-items:center;background:#f1f5f9;padding:6px 10px;font-size:12px}}
.ltr-head .ch{{font-weight:700}}
.ltr-head button{{border:none;background:#0d9488;color:#fff;border-radius:5px;padding:3px 10px;cursor:pointer;font-size:12px}}
.ltr pre{{margin:0;padding:10px 12px;white-space:pre-wrap;word-wrap:break-word;font-size:12.5px;line-height:1.55;font-family:inherit}}
</style></head><body>
<header><h1>明路照明 客户开发汇总</h1>
<p>Source: scheduled 获客 automation, 4 lead batches (Batch001 to Batch004, 2026-08 to 2026-09) · Generated {today} · PH Megalight excluded</p></header>
<div class="wrap">
<div class="summary">
<div class="stat"><b>{len(customers)}</b><span>客户总数 去重</span></div>
<div class="stat"><b>{sum(1 for c in customers if c['priority']=='Top10')}</b><span>Top10 高质量</span></div>
<div class="stat"><b>{n_wa}</b><span>WhatsApp 已验证</span></div>
<div class="stat"><b>{n_em}</b><span>Email 为主</span></div>
<div class="stat"><b>{n_web}</b><span>需官网或电话</span></div>
</div>
<div class="note">渠道判定：仅当号码命中当地已验证移动号段才走 WhatsApp。固话、座机、待确认、目录占位一律不计入 WhatsApp，改走 Email；两者皆无则标注 Web / Phone，需先经官网表单或电话索取联系方式。每封信含一个从客户规模、进口特征、项目类型提取的定制锚点。背书为 CE/RoHS/ISO9001、3 年质保、深圳工厂、FOB 出厂价、OEM/ODM。所有信附直达 {WA_OUR}。</div>
<h2>一 客户总表</h2>
<table><tr><th>#</th><th>优先级</th><th>公司 / 地区</th><th>类型</th><th>WhatsApp 已验证</th><th>Email</th><th>官网</th><th>主渠道</th><th>定制锚点</th></tr>
{''.join(rows_html)}</table>
<h2>二 逐客户开发信</h2>
<div class="cards">{''.join(cards_html)}</div>
</div>
<script>
function copy(btn){{var pre=btn.parentElement.nextElementSibling;navigator.clipboard.writeText(pre.innerText).then(function(){{var t=btn.textContent;btn.textContent='已复制';setTimeout(function(){{btn.textContent=t;}},1200);}});}}
</script></body></html>"""

out = f'E:/WorkBuddy/minglu-lighting/marketing/Minglu-Customers-Consolidated-{today}.html'
with open(out, 'w', encoding='utf-8') as fh:
    fh.write(html_doc)
with open('E:/WorkBuddy/minglu-lighting/marketing/_customers.json', 'w', encoding='utf-8') as fh:
    json.dump(customers, fh, ensure_ascii=False, indent=2)
print('WROTE:', out)
