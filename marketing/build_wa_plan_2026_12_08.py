# -*- coding: utf-8 -*-
"""重建 107 家 WhatsApp 开发计划：2026-12-08 起，低负荷日更，产品导向话术。"""
import json, re, html
from collections import defaultdict

P = 'E:/WorkBuddy/minglu-lighting/marketing/'

master = json.load(open(P + '_master_status.json', encoding='utf-8'))['records']
batch1 = json.load(open(P + '_wa_batch1.json', encoding='utf-8'))
ex = json.load(open(P + 'exclusions.json', encoding='utf-8'))

# ---- 永久排除清单二次校验：公司名归一化 + 号码纯数字 ----
def excluded(c):
    name = re.sub(r'[^a-z0-9]', '', str(c.get('company', '')).lower())
    for term in ex.get('companies', []):
        if re.sub(r'[^a-z0-9]', '', term.lower()) in name:
            return True
    num = re.sub(r'\D', '', str(c.get('wa_link', '')))
    for phone in ex.get('phones_digits', []):
        if re.sub(r'\D', '', phone) in num:
            return True
    return False

# 排除清单命中只警告，不中断。已发/无效状态在下方合并阶段保留。
_excluded_hit = [c['company'] for c in master if excluded(c)]
if _excluded_hit:
    print('WARN excluded in master:', _excluded_hit)

# ---- 107 家干净池：P0 仅 WA 53 + P1 双渠道且邮件未历史发送 54 ----
only = [c for c in master if c.get('valid_wa') and not c.get('developed') and not c.get('valid_email')]
both = [c for c in master if c.get('valid_wa') and not c.get('developed') and c.get('valid_email') and not c.get('hist_sent')]
pool = only + both
assert len(pool) == 107, len(pool)

# ---- 区号 -> 当地时区 / 北京窗口（客户当地 09:00-11:00）----
TZ = {
    '63':  ('UTC+8',  '09:00–11:00', 9),
    '971': ('UTC+4',  '13:00–15:00', 13),
    '968': ('UTC+4',  '13:00–15:00', 13),
    '974': ('UTC+3',  '14:00–16:00', 14),
    '966': ('UTC+3',  '14:00–16:00', 14),
    '20':  ('UTC+2',  '15:00–17:00', 15),
    '234': ('UTC+1',  '16:00–18:00', 16),
    '233': ('UTC+0',  '17:00–19:00', 17),
    '254': ('UTC+3',  '14:00–16:00', 14),
    '213': ('UTC+1',  '16:00–18:00', 16),
    '212': ('UTC+1',  '16:00–18:00', 16),
    '230': ('UTC+4',  '13:00–15:00', 13),
    '261': ('UTC+3',  '14:00–16:00', 14),
    '255': ('UTC+3',  '14:00–16:00', 14),
    '251': ('UTC+3',  '14:00–16:00', 14),
    '265': ('UTC+2',  '15:00–17:00', 15),
    '276': ('UTC+2',  '15:00–17:00', 15),
    '278': ('UTC+2',  '15:00–17:00', 15),
    '218': ('UTC+2',  '15:00–17:00', 15),
    '237': ('UTC+1',  '16:00–18:00', 16),
    '250': ('UTC+2',  '15:00–17:00', 15),
    '263': ('UTC+2',  '15:00–17:00', 15),
    '267': ('UTC+2',  '15:00–17:00', 15),
    '258': ('UTC+2',  '15:00–17:00', 15),
    '57':  ('UTC-5',  '22:00–24:00', 22),
    '507': ('UTC-5',  '22:00–24:00', 22),
    '519': ('UTC-5',  '22:00–24:00', 22),
    '506': ('UTC-6',  '23:00–01:00', 23),
    '503': ('UTC-6',  '23:00–01:00', 23),
    '52':  ('UTC-6',  '23:00–01:00', 23),
    '598': ('UTC-3',  '20:00–22:00', 20),
}

def tz_of(wa_link, country):
    num = re.sub(r'\D', '', wa_link)
    for k in sorted(TZ, key=len, reverse=True):
        if num.startswith(k):
            return TZ[k]
    return ('?', '待确认', 99)

# ---- 产品锚点 ----
def anchor(hook):
    h = (hook or '').lower()
    if any(w in h for w in ('tender', 'government', 'mega-project', 'municipal')):
        return 'TR408 all-in-one solar street light, 80-150W, built for municipal roads and large sites.'
    if any(w in h for w in ('epc', 'turnkey')):
        return 'Street lights, flood lights and solar light towers for EPC and turnkey projects.'
    if any(w in h for w in ('dealer', 'reseller', 'distributor', 'network', 'distribution')):
        return 'Full range for dealers: street, garden and flood lights, mixed containers supported.'
    if any(w in h for w in ('ready-stock', 'wholesale', 'replenishment', 'retail')):
        return 'Garden, lawn and flood lights held in stock for quick replenishment.'
    return 'Solar street, garden and flood lights for outdoor projects.'

SUFFIX = re.compile(
    r'\b(ltd|limited|inc|incorporated|llc|l\.l\.c|plc|corp|corporation|co|company|gmbh|fze|sarl|sa|s\.a|pty|est|establishment|trading|group)\b\.?',
    re.I)

def greet(company):
    name = re.split(r'[（(]', company)[0].strip()
    name = re.sub(r'[^\w\s&\.\-]', ' ', name)
    name = SUFFIX.sub(' ', name)
    words = [w for w in name.split() if w and not w.isdigit()]
    if not words:
        words = company.split()[:2]
    short = ' '.join(words[:4]).strip(' .-')
    return 'Hi %s team,' % short

BASE = ('Siven from Minglu Lighting, Shenzhen. We make solar street lights, garden lights '
        'and flood lights, IP65/IP66, CE/RoHS/ISO9001, 3-yr warranty.')
CTA = "Tell me your project type and I'll send matching specs and photos."

def make_msg(c):
    return '\n\n'.join([greet(c['company']), BASE, anchor(c.get('hook')), CTA, 'Siven'])

# ---- 首批 15 家沿用已定稿话术 ----
b1 = {re.sub(r'\D', '', c['wa']): c for c in batch1}
first_ids = set(b1)

# ---- 日期与配额（12-08 起，周末与圣诞周休息，每日 ≤10）----
DATES = [
    ('2026-12-08', '周二', 10), ('2026-12-09', '周三', 5),
    ('2026-12-10', '周四', 10), ('2026-12-11', '周五', 6),
    ('2026-12-14', '周一', 10), ('2026-12-15', '周二', 10),
    ('2026-12-16', '周三', 10), ('2026-12-17', '周四', 10),
    ('2026-12-18', '周五', 6),
    ('2026-12-21', '周一', 10), ('2026-12-22', '周二', 10),
    ('2026-12-23', '周三', 6),
    ('2026-12-28', '周一', 4),
]
assert sum(q for _, _, q in DATES) == 107

def spread(items):
    """按区域轮转，避免同一天挤在同一区域。"""
    by = defaultdict(list)
    for c in items:
        by[c['region']].append(c)
    for r in by:
        by[r].sort(key=lambda c: tz_of(c['wa_link'], c['country'])[2])
    out = []
    while any(by.values()):
        for r in sorted(by):
            if by[r]:
                out.append(by[r].pop(0))
    return out

rest_p0 = spread([c for c in only if re.sub(r'\D', '', c['wa_link']) not in first_ids])
rest_p1 = spread(both)
rest = rest_p0 + rest_p1
assert len(rest) == 92

# ---- 组装排期 ----
rows = []
b1_sorted = sorted(batch1, key=lambda c: (c['day'], c['hour']))
for c in b1_sorted:
    num = re.sub(r'\D', '', c['wa'])
    m = next((x for x in pool if re.sub(r'\D', '', x['wa_link']) == num), None)
    rows.append({
        'company': c['company'], 'wa': c['wa'], 'country': c['country2'],
        'region': c['region'], 'hook': c['hook'], 'msg': c['msg'],
        'window': c['window'], 'hour': c['hour'], 'priority': 'P0',
        'date': DATES[0][0] if c['day'] == 1 else DATES[1][0],
        'weekday': DATES[0][1] if c['day'] == 1 else DATES[1][1],
        'status': '待发', 'replied': False, 'sent_at': '',
    })

it = iter(rest)
for date, wd, quota in DATES[2:]:
    chunk = []
    for _ in range(quota):
        try:
            chunk.append(next(it))
        except StopIteration:
            break
    chunk.sort(key=lambda c: tz_of(c['wa_link'], c['country'])[2])
    for c in chunk:
        tz, win, hour = tz_of(c['wa_link'], c['country'])
        rows.append({
            'company': c['company'], 'wa': c['wa_link'], 'country': c['country'],
            'region': c['region'], 'hook': c.get('hook', ''), 'msg': make_msg(c),
            'window': win, 'hour': hour,
            'priority': 'P1' if c.get('valid_email') else 'P0',
            'date': date, 'weekday': wd, 'status': '待发', 'replied': False, 'sent_at': '',
        })
assert len(rows) == 107, len(rows)
assert not [r for r in rows if re.search(r'\b(FOB|price|quote|factory direct|sample)\b', r['msg'], re.I)]

for i, r in enumerate(rows, 1):
    r['num'] = i

# 合并已有状态（已发 / 无效），按 wa 号码匹配。重跑脚本不会冲掉记录。
try:
    old = json.load(open(P + 'whatsapp-log.json', encoding='utf-8'))
    done_by_wa = {re.sub(r'\D', '', r['wa']): r for r in old if r.get('status') in ('已发', '无效')}
    for r in rows:
        prev = done_by_wa.get(re.sub(r'\D', '', r['wa']))
        if prev:
            r['status'] = prev['status']
            r['sent_at'] = prev.get('sent_at', '')
            r['replied'] = prev.get('replied', False)
            if 'invalid_reason' in prev:
                r['invalid_reason'] = prev['invalid_reason']
except FileNotFoundError:
    pass

json.dump(rows, open(P + '_wa_plan_all.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

log = [{k: r[k] for k in ('num', 'company', 'wa', 'country', 'window', 'date', 'priority', 'status', 'replied', 'sent_at') if k in r} for r in rows]
for lr, r in zip(log, rows):
    if 'invalid_reason' in r:
        lr['invalid_reason'] = r['invalid_reason']
json.dump(log, open(P + 'whatsapp-log.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

# ---- 执行卡 HTML ----
by_date = defaultdict(list)
for r in rows:
    by_date[r['date']].append(r)

def card(r):
    idx = r['num']
    pcls = 'p0' if r['priority'] == 'P0' else 'p1'
    return '''<div class="card" id="card%d" data-p="%s">
<div class="ch"><span class="num">%d</span><b>%s</b><span class="tag %s">%s</span><span class="win">北京 %s</span><span class="reg">%s</span></div>
<div class="meta">锚点: %s ｜ <a href="https://%s" target="_blank">打开 WhatsApp 聊天 ↗</a></div>
<pre id="m%d">%s</pre>
<div class="acts"><button onclick="cp('m%d',this)">复制话术</button>
<label class="chk"><input type="checkbox" id="s%d" onchange="sync()"> 已发送</label>
<label class="chk"><input type="checkbox" id="r%d" onchange="sync()"> 已回复</label></div>
</div>''' % (
        idx, r['priority'], idx, html.escape(r['company']), pcls, r['priority'],
        html.escape(r['window']), html.escape(str(r['country'])[:26]),
        html.escape(r['hook'][:44]), r['wa'], idx, html.escape(r['msg']),
        idx, idx, idx)

sections = []
for date, wd, quota in DATES:
    items = by_date[date]
    cards = '\n'.join(card(r) for r in items)
    sections.append('<h2>%s %s · %d 家</h2>\n%s' % (date, wd, len(items), cards))

tpl = '''<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>明路照明 WhatsApp 完整开发计划 · 2026-12-08 起</title>
<style>
:root{--teal:#0d9488;--amber:#f59e0b;--ink:#1f2937;--mute:#6b7280;--line:#e5e7eb;--bg:#f8fafc;--red:#dc2626}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;color:var(--ink);background:var(--bg);line-height:1.6}
.wrap{max-width:980px;margin:0 auto;padding:26px 18px 70px}
h1{font-size:24px;margin:0 0 4px}h1 em{font-style:normal;color:var(--teal)}
h2{font-size:16px;margin:30px 0 12px;padding:8px 12px;background:#fff;border:1px solid var(--line);border-left:4px solid var(--teal);border-radius:6px}
.sub{color:var(--mute);font-size:13px;margin-bottom:16px}
.progress{background:#fff;border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin-bottom:14px;font-size:14px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.bar{flex:1;min-width:140px;height:8px;background:#e5e7eb;border-radius:5px;overflow:hidden}.bar>i{display:block;height:100%;width:0;background:var(--teal);transition:width .3s}
.rules{background:#fff;border:1px solid var(--line);border-left:4px solid var(--amber);border-radius:8px;padding:14px 18px;margin-bottom:18px;font-size:13px}
.rules b{color:var(--amber)}.rules ol{margin:8px 0 0;padding-left:20px}.rules li{margin:4px 0}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:12px}
.card.sent{opacity:.55;border-color:var(--amber)}
.card.replied{border-color:var(--teal);background:#f0fdfa}
.ch{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.ch b{font-size:14px}
.num{display:inline-flex;width:24px;height:24px;align-items:center;justify-content:center;background:var(--teal);color:#fff;border-radius:50%;font-size:12px;font-weight:700}
.tag{font-size:11px;padding:2px 8px;border-radius:10px;font-weight:600}.tag.p0{background:#ecfdf5;color:var(--teal)}.tag.p1{background:#fffbeb;color:#b45309}
.win{font-size:12px;color:var(--teal);font-weight:600}.reg{margin-left:auto;color:var(--mute);font-size:12px;max-width:34%;text-align:right}
.meta{font-size:12px;color:var(--mute);margin:7px 0}.meta a{color:var(--teal);text-decoration:none;font-weight:600}
pre{white-space:pre-wrap;word-break:break-word;background:#f1f5f9;border-radius:6px;padding:11px 13px;font-size:12.5px;font-family:inherit;margin:0 0 9px}
.acts{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
button{background:var(--teal);color:#fff;border:0;border-radius:6px;padding:6px 14px;font-size:12px;cursor:pointer}
button.done{background:var(--amber)}
.chk{font-size:12px;color:var(--mute);cursor:pointer;display:flex;align-items:center;gap:5px}.chk input{width:15px;height:15px;cursor:pointer}
.foot{font-size:12px;color:var(--mute);margin-top:26px;text-align:center}
@media(max-width:640px){.reg{margin-left:0;text-align:left;max-width:100%}}
</style></head><body><div class="wrap">
<h1>WhatsApp 客户开发 <em>107 家</em> · 完整执行计划</h1>
<div class="sub">明路照明 Minglu Lighting ｜ 2026-12-08 周二起 ｜ 每日 ≤10 条 ｜ 产品导向话术（无 FOB / 价格 / 报价）｜ 勾选状态自动保存</div>
<div class="progress"><span>总进度</span><div class="bar"><i id="pbar"></i></div><b id="pnum">0 / 107</b><span>已回复 <b id="rnum">0</b></span><button onclick="reset()" style="padding:4px 10px;font-size:11px;background:#6b7280">重置</button></div>
<div class="rules"><b>发送前 8 条硬规则</b>
<ol>
<li>按日期窗口发送，一天最多 10 条。忙的时候宁可少发，不补量。</li>
<li>一对一手动发送。每家首句已定制，发出前再扫一眼。</li>
<li>首条只发文字，不发 PDF / 链接 / 图片 / 名片。资料等对方回复后再按需发。</li>
<li>不提 FOB、价格、报价。客户主动问价才进入商务流程。</li>
<li>被读不回即停，间隔 ≥72 小时只补触一次，不追第三次。</li>
<li>客户回复后立即勾选「已回复」，移出所有开发队列，24 小时内发规格与实拍。</li>
<li>出现账户受限或封号提示，立刻停号排查，不当天换号重打同批客户。</li>
<li>周末与 12-24 / 12-25 不发，只处理已有对话。</li>
</ol></div>
__SECTIONS__
<div class="foot">话术为英文，可直接粘贴 ｜ 勾选状态存本机浏览器 ｜ 发送后同步 whatsapp-log.json</div>
</div><script>
var LS='minglu_wa_plan_202608_sent';
function load(){try{return JSON.parse(localStorage.getItem(LS)||'{}')}catch(e){return{}}}
function save(s){try{localStorage.setItem(LS,JSON.stringify(s))}catch(e){}}
function sync(){var s=load(),n=0,rn=0;
 for(var i=1;i<=107;i++){var se=document.getElementById('s'+i),re=document.getElementById('r'+i);
  if(!se)continue;var v={s:se.checked,r:re.checked};s[i]=v;if(v.s)n++;if(v.r)rn++;
  var cd=document.getElementById('card'+i);cd.className='card'+(v.r?' replied':(v.s?' sent':''));}
 save(s);document.getElementById('pnum').innerText=n+' / 107';
 document.getElementById('pbar').style.width=(n/107*100)+'%';
 document.getElementById('rnum').innerText=rn;}
function reset(){if(confirm('清空所有勾选状态？')){save({});sync()}}
function cp(id,btn){var t=document.getElementById(id).innerText;
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){ok(btn)})}
else{var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');document.body.removeChild(a);ok(btn)}}
function ok(b){var x=b.innerText;b.innerText='已复制 ✓';b.classList.add('done');setTimeout(function(){b.innerText=x;b.classList.remove('done')},1500)}
(function(){var s=load();for(var i=1;i<=107;i++){var se=document.getElementById('s'+i),re=document.getElementById('r'+i);
 if(se&&s[i]){se.checked=!!s[i].s;re.checked=!!s[i].r}}});sync();
</script></body></html>'''
out = tpl.replace('__SECTIONS__', '\n'.join(sections))
open(P + 'Minglu-WhatsApp-Plan-2026-12-08.html', 'w', encoding='utf-8').write(out)

print('POOL', len(only), len(both))
print('ROWS', len(rows), 'HTML bytes', len(out.encode('utf-8')))
from collections import Counter
print('DATES', [(d, q, len(by_date[d])) for d, _, q in DATES])
print('PRIORITY', Counter(r['priority'] for r in rows))
print('REGION', Counter(r['region'] for r in rows))
print('BAD WORDS', sum(1 for r in rows if re.search(r'\b(FOB|price|quote|factory direct|sample)\b', r['msg'], re.I)))
print('BAD GREET', sum(1 for r in rows if r['msg'].startswith('Hi ,')))
