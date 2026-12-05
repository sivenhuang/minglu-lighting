import re, glob, os
from collections import Counter

FILES = [f.replace('\\', '/') for f in glob.glob('**/*.html', recursive=True)
         if not f.replace('\\', '/').startswith(('tmp/', 'output/', '.git/', '.playwright-cli/'))]
GA = 'G-543007082'
ADS = 'AW-18267116692'
CL = 'ONaACOu2sswcEJSpuIZE'

report = {'no_ga': [], 'no_ads': [], 'no_gtagjs': [], 'noscript_after_script': [],
          'multi_gaload': [], 'dupe_id': [], 'old_ga': [], 'no_noscript': []}


def check(f):
    s = open(f, encoding='utf-8', errors='ignore').read()
    if GA not in s:
        report['no_ga'].append(f)
    if ADS not in s and CL not in s:
        report['no_ads'].append(f)
    if 'gtag/js' not in s and GA in s:
        report['no_gtagjs'].append(f)
    # gtag.js loaded n times
    n_load = s.count('gtag/js')
    if n_load > 1:
        report['multi_gaload'].append((f, n_load))
    # config calls
    n_cfg = len(re.findall(r"gtag\s*\(\s*'config'\s*,\s*'%s'" % GA, s))
    if n_cfg > 1:
        report['multi_gaload'].append((f + ' [config x%d]' % n_cfg, n_cfg))
    # noscript position
    i_script = s.find('gtag/js')
    i_nos = s.find('<noscript')
    if GA in s and i_nos == -1:
        report['no_noscript'].append(f)
    elif i_nos > -1 and i_script > -1 and i_nos < i_script:
        report['noscript_after_script'].append(f)
    # duplicate HTML ids
    ids = re.findall(r'\bid="([^"]+)"', s)
    dup = [k for k, v in Counter(ids).items() if v > 1]
    if dup:
        report['dupe_id'].append((f, dup[:6]))
    if re.search(r'G-\d{9,}', s) and not re.search(GA, s):
        others = set(re.findall(r'G-[A-Z0-9]{8,}', s)) - {GA}
        if others:
            report['old_ga'].append((f, list(others)[:3]))


for f in FILES:
    check(f)

for k, v in report.items():
    print('\n=== %s : %d ===' % (k, len(v)))
    for x in v[:20]:
        print('  ', x)
