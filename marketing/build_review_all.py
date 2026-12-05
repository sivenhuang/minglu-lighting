# -*- coding: utf-8 -*-
"""Consolidate ALL customers from both lead systems into one review file.

Rules
- Exclude PH Megalight everywhere.
- Merge old marketing/ (81) + new minglu-leads/ (134) -> 201 unique.
- Skip re-writing letters that already exist (old 81 + new 120 drafts).
- Exclude already-developed customers (13 real sends on 2026-11-25) from dev queue.
- Channel priority: WhatsApp (verified mobile) > Email > Web/Phone.
- Review only. No sending is performed by this script.
"""
import json, re, html, datetime, collections

OLD_JSON = 'E:/WorkBuddy/minglu-lighting/marketing/_customers.json'
NEW_JSON = 'E:/WorkBuddy/minglu-lighting/marketing/_outreach_all.json'
SENT_JSON = 'E:/WorkBuddy/tmp/sent_archive_2026-11-25.json'
OUT_JSON = 'E:/WorkBuddy/minglu-lighting/marketing/_review_all.json'
TODAY = datetime.date.today().isoformat()
WA_OUR = 'wa.me/8618098910947'
EMAIL_OUR = 'minglulighting@gmail.com'
EXCLUDE = ['megalight', 'megasamsotite']


def norm_key(name):
    n = str(name).lower()
    n = re.sub(r'\(.*?\)|（.*?）', '', n)
    n = re.sub(r'\b(inc|llc|corp|co|ltd|limited|fze|pte|group|holding|international|trading)\b', '', n)
    return re.sub(r'[^a-z0-9]+', '', n)


def emails(x):
    return {e.lower() for e in re.findall(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', str(x or ''))}


def esc(v):
    return html.escape(str(v) if v is not None else '')


old = json.load(open(OLD_JSON, encoding='utf-8'))
new = json.load(open(NEW_JSON, encoding='utf-8'))
sent = json.load(open(SENT_JSON, encoding='utf-8'))

sent_emails = set()
for m in sent:
    sent_emails |= emails(' '.join(m.get('recipients', [])))

# Merge: new system records carry richer fields and 4-step sequence.
merged = {}
for c in old:
    k = norm_key(c['company'])
    if any(x in str(c['company']).lower() for x in EXCLUDE):
        continue
    rec = {
        'company': c['company'], 'key': k, 'country': c.get('country', ''),
        'city': c.get('city', ''), 'region': c.get('region', ''),
        'type': c.get('type', ''), 'wa_display': c.get('wa_display', ''),
        'wa_link': c.get('wa_link', ''), 'wa_alt': c.get('wa_alt', ''),
        'phone': c.get('phone', ''), 'email': c.get('email', '') or c.get('email_raw', ''),
        'website': c.get('website', ''), 'contact': c.get('contact', ''),
        'match_en': c.get('match_en', ''), 'hook': c.get('hook', ''),
        'region_en': c.get('region_en', ''), 'primary': c.get('primary', ''),
        'source': 'marketing/ Batch001-004', 'batch': 'old',
        'letter_state': '已撰写' if (c.get('ltr_email') or c.get('ltr_wa')) else '待撰写',
        'ltr_wa': c.get('ltr_wa', ''),
        'ltr_email': c.get('ltr_email', ''), 'seq': [],
    }
    if rec['region'] == '中东':
        rec['region'] = '中东及北非'
    merged[k] = rec

for c in new:
    k = c['key']
    if any(x in c['company'].lower() for x in EXCLUDE):
        continue
    if k in merged:
        cur = merged[k]
        cur['source'] = cur['source'] + ' + ' + c['source']
        cur['batch'] = cur['batch'] + ',' + c['batch']
        # keep the richer new-system letter set when available
        if c.get('ltr_wa'):
            cur['ltr_wa'] = c['ltr_wa']
        if c.get('ltr_email'):
            cur['ltr_email'] = c['ltr_email']
        if c.get('seq'):
            cur['seq'] = c['seq']
        for f in ('wa_display', 'wa_link', 'wa_alt', 'phone', 'email', 'website',
                  'contact', 'match_en', 'hook', 'region_en', 'primary'):
            if not cur.get(f) and c.get(f):
                cur[f] = c[f]
        continue
    rec = {
        'company': c['company'], 'key': k, 'country': c.get('country', ''),
        'city': c.get('city', ''), 'region': c.get('region', ''),
        'type': c.get('type', ''), 'wa_display': c.get('wa_display', ''),
        'wa_link': c.get('wa_link', ''), 'wa_alt': c.get('wa_alt', ''),
        'phone': c.get('phone', ''), 'email': c.get('email', ''),
        'website': c.get('website', ''), 'contact': c.get('contact', ''),
        'match_en': c.get('match_en', ''), 'hook': c.get('hook', ''),
        'region_en': c.get('region_en', ''), 'primary': c.get('primary', ''),
        'source': c['source'], 'batch': c['batch'],
        'letter_state': '已撰写' if (c.get('ltr_email') or c.get('ltr_wa')) else '待撰写',
        'ltr_wa': c.get('ltr_wa', ''), 'ltr_email': c.get('ltr_email', ''),
        'seq': c.get('seq', []),
    }
    if rec['region'] == '中东':
        rec['region'] = '中东及北非'
    merged[k] = rec

records = list(merged.values())

# ---------- Data cleanup: email validity + greeting quality ----------
EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$')
CJK_RE = re.compile(r'[\u4e00-\u9fff]')

for c in records:
    # placeholder values such as （官网表单） are not real addresses
    if not EMAIL_RE.match((c.get('email') or '').strip()):
        c['email'] = ''
    c['email'] = c['email'].strip().lower()
    c['dup_email_of'] = ''

LEGAL_TAIL = re.compile(
    r'[,\s]*\b(inc\.?|llc|l\.l\.c\.?|ltd\.?|limited|co\.?|corp\.?|corporation|'
    r'fze|fzco|pte\.?\s*ltd\.?|pte|llp|plc|gmbh|s\.a\.?r\.l\.?|sarl|s\.a\.?|bv|nv)\s*$',
    re.I)

def greet_name(company):
    n = company or ''
    n = re.sub(r'[\(（][^\)）]*[\)）]', '', n).strip(' ,;|-')
    prev = None
    while prev != n:
        prev = n
        n = LEGAL_TAIL.sub('', n).strip(' ,;|-')
    return n or (company or 'there').strip()

def pick_greeting(company, contact):
    c = (contact or '').strip()
    # accept only a clean English personal/role name: 1-3 words, letters only
    if (c and not CJK_RE.search(c) and not re.search(r'[\d/|,;@()]', c)
            and len(c.split()) <= 3 and re.fullmatch(r"[A-Za-z.\-' ]{2,40}", c)):
        words = [w for w in re.split(r'[^A-Za-z]+', c) if w]
        generic = {'sales', 'info', 'admin', 'office', 'support', 'contact',
                   'customer', 'care', 'service', 'marketing', 'procurement', 'team'}
        if words and not any(w.lower() in generic for w in words):
            return c
    return f"{greet_name(company)} team"

def fix_greeting(text, company, contact):
    if not text:
        return text
    g = pick_greeting(company, contact)
    return re.sub(r'^Dear [^\n]*,', 'Dear ' + g + ',', text, count=1, flags=re.M)

for c in records:
    c['ltr_email'] = fix_greeting(c['ltr_email'], c['company'], c.get('contact', ''))
    c['seq'] = [fix_greeting(x, c['company'], c.get('contact', '')) for x in c['seq']]

# Remove the inline contact/signature block from every email letter.
# Personal mail client signature will be used instead. WhatsApp letters are untouched.
SIG_BLOCK = re.compile(
    r'\n*WhatsApp wa\.me/8618098910947 \| minglulighting@gmail\.com'
    r'\nSiven Huang\nMinglu Lighting\s*$'
)
def strip_sig(t):
    return SIG_BLOCK.sub('', t).rstrip() if t else t

OPENING_OLD = 'Siven Huang, Minglu Lighting, Shenzhen, China. '
OPENING_LINE = 'Siven, Minglu Lighting, Shenzhen, China.'
# The intro line must sit on its own paragraph: blank line before and after.
OPENING_RE = re.compile(
    r'\n*' + re.escape(OPENING_LINE) + r'\n*',
    re.M
)

def fix_opening(t):
    if not t:
        return t
    t = t.replace(OPENING_OLD, OPENING_LINE + '\n')
    t = OPENING_RE.sub('\n\n' + OPENING_LINE + '\n\n', t)
    # collapse any run of 3+ newlines introduced by the substitution
    t = re.sub(r'\n{3,}', '\n\n', t)
    return t

for c in records:
    c['ltr_email'] = fix_opening(strip_sig(c['ltr_email']))
    c['seq'] = [fix_opening(strip_sig(x)) for x in c['seq']]

# Mark already-developed by recipient email (reliable); name fallback for safety.
sent_keys = {norm_key(m['name']) for m in sent}
for c in records:
    hit = emails(' '.join([c['email'], c.get('phone', ''), c['company']])) & sent_emails
    c['developed'] = bool(hit) or (c['key'] in sent_keys)
    c['dev_date'] = '2026-11-25' if c['developed'] else ''
    c['action'] = ('已开发 停止跟进' if c['developed'] else
                   ('待撰写' if c['letter_state'] == '待撰写' else '已撰写 待开发'))

# Ranking: not developed, has letter, score by channel then region.
ch_order = {'WhatsApp': 0, 'Email': 1, 'Web / Phone': 2, '': 3}
records.sort(key=lambda c: (c['developed'], c['letter_state'] == '待撰写',
                            ch_order.get(c['primary'], 3), c['region'], c['company']))

total = len(records)
developed = [c for c in records if c['developed']]
drafted = [c for c in records if not c['developed'] and c['letter_state'] == '已撰写']
pending = [c for c in records if not c['developed'] and c['letter_state'] == '待撰写']
email_targets = []
_seen_mail = {}
for c in records:
    if c['developed'] or not c['email']:
        continue
    if c['email'] in _seen_mail:
        c['dup_email_of'] = _seen_mail[c['email']]
        continue
    _seen_mail[c['email']] = c['company']
    email_targets.append(c)
wa_ready = [c for c in records if not c['developed'] and c['wa_link']]

print('TOTAL unique:', total)
print('Already developed (excluded):', len(developed))
print('Already drafted, not developed:', len(drafted))
print('Pending draft:', len(pending))
print('Email targets (not developed):', len(email_targets))
print('WA ready (not developed):', len(wa_ready))
print('Regions:', dict(collections.Counter(c['region'] for c in records)))
print('Developed names:', [c['company'][:40] for c in developed])

json.dump(records, open(OUT_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('WROTE', OUT_JSON)

# ---------------- HTML ----------------
def schedule_dates():
    d = datetime.date.today()
    d += datetime.timedelta(days=(7 - d.weekday()) % 7 or 7)
    return [d + datetime.timedelta(days=off) for off in (0, 3, 7, 14)]

DATES = schedule_dates()
STEPS = ['D0 首封', 'D+3 跟进1', 'D+7 跟进2', 'D+14 收尾']

status_color = {'已开发 停止跟进': '#dc2626', '待撰写': '#d97706', '已撰写 待开发': '#0d9488'}
rows = []
for i, c in enumerate(records, 1):
    wa = f'<a href="https://{c["wa_link"]}" target="_blank">{esc(c["wa_display"])}</a>' if c['wa_link'] else 'n/a'
    rows.append(f"""<tr>
<td>{i}</td><td><span class="badge" style="background:{status_color[c['action']]}">{c['action']}</span></td>
<td><b>{esc(c['company'])}</b><br><small>{esc(c['country'])}{(' / '+esc(c['city'])) if c['city'] else ''} · {esc(c['region'])}</small></td>
<td>{esc(c['type'])}</td><td>{wa}</td><td>{esc(c['email']) or 'n/a'}</td><td>{esc(c['primary'])}</td>
<td>{esc(c['match_en'])}</td><td>{esc(c['hook'])}</td><td>{esc(c['source'])}</td></tr>""")

defect_rows = []
for c in records:
    m = re.search(r'Dear ([^\n]+)', c['ltr_email'])
    if m and (not m.group(1).strip(', ') or re.search(r'[，。、]', m.group(1))):
        defect_rows.append(f"""<tr><td>{esc(c['company'])}</td><td>{esc(c['email'])}</td>
<td><code>{esc(m.group(1))}</code></td><td>{c['action']}</td></tr>""")

seq_rows = []
for i, c in enumerate(email_targets, 1):
    seq_rows.append(f"""<tr><td>{i}</td><td><b>{esc(c['company'])}</b></td><td>{esc(c['email'])}</td>
<td>{esc(c['region'])}</td><td>{esc(c['hook'])}</td>
<td>{DATES[0].isoformat()}</td><td>{DATES[1].isoformat()}</td><td>{DATES[2].isoformat()}</td><td>{DATES[3].isoformat()}</td></tr>""")

dev_rows = []
for i, c in enumerate(developed, 1):
    dev_rows.append(f"""<tr><td>{i}</td><td><b>{esc(c['company'])}</b></td><td>{esc(c['email'])}</td>
<td>{esc(c['region'])}</td><td>2026-11-25</td></tr>""")

# letter cards: all customers with a letter, developed marked clearly
cards = []
for i, c in enumerate(records, 1):
    if not c['ltr_email'] and not c['ltr_wa']:
        continue
    color = '#dc2626' if c['developed'] else ('#0d9488' if c['primary'] == 'WhatsApp' else '#2563eb')
    blocks = []
    if c['ltr_wa']:
        blocks.append(f"""<div class="ltr"><div class="ltr-head"><span class="ch">WhatsApp 首触</span><button onclick="copy(this)">Copy</button></div><pre>{esc(c['ltr_wa'])}</pre></div>""")
    if c['ltr_email']:
        blocks.append(f"""<div class="ltr"><div class="ltr-head"><span class="ch">Email D0 首封</span><button onclick="copy(this)">Copy</button></div><pre>{esc(c['ltr_email'])}</pre></div>""")
    labels = ['D+3 跟进1', 'D+7 跟进2', 'D+14 收尾']
    for j, ltr in enumerate(c['seq']):
        blocks.append(f"""<div class="ltr"><div class="ltr-head"><span class="ch">{labels[j]}</span><button onclick="copy(this)">Copy</button></div><pre>{esc(ltr)}</pre></div>""")
    warn = '<div class="warn">已开发 停止跟进 保留存档</div>' if c['developed'] else ''
    cards.append(f"""<div class="card">
<div class="card-title"><span class="num">{i}</span><b>{esc(c['company'])}</b>
<span class="badge" style="background:{color}">{c['action']}</span>
<span class="meta">{esc(c['country'])} · {esc(c['region'])} · {esc(c['primary'])}</span></div>
<div class="anchor">锚点 <b>{esc(c['hook'])}</b> · 产品 {esc(c['match_en'])}</div>
{warn}{''.join(blocks)}</div>""")

html_doc = f"""<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>明路照明 客户汇总与开发审查 {TODAY}</title><style>
*{{box-sizing:border-box}}body{{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;margin:0;background:#f5f7f8;color:#1a2b2b}}
header{{background:#0d9488;color:#fff;padding:22px 28px}}header h1{{margin:0;font-size:20px}}header p{{margin:6px 0 0;font-size:13px;opacity:.92}}
.wrap{{max-width:1320px;margin:0 auto;padding:24px}}
.summary{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:18px}}
.stat{{background:#fff;border:1px solid #e2e8e8;border-radius:10px;padding:12px 18px;min-width:130px}}
.stat b{{display:block;font-size:22px;color:#0d9488}}.stat span{{font-size:12px;color:#667}}
.note{{font-size:12.5px;color:#555;background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:11px 14px;margin-bottom:18px;line-height:1.65}}
.note2{{font-size:12.5px;color:#134e4a;background:#ecfeff;border:1px solid #a5f3fc;border-radius:8px;padding:11px 14px;margin-bottom:18px;line-height:1.65}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;font-size:12px}}
th,td{{padding:8px 9px;text-align:left;border-bottom:1px solid #eef2f2;vertical-align:top}}th{{background:#134e4a;color:#fff;font-weight:600}}tr:hover{{background:#f0fdfa}}
.badge{{color:#fff;border-radius:5px;padding:2px 7px;font-size:11px;font-weight:600;white-space:nowrap}}
h2{{font-size:16px;color:#134e4a;margin:26px 0 10px}}
.card{{background:#fff;border:1px solid #e2e8e8;border-radius:10px;padding:14px 16px;margin-bottom:12px}}
.card-title{{font-size:15px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
.num{{background:#0d9488;color:#fff;border-radius:50%;width:22px;height:22px;display:inline-flex;align-items:center;justify-content:center;font-size:12px}}
.meta{{font-size:12px;color:#667;font-weight:400}}
.anchor{{font-size:12px;color:#0f766e;background:#f0fdfa;border-left:3px solid #0d9488;padding:6px 10px;margin-top:8px}}
.warn{{font-size:12px;color:#b91c1c;background:#fef2f2;border-left:3px solid #dc2626;padding:6px 10px;margin-top:8px}}
.ltr{{margin-top:8px;border:1px solid #e2e8e8;border-radius:8px;overflow:hidden}}
.ltr-head{{display:flex;justify-content:space-between;align-items:center;background:#f1f5f9;padding:6px 10px;font-size:12px}}
.ltr-head .ch{{font-weight:700}}.ltr-head button{{border:none;background:#0d9488;color:#fff;border-radius:5px;padding:3px 10px;cursor:pointer;font-size:12px}}
.ltr pre{{margin:0;padding:10px 12px;white-space:pre-wrap;word-wrap:break-word;font-size:12.5px;line-height:1.55;font-family:inherit}}
</style></head><body>
<header><h1>明路照明 客户汇总与开发审查</h1>
<p>来源 旧 marketing/ Batch001-004 + 新 minglu-leads/ 15 批 · 生成 {TODAY} · 已排除菲律宾 Megalight</p></header>
<div class="wrap">
<div class="summary">
<div class="stat"><b>{total}</b><span>全量客户 去重后</span></div>
<div class="stat"><b>{len(drafted)}</b><span>已撰写 待开发</span></div>
<div class="stat"><b>{len(pending)}</b><span>待撰写</span></div>
<div class="stat"><b>{len(developed)}</b><span>已开发 剔除</span></div>
<div class="stat"><b>{len(wa_ready)}</b><span>WA 可触达</span></div>
<div class="stat"><b>{len(email_targets)}</b><span>邮件开发对象</span></div>
</div>
<div class="note2"><b>本次定位</b> 汇总审查。已发现 2026-11-25 22:20 至 22:28 从 minglulighting@gmail.com 实际发出 13 封开发信，来源 tmp/sent_archive_2026-11-25.json。这 13 家已标记为「已开发 停止跟进」，从开发排期中剔除。本文件不执行任何发送。</div>
<div class="note"><b>客户开发信流程</b><br>
1 汇总 两套线索体系统一去重，排除 Megalight。<br>
2 状态 已撰写开发信的客户跳过重写；已实际发信的客户跳过开发。<br>
3 渠道 优先 WhatsApp 已验证手机号，其次 Email，最后官网表单或电话。<br>
4 首触 WhatsApp 用定制锚点开场；Email 用 D0 首封，含 CE/RoHS/ISO9001、3 年质保、深圳工厂、FOB、OEM/ODM。<br>
5 序列 D0 首封，D+3 认证与样品，D+7 案例与目录，D+14 收尾。<br>
6 执行 WhatsApp 由你本机手动发送；邮件由你公司邮箱发出。本文件只提供可复制内容。<br>
7 排版 称呼后空一行。邮件正文已移除内嵌联系方式与署名，发送时由你的邮箱签名统一提供。WhatsApp 信件保留直达号。</div>
<h2>一 全量客户总表 {total} 家</h2>
<table><tr><th>#</th><th>状态</th><th>公司 / 地区</th><th>类型</th><th>WA 已验证</th><th>Email</th><th>主渠道</th><th>产品匹配</th><th>定制锚点</th><th>来源</th></tr>
{''.join(rows)}</table>
<h2>二 已开发客户 停止跟进 {len(developed)} 家</h2>
<table><tr><th>#</th><th>公司</th><th>Email</th><th>区域</th><th>发信日期</th></tr>
{''.join(dev_rows)}</table>
<h2>三 邮件开发排期 {len(email_targets)} 家</h2>
<table><tr><th>#</th><th>客户</th><th>Email</th><th>区域</th><th>锚点</th><th>{STEPS[0]}</th><th>{STEPS[1]}</th><th>{STEPS[2]}</th><th>{STEPS[3]}</th></tr>
{''.join(seq_rows)}</table>
<h2>四 待修信件 {len(defect_rows)} 封 称呼异常</h2>
<div class="note">以下信件源数据联系人字段为中文描述而非人名，旧版生成时把中文剥掉后称呼变成空或乱码。已撰写规则下本次未自动重写，供你审查时决定是否批量修复。</div>
<table><tr><th>公司</th><th>Email</th><th>当前称呼</th><th>状态</th></tr>
{''.join(defect_rows)}</table>
<h2>五 开发信存档与待发内容</h2>
<div class="cards">{''.join(cards)}</div>
</div><script>
function copy(btn){{var pre=btn.parentElement.nextElementSibling;navigator.clipboard.writeText(pre.innerText).then(function(){{var t=btn.textContent;btn.textContent='已复制';setTimeout(function(){{btn.textContent=t;}},1200);}});}}
</script></body></html>"""

OUT_HTML = f'E:/WorkBuddy/minglu-lighting/marketing/Minglu-Review-All-{TODAY}.html'
open(OUT_HTML, 'w', encoding='utf-8').write(html_doc)
print('WROTE', OUT_HTML, '| size KB', round(len(html_doc) / 1024))
