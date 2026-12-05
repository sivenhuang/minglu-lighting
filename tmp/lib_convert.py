import re, json, io, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def read(pid):
    return open(os.path.join(BASE,'product',pid+'.html'), encoding='utf-8').read()

def save(pid, s):
    open(os.path.join(BASE,'product',pid+'.html'),'w',encoding='utf-8',newline='').write(s)

def set_description(s, text):
    """Replace meta/og/twitter descriptions and JSON-LD Product description."""
    n = 0
    for pat in (r'(<meta name="description" content=")[^"]*(")',
                r'(<meta property="og:description" content=")[^"]*(")',
                r'(<meta name="twitter:description" content=")[^"]*(")'):
        s, k = re.subn(pat, lambda m: m.group(1)+text+m.group(2), s, count=1)
        n += k
    # JSON-LD product description (first "description": in the Product block)
    i = s.find('"@type": "Product"')
    if i > 0:
        j = s.find('"description":', i)
        k = s.find('\n', j)
        line = s[j:k]
        newline_ = '  "description": %s,' % json.dumps(text, ensure_ascii=False)
        s = s[:j] + newline_ + s[k:]
        n += 1
    return s, n

def rebuild_specs(s, groups):
    """groups: list of (group_title, [(label, value), ...])"""
    out = ['                    <tbody>']
    for g, rows in groups:
        out.append('                        <tr class="spec-group"><td colspan="2">%s</td></tr>' % g)
        for label, val in rows:
            out.append('                        <tr><td>%s</td><td>%s</td></tr>' % (label, val))
    out.append('                    </tbody>')
    new = '\n'.join(out)
    s2, k = re.subn(r'<tbody>.*?</tbody>', new, s, count=1, flags=re.S)
    return s2, k

def apply(s, pairs):
    log = []
    for old, new in pairs:
        c = s.count(old)
        log.append((c, old[:60]))
        s = s.replace(old, new)
    return s, log

def verify(pid, model, expect_absent=()):
    s = read(pid)
    bad = []
    for t in expect_absent:
        if t in s:
            bad.append((t, s.count(t)))
    # json-ld
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            json.loads(b)
        except Exception as e:
            bad.append(('JSON-LD', str(e)[:80]))
    div = (len(re.findall(r'<div\b', s)), s.count('</div>'))
    print('  %s: model=%s div=%s/%s 残留=%s' % (pid, model, div[0], div[1], bad if bad else '无'))
    return s
