# -*- coding: utf-8 -*-
"""生成 WhatsApp 首批 15 家实战执行卡：产品导向话术 + 修复称呼 + 时区排期 + 发送追踪。"""
import json, re, html

P = 'E:/WorkBuddy/minglu-lighting/marketing/'
d = json.load(open(P + '_wa_batch1.json', encoding='utf-8'))

# ---- 称呼修正（原 greet() 按 24 字符截断，导致不专业）----
GREET = [
    ('A M MILLIONS', 'Hi A M MILLIONS team,'),
    ('Affordable Solar', 'Hi Affordable Solar Shop team,'),
    ('Continental Lighting', 'Hi Continental Lighting team,'),
    ('Dandy Solutions', 'Hi Dandy Solutions team,'),
    ('Emebest', 'Hi Emebest team,'),
    ('Al Mukhtar', 'Hi Al Mukhtar United team,'),
    ('Anchor General', 'Hi Anchor General Trading team,'),
    ('Bee Power', 'Hi Bee Power team,'),
    ('CSST', 'Hi CSST team,'),
    ('EcoSolaris', 'Hi EcoSolaris team,'),
    ('AMS Solar', 'Hi AMS Solar team,'),
    ('Golden SOLAR', 'Hi Golden Solar team,'),
    ('Greenergy', 'Hi Greenergy team,'),
    ('Helles Leben', 'Hi Helles Leben team,'),
    ('Grupo EIB', 'Hi Gonzalo,'),
]

def fix_greet(company, msg):
    g = None
    for key, val in GREET:
        if key.lower() in company.lower():
            g = val
            break
    if not g:
        return msg
    lines = msg.split('\n')
    lines[0] = g
    return '\n'.join(lines)

# ---- 时区 / 北京时间最佳发送窗口 ----
def tzinfo(wa, country):
    num = re.sub(r'\D', '', wa)
    if num.startswith('234'): return ('尼日利亚', 'UTC+1', '16:00–18:00', 16)
    if num.startswith('233'): return ('加纳', 'UTC+0', '17:00–19:00', 17)
    if num.startswith('254'): return ('肯尼亚', 'UTC+3', '14:00–16:00', 14)
    if num.startswith('968'): return ('阿曼', 'UTC+4', '13:00–15:00', 13)
    if num.startswith('971'): return ('阿联酋', 'UTC+4', '13:00–15:00', 13)
    if num.startswith('20'):  return ('埃及', 'UTC+2', '15:00–17:00', 15)
    if num.startswith('63'):  return ('菲律宾', 'UTC+8', '09:00–11:00', 9)
    if num.startswith('57'):  return ('哥伦比亚', 'UTC-5', '22:00–24:00', 22)
    return (country, '?', '待确认', 99)

for c in d:
    c['msg'] = fix_greet(c['company'], c['msg'])
    country, tz, window, hour = tzinfo(c['wa'], c.get('country', ''))
    c['country2'], c['tz'], c['window'], c['hour'] = country, tz, window, hour
    c['day'] = 1 if 13 <= hour <= 19 else 2   # Day1=今天下午窗口, Day2=明上午/深夜

# 回写修复后的话术到数据源
json.dump(d, open(P + '_wa_batch1.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

# ---- 排期总表（按北京时间窗口排序）----
sched = []
for c in sorted(d, key=lambda x: x['hour']):
    sched.append(
        '<tr><td>%d</td><td>D%d</td><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td></tr>' % (
            d.index(c) + 1, c['day'], html.escape(c['company'][:34]), c['country2'],
            c['window'], html.escape(c['hook'][:38])))
sched_html = '\n'.join(sched)

# ---- 卡片（按窗口排序，便于按时间顺序执行）----
cards = []
for idx, c in enumerate(sorted(d, key=lambda x: x['hour']), 1):
    orig = d.index(c) + 1
    msg = html.escape(c['msg'])
    day_cls = 'd1' if c['day'] == 1 else 'd2'
    cards.append('''<div class="card" id="card%d">
<div class="ch"><span class="num">%d</span><b>%s</b><span class="daytag %s">Day %d · 北京 %s</span><span class="reg">%s · %s</span></div>
<div class="meta">锚点: %s ｜ <a href="https://%s" target="_blank">打开 WhatsApp 聊天 ↗</a></div>
<pre id="m%d">%s</pre>
<div class="acts"><button onclick="cp('m%d',this)">复制话术</button>
<label class="chk"><input type="checkbox" id="c%d" onchange="mark(%d,this)"> 已发送</label></div>
</div>''' % (
        idx, orig, html.escape(c['company']), day_cls, c['day'], c['window'],
        c['country2'], c['tz'], html.escape(c['hook']), c['wa'], idx, msg,
        idx, idx, idx))

cards_html = '\n'.join(cards)

tpl = '''<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>明路照明 WhatsApp 首批15家 · 实战执行卡</title>
<style>
:root{--teal:#0d9488;--amber:#f59e0b;--ink:#1f2937;--mute:#6b7280;--line:#e5e7eb;--bg:#f8fafc}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,"Segoe UI",Roboto,"Microsoft YaHei",sans-serif;color:var(--ink);background:var(--bg);line-height:1.6}
.wrap{max-width:960px;margin:0 auto;padding:28px 18px 60px}
h1{font-size:24px;margin:0 0 4px}h1 em{font-style:normal;color:var(--teal)}
h2{font-size:17px;margin:26px 0 10px;padding-left:9px;border-left:4px solid var(--teal)}
.sub{color:var(--mute);font-size:14px;margin-bottom:18px}
.progress{background:#fff;border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin-bottom:18px;font-size:14px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.bar{flex:1;min-width:140px;height:8px;background:#e5e7eb;border-radius:5px;overflow:hidden}.bar>i{display:block;height:100%;width:0;background:var(--teal);transition:width .3s}
.rules{background:#fff;border:1px solid var(--line);border-left:4px solid var(--amber);border-radius:8px;padding:14px 18px;margin-bottom:20px;font-size:14px}
.rules b{color:var(--amber)}.rules ol{margin:8px 0 0;padding-left:20px}.rules li{margin:3px 0}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:8px;overflow:hidden;font-size:13px}
th{background:#f1f5f9;text-align:left;padding:8px 10px;font-weight:600}td{padding:7px 10px;border-top:1px solid var(--line)}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin-bottom:14px}
.card.sent{opacity:.55;border-color:var(--amber)}
.ch{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.ch b{font-size:15px}
.num{display:inline-flex;width:24px;height:24px;align-items:center;justify-content:center;background:var(--teal);color:#fff;border-radius:50%;font-size:12px;font-weight:700}
.daytag{font-size:11px;padding:2px 8px;border-radius:10px;font-weight:600}.daytag.d1{background:#ecfdf5;color:var(--teal)}.daytag.d2{background:#fffbeb;color:#b45309}
.reg{margin-left:auto;color:var(--mute);font-size:12px}
.meta{font-size:12px;color:var(--mute);margin:8px 0}.meta a{color:var(--teal);text-decoration:none;font-weight:600}
pre{white-space:pre-wrap;word-break:break-word;background:#f1f5f9;border-radius:6px;padding:12px 14px;font-size:13px;font-family:inherit;margin:0 0 10px}
.acts{display:flex;align-items:center;gap:16px}
button{background:var(--teal);color:#fff;border:0;border-radius:6px;padding:7px 16px;font-size:13px;cursor:pointer}
button:active{transform:scale(.97)}button.done{background:var(--amber)}
.chk{font-size:13px;color:var(--mute);cursor:pointer;display:flex;align-items:center;gap:5px}.chk input{width:15px;height:15px;cursor:pointer}
.foot{font-size:12px;color:var(--mute);margin-top:24px;text-align:center}
</style></head><body><div class="wrap">
<h1>WhatsApp 首批 <em>15 家</em> · 实战执行卡</h1>
<div class="sub">明路照明 Minglu Lighting ｜ 2026-12-03 起执行 ｜ 产品导向话术（无 FOB / 无价格）· 修复称呼 · 按北京时间窗口排序 · 勾选状态自动保存（刷新不丢）</div>
<div class="progress"><span>发送进度</span><div class="bar"><i id="pbar"></i></div><b id="pnum">0 / 15</b><button onclick="reset()" style="padding:4px 10px;font-size:11px;background:#6b7280">重置</button></div>
<div class="rules"><b>发送前 7 条硬规则</b>
<ol>
<li>话术以产品吸引为主，不提 FOB 与价格；客户问价后再进入报价流程。</li>
<li>一对一手动发，不用群发工具；每家首句已按公司名定制，发出前再扫一眼。</li>
<li>按下方「北京时间窗口」发（＝客户当地工作日上午 9–11 点）；避开周五下午与周末。</li>
<li>首条只发文字，不发 PDF / 链接 / 图片；目录等对方回复后再按需求发。</li>
<li>每天 ≤ 15 条（新号预热期）；建议 Day1 发 10 家、Day2 发 5 家更稳。</li>
<li>被读不回 = 停止，间隔 ≥ 72 小时再补触一次，不追第三次。</li>
<li>客户回复 → 先按需求发规格与实拍，再按需报价；勾选「已发送」并记录到 whatsapp-log.json。</li>
</ol></div>
<h2>发送排期总表（按北京时间窗口）</h2>
<table><thead><tr><th>#</th><th>批次</th><th>客户</th><th>国家</th><th>北京时间窗口</th><th>锚点</th></tr></thead>
<tbody>__SCHED__</tbody></table>
<h2>话术卡（按发送顺序）</h2>
__CARDS__
<div class="foot">话术为英文，可直接粘贴 ｜ 勾选状态存于本机浏览器 ｜ 发送后同步更新 whatsapp-log.json</div>
</div><script>
var LS='minglu_wa_batch1_sent';
function load(){try{return JSON.parse(localStorage.getItem(LS)||'{}')}catch(e){return{}}}
function save(s){try{localStorage.setItem(LS,JSON.stringify(s))}catch(e){}}
function refresh(){var s=load(),n=0;for(var k in s){if(s[k])n++}document.getElementById('pnum').innerText=n+' / 15';
 document.getElementById('pbar').style.width=(n/15*100)+'%';
 for(var i=1;i<=15;i++){var el=document.getElementById('c'+i);if(el)el.checked=!!s[i];var cd=document.getElementById('card'+i);if(cd)cd.className='card'+(s[i]?' sent':'')}}
function mark(i,el){var s=load();s[i]=el.checked;save(s);refresh()}
function reset(){if(confirm('清空所有已发送标记？')){save({});refresh()}}
function cp(id,btn){var t=document.getElementById(id).innerText;
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(function(){ok(btn)})}
else{var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');document.body.removeChild(a);ok(btn)}}
function ok(b){var x=b.innerText;b.innerText='已复制 ✓';b.classList.add('done');setTimeout(function(){b.innerText=x;b.classList.remove('done')},1500)}
refresh();
</script></body></html>'''

out = tpl.replace('__SCHED__', sched_html).replace('__CARDS__', cards_html)
open(P + 'Minglu-WhatsApp-Batch1-2026-12-01.html', 'w', encoding='utf-8').write(out)
print('WROTE enhanced execution card')
print('Day1:', sum(1 for c in d if c['day'] == 1), '| Day2:', sum(1 for c in d if c['day'] == 2))
print('bytes:', len(out.encode('utf-8')))
for c in sorted(d, key=lambda x: x['hour']):
    print('  D%d 北京%s | %-38s | %s' % (c['day'], c['window'], c['company'][:38], c['msg'].split('\n')[0]))
