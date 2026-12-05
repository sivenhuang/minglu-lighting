# -*- coding: utf-8 -*-
"""Consolidate both lead systems, draft outreach only for customers without a letter,
and build the email-development sequence + schedule.

Sources (dialectical note): two independent lead systems exist.
  A. marketing/ Batch001-004 (2026-08/09) -> 81 customers, letters already drafted 10-27 & 11-13.
  B. minglu-leads/ 15 batches (2026-09-30 to 2026-11-24) -> 135 customers, never drafted.
PH Megalight excluded everywhere. Cross-system dedupe. Draft only the 121 net-new.
"""
import openpyxl, glob, re, html, json, datetime, collections

OLD_JSON = 'E:/WorkBuddy/minglu-lighting/marketing/_customers.json'
NEW_DIR = 'E:/WorkBuddy/minglu-leads/*.xlsx'
OUT_JSON = 'E:/WorkBuddy/minglu-lighting/marketing/_outreach_all.json'
TODAY = datetime.date.today().isoformat()
WA_OUR = 'wa.me/8618098910947'
EMAIL_OUR = 'minglulighting@gmail.com'
EXCLUDE = ['megalight', 'megasamsotite']

# ---------------- helpers ----------------
def norm_key(name):
    n = str(name).lower()
    n = re.sub(r'\(.*?\)|（.*?）', '', n)
    n = re.sub(r'\b(inc|llc|corp|co|ltd|limited|fze|pte|group|holding|international|trading)\b', '', n)
    n = re.sub(r'[^a-z0-9]+', '', n)
    return n

def clean_name(t):
    t = t.replace('\u2014', ',').replace('\u2013', ',')
    t = re.sub(r'（[^）]*[\u4e00-\u9fff][^）]*）', '', t)
    t = re.sub(r'\([^)]*[\u4e00-\u9fff][^)]*\)', '', t)
    t = re.sub(r'[\u4e00-\u9fff]', '', t)
    t = re.sub(r'\s*,\s*', ', ', t)
    return re.sub(r'\s+', ' ', t).strip(' ,;|-')

def s(v):
    return str(v).strip() if v is not None else ''

def get(row, hdr, key):
    for i, h in enumerate(hdr):
        if h and key in str(h):
            return row[i] if i < len(row) else None
    return None

def derive_region(country):
    c = (country or '').lower()
    if any(k in c for k in ['philipp','菲律宾','宿务','马尼拉','cebu','manila','mandaluyong','quezon','laguna']):
        return '菲律宾'
    if any(k in c for k in ['uae','dubai','abu dhabi','sharjah','saudi','沙特','阿联酋','oman','阿曼','qatar','卡塔尔','kuwait','科威特','bahrain','巴林','egypt','埃及','morocco','摩洛哥']):
        return '中东及北非'
    if any(k in c for k in ['chile','智利','dominican','多米尼加','guatemala','危地马拉','panama','巴拿马','costa rica','哥斯达黎加','colombia','哥伦比亚','brazil','巴西','mexico','墨西哥','peru','秘鲁','uruguay','乌拉圭','el salvador','萨尔瓦多','canada','加拿大']):
        return '美洲'
    if any(k in c for k in ['nigeria','尼日利亚','kenya','肯尼亚','ghana','加纳','south africa','南非','tanzania','坦桑尼亚','uganda','乌干达','ethiopia','埃塞俄比亚','madagascar','马达加斯加','algeria','阿尔及利亚','libya','利比亚','zambia','赞比亚','malawi','马拉维','mozambique','莫桑比克','botswana','博茨瓦纳','rwanda','卢旺达','senegal','塞内加尔','cameroon','喀麦隆','zimbabwe','津巴布韦','mauritius','毛里求斯','tunisia','突尼斯','africa','非洲']):
        return '非洲'
    if any(k in c for k in ['usa','united states','美国']):
        return '美洲'
    return '其他'

# ---------------- mobile validation (expanded for new markets) ----------------
# Each rule: (country_code, mobile local prefixes as regex)
MOBILE_RULES = [
    ('971', r'5[024568]'),   # UAE
    ('966', r'5'),           # Saudi
    ('965', r'[569]'),       # Kuwait
    ('974', r'[357]'),       # Qatar
    ('968', r'[79]'),        # Oman
    ('973', r'[367]'),       # Bahrain
    ('20',  r'1[0-2]'),      # Egypt mobile
    ('212', r'6[0-9]'),      # Morocco
    ('254', r'7'),           # Kenya
    ('233', r'[25]'),        # Ghana
    ('234', r'(70|80|81|90|91)'),  # Nigeria
    ('27',  r'[678]'),       # South Africa
    ('255', r'[67]'),        # Tanzania
    ('256', r'7'),           # Uganda
    ('251', r'9'),           # Ethiopia
    ('261', r'3'),           # Madagascar
    ('213', r'[567]'),       # Algeria
    ('230', r'5'),           # Mauritius
    ('218', r'9'),           # Libya
    ('260', r'9'),           # Zambia
    ('265', r'8'),           # Malawi
    ('258', r'8'),           # Mozambique
    ('267', r'7'),           # Botswana
    ('250', r'7'),           # Rwanda
    ('221', r'7'),           # Senegal
    ('237', r'[67]'),        # Cameroon
    ('263', r'7'),           # Zimbabwe
    ('63',  r'9'),           # Philippines
    ('56',  r'9'),           # Chile
    ('57',  r'3'),           # Colombia
    ('55',  r'(11|12|21|31|41|51|61|71|81|9)'),  # Brazil (simplified)
    ('54',  r'9'),           # Argentina
    ('51',  r'9'),           # Peru
    ('52',  r'1'),           # Mexico
    ('507', r'6'),           # Panama
    ('506', r'[78]'),        # Costa Rica
    ('503', r'[67]'),        # El Salvador
    ('502', r'[567]'),       # Guatemala
    ('598', r'9'),           # Uruguay
]
# Countries whose local-format numbers are common in the source data
LOCAL_PREFIX_FIX = {
    '234': '0',   # Nigeria local 0xxx -> +234 xxx
    '63':  '0',   # PH local 09xx -> +63 9xx
    '254': '0',   # Kenya local 07xx -> +254 7xx
    '233': '0',   # Ghana local 0xxx -> +233 xxx
    '256': '0',   # Uganda local 07xx
    '255': '0',   # Tanzania local 07xx
}

def is_mobile(digits, cc=None):
    for code, local in MOBILE_RULES:
        if digits.startswith(code):
            rest = digits[len(code):]
            if re.match(r'^' + local, rest):
                return True, code
    return False, None

def extract_mobiles(text):
    if not text:
        return []
    raw = str(text)
    # Explicit "no WhatsApp published" markers -> skip the whole field
    hard_neg = ['未公开', '未确认', '待确认', '需确认', '未披露', '座机', '仅总机', '未提供', '需官网', '需验证', 'no whatsapp', 'not public']
    out = []
    for cand in re.findall(r'\+?\d[\d\s\-()]{6,20}', raw):
        d = re.sub(r'\D', '', cand)
        if len(d) < 9:
            continue
        seg = cand.lower()
        # skip if the number itself is tagged as a landline
        if any(k in seg for k in ['座机', 'landline', '未公开']) and not re.search(r'\b(?:WhatsApp|可WhatsApp|手机)\b', seg, re.I):
            continue
        ok, cc = is_mobile(d)
        if not ok:
            continue
        # international format expected; drop implausible digit counts
        if len(d) > 15 or len(d) < 9:
            continue
        disp = re.sub(r'\s+', ' ', cand).strip()
        if disp not in [x[0] for x in out]:
            out.append((disp, 'wa.me/' + d))
    # hard negative and nothing found -> nothing
    if not out and any(k in raw.lower() for k in hard_neg):
        return []
    # local Nigerian / PH numbers without + prefix
    if not out:
        for cand in re.findall(r'\b0\d[\d\s\-]{7,13}\d\b', raw):
            d = re.sub(r'\D', '', cand)
            if len(d) in (10, 11) and d.startswith('0'):
                intl = None
                ccguess = None
                # guess by country hints in row text
                if any(k in raw for k in ['尼日利亚','Nigeria','Alaba']):
                    intl = '234' + d[1:]; ccguess = '234'
                elif any(k in raw for k in ['菲律宾','Philippines','宿务','马尼拉']):
                    intl = '63' + d[1:]; ccguess = '63'
                if intl:
                    ok, _ = is_mobile(intl)
                    if ok:
                        out.append((cand.strip(), 'wa.me/' + intl))
    return out

def extract_email(text):
    if not text:
        return ''
    m = re.search(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', str(text))
    return m.group(0) if m else ''

REGION_EN = {
    '菲律宾': 'the Philippines', '中东及北非': 'the Middle East and North Africa',
    '非洲': 'Africa', '美洲': 'Latin America', '其他': 'your region',
}

PROD_MAP = [
    ('太阳能路灯', 'solar street lights'), ('路灯杆', 'light poles'), ('灯杆', 'light poles'),
    ('太阳能庭院灯', 'solar garden lights'), ('太阳能花园灯', 'solar garden lights'),
    ('庭院灯', 'garden lights'), ('花园灯', 'garden lights'), ('草坪灯', 'lawn lights'),
    ('太阳能投光灯', 'solar flood lights'), ('太阳能泛光灯', 'solar flood lights'), ('投光灯', 'flood lights'),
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
    (['dpwh','lgu','world bank','donor','tender','government','gov ','municipal','public works','aramco','neo','vision 2030','sabic','sec ','pa yg','payg','政府','市政','投标','公共工程','捐资','援助','国家级','石油'],
     'government, mega-project and tender supply'),
    (['ready stock','in stock','stockist','warehouse','warehouses','wholesale','bulk','container','sku','库存','现货','备货','仓库','整柜','批发','门店','网点','分销'],
     'ready-stock wholesale replenishment'),
    (['epc','contractor','turnkey','installation','engineering','project supplier','工程','承包','施工','安装','系统集成'],
     'EPC and turnkey project supply'),
    (['off-grid','island','rural','remote','离网','偏远','乡镇','乡村','岛屿'],
     'off-grid and rural electrification'),
    (['importer','import','进口','分销商','distributor','dealer','reseller','授权','第二货源','second source'],
     'import distribution and private-label supply'),
]

def derive_hook(signals):
    t = signals.lower()
    for keys, phrase in HOOK_RULES:
        if any(k in t for k in keys):
            return phrase
    return 'solar and LED outdoor lighting distribution'

# ---------------- load old system (already drafted) ----------------
old = json.load(open(OLD_JSON, encoding='utf-8'))
old_by_key = {}
for c in old:
    old_by_key[norm_key(c['company'])] = c
OLD_KEYS = set(old_by_key)

# ---------------- load new system (never drafted) ----------------
records = []
for f in sorted(glob.glob(NEW_DIR)):
    wb = openpyxl.load_workbook(f, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    hdr = None
    for r in rows:
        cells = [c for c in r if c is not None]
        if cells and any(k in str(cells[0]) for k in ['序号', '#', '排名', '公司名称']):
            hdr = r
            break
    if not hdr:
        continue
    ci = next((i for i, h in enumerate(hdr) if h and '公司名称' in str(h)), None)
    if ci is None:
        continue
    di = next((i for i, r in enumerate(rows) if r == hdr), None)
    batch = re.search(r'(20\d\d-\d\d-\d\d)', f).group(1)
    region_hint = re.search(r'(?:^|[\\/])(africa|middle_east|philippines|americas)_', f)
    region_hint = region_hint.group(1) if region_hint else ''
    for r in rows[di+1:]:
        company = r[ci] if ci < len(r) else None
        if not company or not s(company) or '公司' == s(company):
            continue
        ct = s(company)
        if any(x in ct.lower() for x in EXCLUDE):
            continue
        key = norm_key(ct)
        country = s(get(r, hdr, '国家/地区') or get(r, hdr, '国家 / 城市') or get(r, hdr, '国家/城市')
                    or get(r, hdr, '国家') or get(r, hdr, '区域'))
        city = s(get(r, hdr, '城市'))
        hint_region = {
            'africa': '非洲', 'middle_east': '中东及北非', 'philippines': '菲律宾', 'americas': '美洲'
        }.get(region_hint, '其他')
        region = derive_region(country)
        if region == '其他' and hint_region != '其他':
            region = hint_region
        wa_raw = s(get(r, hdr, 'WhatsApp/手机') or get(r, hdr, 'WhatsApp / 手机')
                   or get(r, hdr, 'WhatsApp/电话') or get(r, hdr, 'WhatsApp / 联系电话')
                   or get(r, hdr, 'WhatsApp') or get(r, hdr, '电话') or get(r, hdr, '电话/手机'))
        email_raw = s(get(r, hdr, '邮箱') or get(r, hdr, '邮箱/网址'))
        phone = s(get(r, hdr, '电话') or get(r, hdr, '座机') or get(r, hdr, '其他联系方式'))
        website = s(get(r, hdr, '官网') or get(r, hdr, '网站'))
        ctype = s(get(r, hdr, '公司类型') or get(r, hdr, '角色 / 业务类型') or get(r, hdr, '角色定位'))
        contact = s(get(r, hdr, '采购联系人/部门') or get(r, hdr, '采购 / 关键联系人') or get(r, hdr, '采购对接人'))
        match = s(get(r, hdr, '契合Minglu产品') or get(r, hdr, '与Minglu产品契合度')
                  or get(r, hdr, '主营太阳能户外照明产品') or get(r, hdr, '主营太阳能户外照明')
                  or get(r, hdr, '主营产品') or get(r, hdr, '核心业务') or get(r, hdr, '产品聚焦')
                  or get(r, hdr, '产品'))
        signals = ' '.join(s(x) for x in [
            get(r, hdr, '规模与进口信号') or get(r, hdr, '规模 / 进口信号') or get(r, hdr, '规模/进口信号')
            or get(r, hdr, '规模 / 实力信号') or get(r, hdr, '规模信号（体量 / 进口额相关）')
            or get(r, hdr, '公司规模/实力信号') or get(r, hdr, '规模/年限信号'),
            get(r, hdr, '进口/采购信号') or get(r, hdr, '进口·采购信号') or get(r, hdr, '进口额信号'),
            get(r, hdr, '公司简介') or get(r, hdr, '入选理由'),
            get(r, hdr, '推荐切入点') or get(r, hdr, '采购对接建议') or get(r, hdr, '采购直连可行性'),
            match, ctype,
        ])
        score = s(get(r, hdr, '质量评分') or get(r, hdr, '综合评分(0-10)') or get(r, hdr, '评分')
                  or get(r, hdr, '质量评分(10)') or get(r, hdr, '质量评分(/10)'))
        rec = {
            'company': ct, 'key': key, 'country': country, 'city': city, 'region': region,
            'type': ctype, 'wa_raw': wa_raw, 'phone': phone, 'email_raw': email_raw,
            'website': website, 'contact': contact, 'match': match, 'signals': signals.strip(),
            'score': score, 'source': f.split('/')[-1], 'batch': batch,
            'status': 'DRAFT_NEW',
        }
        if key in OLD_KEYS:
            rec['status'] = 'ALREADY_DRAFTED'
        records.append(rec)

# dedupe within new system
seen = {}
for c in records:
    k = c['key']
    if k not in seen:
        seen[k] = c
    else:
        cur = seen[k]
        # keep richer record; merge source batch
        if len(c['signals']) > len(cur['signals']):
            c['batch'] = cur['batch'] + ',' + c['batch']
            c['status'] = 'ALREADY_DRAFTED' if (cur['status']=='ALREADY_DRAFTED' or c['status']=='ALREADY_DRAFTED') else 'DRAFT_NEW'
            seen[k] = c
        elif c['batch'] not in cur['batch']:
            cur['batch'] += ',' + c['batch']

new_recs = list(seen.values())

# ---------------- draft letters for new customers only ----------------
def letter_wa(c):
    co = clean_name(c['company'])
    greet = clean_name(c['contact']) if c['contact'] and '待确认' not in c['contact'] and '采购' not in c['contact'] else f"{co} team"
    lines = [
        f"Hi {greet},",
        "",
        f"Siven from Minglu Lighting, Shenzhen. We build solar street, garden and flood lights, CE/RoHS/ISO9001 certified, 3-year warranty, FOB factory direct.",
        f"Our {c['match_en']} line is built for {c['hook']}. Samples and a tailored FOB quote are ready.",
        "",
        f"Reply here or ping {WA_OUR}.",
        f"Siven Huang, Minglu Lighting",
    ]
    return "\n".join(lines)

def letter_email(c, step=0):
    co = clean_name(c['company'])
    greet = clean_name(c['contact']) if c['contact'] and '待确认' not in c['contact'] and '采购' not in c['contact'] else f"{co} procurement team"
    subjects = [
        f"{co} x Minglu Lighting | solar street and flood lights, FOB",
        f"Re: solar lighting supply for {co} | certification and samples",
        f"{co} | solar street lights, project references and catalog",
        f"Closing the loop, {co} | Minglu Lighting",
    ]
    bodies = [
        [
            f"Siven Huang, Minglu Lighting, Shenzhen, China. We manufacture solar street lights, garden and pillar lights, and LED flood lights. CE/RoHS/ISO9001 certified, 3-year warranty.",
            f"Our {c['match_en']} range is built for {c['hook']} in {c['region_en']}. FOB factory direct, OEM/ODM, mixed containers to keep first-order risk low.",
            "Send your target specs and volume and I will return a tailored quote. Catalog on request.",
        ],
        [
            f"Following up on the factory-direct solar lighting offer for {co}. Documents are ready: CE, RoHS, ISO 9001, LM80 and salt-spray test reports.",
            f"For {c['hook']}, we can hold stock at our plant and ship mixed containers so you test several models without a full container commitment.",
            "Want me to send the test reports and a sample price list?",
        ],
        [
            f"Sharing why distributors in {c['region_en']} switch to us: factory-direct FOB, OEM/private label, IP65/IK08, LiFePO4 batteries, and a 3-year warranty.",
            f"We supply {c['match_en']} for {c['hook']}. Full catalog and project references attached in the previous thread.",
            "If useful, I can quote your top 3 SKUs against your current supplier. Just send the models and volumes.",
        ],
        [
            f"I will stop here so I do not clutter your inbox. If solar lighting supply is on your 2026 plan, {c['match_en']} from our Shenzhen plant is ready to quote.",
            "Should I revisit next quarter, or is there a better contact for purchasing?",
        ],
    ]
    body = [
        f"Subject: {subjects[step]}",
        "",
        f"Dear {greet},",
        "",
    ] + bodies[step] + [
        "",
        f"WhatsApp {WA_OUR} | {EMAIL_OUR}",
        f"Siven Huang",
        f"Minglu Lighting",
    ]
    return "\n".join(body)

for c in new_recs:
    mobiles = extract_mobiles(c['wa_raw'])
    c['wa_display'] = mobiles[0][0] if mobiles else ''
    c['wa_link'] = mobiles[0][1] if mobiles else ''
    c['wa_alt'] = ' | '.join(x[0] for x in mobiles[1:])
    c['email'] = extract_email(c['email_raw']) or extract_email(c['wa_raw']) or extract_email(c['phone'])
    if not c['phone']:
        c['phone'] = ''
    c['match_en'] = translate_match(c['match']) or 'solar and LED outdoor lighting'
    c['hook'] = derive_hook(c['signals'])
    c['region_en'] = REGION_EN.get(c['region'], 'your region')
    c['primary'] = 'WhatsApp' if mobiles else ('Email' if c['email'] else 'Web / Phone')
    c['channel_note'] = (
        'Mobile prefix verified against local mobile ranges' if mobiles else
        ('No verified mobile. Use the published email' if c['email'] else 'No verified mobile or email. Use website form or phone')
    )
    c['ltr_wa'] = letter_wa(c) if c['status'] == 'DRAFT_NEW' else ''
    c['ltr_email'] = letter_email(c, 0) if c['status'] == 'DRAFT_NEW' else ''
    c['seq'] = [letter_email(c, i) for i in range(1, 4)] if c['status'] == 'DRAFT_NEW' else []
    try:
        c['score_num'] = float(re.sub(r'[^0-9.]', '', c['score'])[:4]) if c['score'] else 0
    except Exception:
        c['score_num'] = 0

# ranking: drafts first, then score desc, then channel
def ch_order(c):
    return {'WhatsApp': 0, 'Email': 1, 'Web / Phone': 2}.get(c['primary'], 3)
new_recs.sort(key=lambda c: (0 if c['status']=='DRAFT_NEW' else 1, -c['score_num'], ch_order(c)))

n_new = sum(1 for c in new_recs if c['status']=='DRAFT_NEW')
n_old = sum(1 for c in new_recs if c['status']=='ALREADY_DRAFTED')
n_wa = sum(1 for c in new_recs if c['status']=='DRAFT_NEW' and c['wa_link'])
n_em = sum(1 for c in new_recs if c['status']=='DRAFT_NEW' and c['primary']=='Email')
n_web = n_new - n_wa - n_em
print(f"Old system customers (letters already drafted): {len(old)}")
print(f"New system unique customers: {len(new_recs)}")
print(f"  Already drafted (skip): {n_old}")
print(f"  Need draft: {n_new}")
print(f"  Of new drafts: WhatsApp {n_wa}, Email {n_em}, Web/Phone {n_web}")
print("Regions:", dict(collections.Counter(c['region'] for c in new_recs)))
print("Hooks:", dict(collections.Counter(c['hook'] for c in new_recs if c['status']=='DRAFT_NEW')))

json.dump(new_recs, open(OUT_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('WROTE', OUT_JSON)

# ---------------- HTML ----------------
def esc(v): return html.escape(str(v))
NA = 'n/a'

def schedule_dates():
    d = datetime.date.today()
    # next Monday for wave 1
    d += datetime.timedelta(days=(7 - d.weekday()) % 7 or 7)
    return [d + datetime.timedelta(days=off) for off in (0, 3, 7, 14)]

DATES = schedule_dates()
STEPS = ['D0 首封开发信', 'D+3 跟进 1', 'D+7 跟进 2', 'D+14 收尾']

rows = []
for i, c in enumerate(new_recs, 1):
    color = '#0d9488' if c['status']=='DRAFT_NEW' else '#94a3b8'
    label = '新增撰写' if c['status']=='DRAFT_NEW' else '已撰写跳过'
    wa = f'<a href="https://{c["wa_link"]}" target="_blank">{esc(c["wa_display"])}</a>' if c['wa_link'] else NA
    rows.append(f"""<tr>
<td>{i}</td><td><span class="badge" style="background:{color}">{label}</span></td>
<td><b>{esc(c['company'])}</b><br><small>{esc(c['country'])}{(' / '+esc(c['city'])) if c['city'] else ''} · {c['region']}</small></td>
<td>{esc(c['type'])}</td><td>{wa}</td><td>{esc(c['email']) or NA}</td><td>{c['primary']}</td>
<td>{esc(c['match_en'])}</td><td>{esc(c['hook'])}</td><td>{esc(c['source'])} </td></tr>""")

# development sequence table: only new drafts with email, ranked
email_targets = [c for c in new_recs if c['status']=='DRAFT_NEW' and c['email']]
seq_rows = []
for i, c in enumerate(email_targets, 1):
    seq_rows.append(f"""<tr><td>{i}</td><td><b>{esc(clean_name(c['company']))}</b></td>
<td>{esc(c['email'])}</td><td>{c['region']}</td><td>{esc(c['hook'])}</td>
<td>{DATES[0].isoformat()}</td><td>{DATES[1].isoformat()}</td><td>{DATES[2].isoformat()}</td><td>{DATES[3].isoformat()}</td></tr>""")

cards = []
for i, c in enumerate([x for x in new_recs if x['status']=='DRAFT_NEW'], 1):
    color = '#0d9488' if c['primary']=='WhatsApp' else ('#2563eb' if c['primary']=='Email' else '#b45309')
    blocks = []
    if c['wa_link']:
        blocks.append(f"""<div class="ltr"><div class="ltr-head"><span class="ch" style="color:#0e7490">WhatsApp 首触（Copy 后在你本机 WA 发送）</span><button onclick="copy(this)">Copy</button></div><pre>{esc(c['ltr_wa'])}</pre></div>""")
    blocks.append(f"""<div class="ltr"><div class="ltr-head"><span class="ch" style="color:#1d4ed8">Email D0 首封</span><button onclick="copy(this)">Copy</button></div><pre>{esc(c['ltr_email'])}</pre></div>""")
    step_labels = ['D+3 跟进 1', 'D+7 跟进 2', 'D+14 收尾']
    for j, ltr in enumerate(c['seq']):
        blocks.append(f"""<div class="ltr"><div class="ltr-head"><span class="ch" style="color:#7c3aed">{step_labels[j]}</span><button onclick="copy(this)">Copy</button></div><pre>{esc(ltr)}</pre></div>""")
    alt = f"<br><small>备用号 {esc(c['wa_alt'])}</small>" if c['wa_alt'] else ''
    cards.append(f"""<div class="card">
<div class="card-title"><span class="num">{i}</span><b>{esc(c['company'])}</b>
<span class="badge" style="background:{color}">{c['primary']}</span>
<span class="meta">{esc(c['country'])} · {c['region']} · {esc(c['type'])}</span></div>
<div class="anchor">锚点 <b>{esc(c['hook'])}</b> · 产品 {esc(c['match_en'])} · {esc(c['channel_note'])}</div>
<div class="contact-line">WA {esc(c['wa_display']) or NA} | Tel {esc(c['phone']) or NA} | Email {esc(c['email']) or NA} | Web {esc(c['website']) or NA}{alt}</div>
{''.join(blocks)}</div>""")

html_doc = f"""<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>明路照明 全客户汇总与邮件开发计划 {TODAY}</title><style>
*{{box-sizing:border-box}}body{{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;margin:0;background:#f5f7f8;color:#1a2b2b}}
header{{background:#0d9488;color:#fff;padding:22px 28px}}header h1{{margin:0;font-size:20px}}header p{{margin:6px 0 0;font-size:13px;opacity:.92}}
.wrap{{max-width:1280px;margin:0 auto;padding:24px}}
.summary{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:18px}}
.stat{{background:#fff;border:1px solid #e2e8e8;border-radius:10px;padding:12px 18px;min-width:132px}}
.stat b{{display:block;font-size:22px;color:#0d9488}}.stat span{{font-size:12px;color:#667}}
.note{{font-size:12.5px;color:#555;background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:11px 14px;margin-bottom:18px;line-height:1.65}}
.note2{{font-size:12.5px;color:#134e4a;background:#ecfeff;border:1px solid #a5f3fc;border-radius:8px;padding:11px 14px;margin-bottom:18px;line-height:1.65}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;font-size:12px}}
th,td{{padding:8px 9px;text-align:left;border-bottom:1px solid #eef2f2;vertical-align:top}}th{{background:#134e4a;color:#fff;font-weight:600}}tr:hover{{background:#f0fdfa}}
.badge{{color:#fff;border-radius:5px;padding:2px 7px;font-size:11px;font-weight:600}}
h2{{font-size:16px;color:#134e4a;margin:26px 0 10px}}
.card{{background:#fff;border:1px solid #e2e8e8;border-radius:10px;padding:14px 16px;margin-bottom:12px}}
.card-title{{font-size:15px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
.num{{background:#0d9488;color:#fff;border-radius:50%;width:22px;height:22px;display:inline-flex;align-items:center;justify-content:center;font-size:12px}}
.meta{{font-size:12px;color:#667;font-weight:400}}
.anchor{{font-size:12px;color:#0f766e;background:#f0fdfa;border-left:3px solid #0d9488;padding:6px 10px;margin-top:8px}}
.contact-line{{font-size:12px;color:#445;margin:8px 0;padding:7px 10px;background:#f8fafa;border-radius:6px}}
.ltr{{margin-top:8px;border:1px solid #e2e8e8;border-radius:8px;overflow:hidden}}
.ltr-head{{display:flex;justify-content:space-between;align-items:center;background:#f1f5f9;padding:6px 10px;font-size:12px}}
.ltr-head .ch{{font-weight:700}}.ltr-head button{{border:none;background:#0d9488;color:#fff;border-radius:5px;padding:3px 10px;cursor:pointer;font-size:12px}}
.ltr pre{{margin:0;padding:10px 12px;white-space:pre-wrap;word-wrap:break-word;font-size:12.5px;line-height:1.55;font-family:inherit}}
</style></head><body>
<header><h1>明路照明 全客户汇总与邮件开发计划</h1>
<p>来源 本地线索表 旧 marketing/ Batch001-004 + 新 minglu-leads/ 15 批（2026-09-30 至 2026-11-24）· 生成 {TODAY} · 已排除菲律宾 Megalight</p></header>
<div class="wrap">
<div class="summary">
<div class="stat"><b>{len(old)+len(new_recs)}</b><span>客户合计 去重前</span></div>
<div class="stat"><b>{len(new_recs)}</b><span>新体系去重后</span></div>
<div class="stat"><b>{n_new}</b><span>本次新增撰写</span></div>
<div class="stat"><b>{n_old}</b><span>已撰写跳过</span></div>
<div class="stat"><b>{n_wa}</b><span>WA 已验证</span></div>
<div class="stat"><b>{len(email_targets)}</b><span>邮件开发对象</span></div>
</div>
<div class="note"><b>客户开发信流程（依据工作区已验证模式）</b><br>
1 分级 按质量评分与渠道可达性排序。<br>
2 渠道 优先 WhatsApp（本机手动发送），其次 Email，最后官网表单或电话。<br>
3 首触 WhatsApp 用定制锚点开场；Email 用 D0 首封，含真实背书 CE/RoHS/ISO9001、3 年质保、深圳工厂、FOB、OEM/ODM。<br>
4 序列 D0 首封，D+3 跟进 1（认证与样品），D+7 跟进 2（案例与目录），D+14 收尾（留门）。<br>
5 去重 已撰写开发信的客户跳过撰写；已开发的客户跳过开发序列。当前无发送记录文件，开发状态需你导入或确认。<br>
6 执行边界 WhatsApp 无合规自动发送通道，全部由你本机手动发；邮件由你公司邮箱发出，本文件只提供可复制内容。<br>
7 统一签名 两处空行按你的排版偏好处理：称呼后空一行，正文末段与联系方式行之间空一行。</div>
<div class="note2"><b>重要更正</b> 此前两次交付只覆盖旧 marketing/ 的 81 家。新 minglu-leads/ 目录另有 135 家客户从未撰写开发信，本次已纳入并去重。重叠 {n_old} 家沿用旧信，不重复撰写。</div>
<h2>一 全量客户总表</h2>
<table><tr><th>#</th><th>状态</th><th>公司 / 地区</th><th>类型</th><th>WA 已验证</th><th>Email</th><th>主渠道</th><th>产品匹配</th><th>定制锚点</th><th>来源批次</th></tr>
{''.join(rows)}</table>
<h2>二 邮件开发排期（{len(email_targets)} 家）</h2>
<table><tr><th>#</th><th>客户</th><th>Email</th><th>区域</th><th>锚点</th><th>{STEPS[0]}</th><th>{STEPS[1]}</th><th>{STEPS[2]}</th><th>{STEPS[3]}</th></tr>
{''.join(seq_rows)}</table>
<h2>三 逐客户开发信与邮件序列（{n_new} 家）</h2>
<div class="cards">{''.join(cards)}</div>
</div><script>
function copy(btn){{var pre=btn.parentElement.nextElementSibling;navigator.clipboard.writeText(pre.innerText).then(function(){{var t=btn.textContent;btn.textContent='已复制';setTimeout(function(){{btn.textContent=t;}},1200);}});}}
</script></body></html>"""

OUT_HTML = f'E:/WorkBuddy/minglu-lighting/marketing/Minglu-Outreach-All-{TODAY}.html'
open(OUT_HTML, 'w', encoding='utf-8').write(html_doc)
print('WROTE', OUT_HTML)
