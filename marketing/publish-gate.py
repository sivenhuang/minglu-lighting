#!/usr/bin/env python3
"""发布闸门：推送前一条命令跑完所有发布前检查。

用法：
  python marketing/publish-gate.py              # 本地全量检查
  python marketing/publish-gate.py --online     # 追加线上图片可达性检查（curl + UA）
  python marketing/publish-gate.py --json       # JSON 输出，便于 CI 消费

检查项（ERROR 必须清零才可推送）：
  1. 图片索引数 == 磁盘图片数（防 git add -u 漏提交新文件）
  2. 工作区无未提交改动（防 local 与远端不一致）
  3. 所有 HTML/JS 引用的图片在本地可达
  4. 96 个产品页四源一致：HTML 缩略图 == data.js galleryImages == JSON-LD image，
     详情图 HTML == data.js detailImages
  5. 所有 JSON-LD 可解析
  6. sitemap 格式合法、loc 无重复、lastmod 为 YYYY-MM-DD
  7. 版本号引用统一（products-data.js / main.js / style.css 无混杂版本）
  8. --online 时用 curl + UA 全量验证线上图片可达
  9. 公开页面无第三方联系邮箱（白名单 minglulighting@gmail.com 与表单占位 you@company.com）
  10. 公开页面 title ≤65、meta description ≤165、相对内链真实存在

退出码：0 = 全通过，1 = 有 ERROR。
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

errors = []
warnings = []
checks = []

IMG_ROOT = 'assets/images'


def check(name, fn):
    try:
        msgs = fn()
        if msgs:
            errors.extend((name, m) for m in msgs)
            checks.append((name, 'FAIL', len(msgs)))
        else:
            checks.append((name, 'OK', 0))
    except Exception as e:
        errors.append((name, 'EXCEPTION: ' + str(e)))
        checks.append((name, 'FAIL', 1))


def text_files():
    return [f.replace('\\', '/') for f in glob.glob('**/*', recursive=True)
            if f.lower().endswith(('.html', '.js', '.xml', '.css'))
            and not f.replace('\\', '/').startswith(('tmp/', 'output/', '.git/', 'node_modules/'))]


def git(*args):
    return subprocess.check_output(['git'] + list(args), stderr=subprocess.DEVNULL).decode('utf-8', errors='ignore')


# 1. image index vs disk
def c_image_count():
    idx = len([x for x in git('ls-tree', '-r', '--name-only', 'HEAD', IMG_ROOT).splitlines() if x])
    disk = len([f for f in glob.glob(IMG_ROOT + '/**/*', recursive=True) if os.path.isfile(f)])
    if idx != disk:
        return ['索引图片数 %d 与磁盘 %d 不一致，必须 git add -A assets/images' % (idx, disk)]
    return []


# 2. clean worktree for tracked files
def c_worktree():
    out = git('status', '--porcelain')
    changed = [l for l in out.splitlines() if l[:2].strip() and not l.startswith('??')]
    return ['工作区有未提交改动: ' + l for l in changed[:20]]


# 3. local image refs reachable
def c_local_refs():
    missing = set()
    for f in text_files():
        s = open(f, encoding='utf-8', errors='ignore').read()
        for m in re.finditer(r'assets/images/([^"\')\s,]+\.(?:webp|jpg|jpeg|png))', s, re.I):
            p = IMG_ROOT + '/' + unquote(m.group(1))
            if not os.path.exists(p):
                missing.add(m.group(1))
    return ['本地断链: ' + x for x in sorted(missing)[:30]]


# 4. three-source consistency on product pages
def c_three_sources():
    D = open('assets/js/products-data.js', encoding='utf-8').read()
    products = {}
    for m in re.finditer(r'\{id:"(p[^"]+|DB-820)"', D):
        start = m.start()
        nxt = D.find('{id:"p', start + 10)
        seg = D[start:(nxt if nxt > 0 else len(D))]
        gm = re.search(r'galleryImages:\[([^\]]*)\]', seg)
        dm = re.search(r'detailImages:\[([^\]]*)\]', seg)
        products[m.group(1)] = {
            'gallery': [unquote(x) for x in re.findall(r'"assets/images/([^"]+)"', gm.group(1))] if gm else [],
            'detail': [unquote(x) for x in re.findall(r'"assets/images/([^"]+)"', dm.group(1))] if dm else [],
        }
    probs = []
    # 单图产品无需缩略图条，属正常设计
    single_image_pages = {'p125'}
    for f in sorted(glob.glob('product/*.html')):
        pid = os.path.basename(f)[:-5]
        s = open(f, encoding='utf-8', errors='ignore').read()
        m = re.search(r'<div class="gallery-thumbs" id="galleryThumbs">(.*?)</div>\s*(?:<button class="thumbs-arrow thumbs-arrow-right"|</div>)', s, re.S)
        html = [unquote(x) for x in re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', m.group(1))] if m else []
        jm = re.search(r'"image"\s*:\s*\[(.*?)\]', s, re.S)
        js = [unquote(x.split('/assets/images/')[-1]) for x in re.findall(r'"(https://minglulighting.com/assets/images/[^"]+)"', jm.group(1))] if jm else []
        entry = products.get(pid, {'gallery': [], 'detail': []})
        data = entry['gallery']
        if html != data and not (pid in single_image_pages and len(data) == 1 and len(html) == 0):
            probs.append('%s HTML(%d) != DATA(%d)' % (pid, len(html), len(data)))
        if js != data:
            probs.append('%s JSONLD(%d) != DATA(%d)' % (pid, len(js), len(data)))
        hm = re.search(r'<div class="detail-images-grid" id="detailImagesGrid">(.*?)</div>', s, re.S)
        html_detail = [unquote(x) for x in re.findall(r'<img[^>]+src="\.\./assets/images/([^"]+)"', hm.group(1))] if hm else []
        if html_detail != entry['detail']:
            probs.append('%s DETAIL HTML(%d) != DATA(%d)' % (pid, len(html_detail), len(entry['detail'])))
    return probs[:40]


# 5. JSON-LD parses
def c_jsonld():
    bad = []
    for f in glob.glob('**/*.html', recursive=True):
        if f.startswith(('tmp/', 'output/', '.git/')):
            continue
        s = open(f, encoding='utf-8', errors='ignore').read()
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            try:
                json.loads(m.group(1))
            except Exception as e:
                bad.append('%s: %s' % (f, str(e)[:60]))
    return bad[:20]


# 6. sitemap validity
def c_sitemap():
    s = open('sitemap.xml', encoding='utf-8').read()
    probs = []
    urls = re.findall(r'<url>(.*?)</url>', s, re.S)
    locs = re.findall(r'<loc>(.*?)</loc>', s)
    if len(urls) != len(locs):
        probs.append('url 块与 loc 数不一致')
    if len(locs) != len(set(locs)):
        dup = [x for x in locs if locs.count(x) > 1]
        probs.append('重复 loc: ' + ', '.join(dup[:5]))
    for m in re.finditer(r'<lastmod>([^<]*)</lastmod>', s):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', m.group(1)):
            probs.append('非法 lastmod: ' + m.group(1))
            break
    for loc in locs:
        rel = loc.replace('https://minglulighting.com/', '')
        if not rel:
            rel = 'index.html'
        if not os.path.exists(rel):
            probs.append('sitemap 目标不存在: ' + rel)
    return probs[:20]


# 7. version consistency
def c_versions():
    probs = []
    for asset in ('products-data.js', 'main.js', 'style.css'):
        vers = set()
        for f in text_files():
            s = open(f, encoding='utf-8', errors='ignore').read()
            vers.update(re.findall(asset.replace('.', '\\.') + r'\?v=(\d+)', s))
        if len(vers) > 1:
            probs.append('%s 版本混杂: %s' % (asset, sorted(vers)))
    return probs


# 8. online refs (optional)
def c_online():
    urls = set()
    for f in text_files():
        s = open(f, encoding='utf-8', errors='ignore').read()
        for m in re.finditer(r'assets/images/([^"\')\s,]+\.(?:webp|jpg|jpeg|png))', s, re.I):
            urls.add(quote(unquote(m.group(1)), safe='/'))
    bad = []
    from concurrent.futures import ThreadPoolExecutor
    def one(p):
        url = 'https://minglulighting.com/assets/images/' + p + '?v=gate'
        code = '000'
        # 瞬时网络抖动用 2 次重试消除误报
        for _ in range(3):
            r = subprocess.run(['curl', '-s', '--max-time', '25', '-A', 'Mozilla/5.0',
                                '-o', '/dev/null', '-w', '%{http_code}', url],
                               capture_output=True, text=True)
            code = r.stdout.strip()
            if code == '200':
                break
        return p, code
    with ThreadPoolExecutor(max_workers=8) as ex:
        for p, code in ex.map(one, sorted(urls)):
            if code != '200':
                bad.append('线上 %s = %s' % (p, code))
    return bad[:50]


# 9. no stray third-party contact emails on public pages
def c_third_party_emails():
    allow = {'minglulighting@gmail.com', 'you@company.com'}
    bad = set()
    for f in text_files():
        if f.startswith('marketing/'):
            continue
        s = open(f, encoding='utf-8', errors='ignore').read()
        emails = set(re.findall(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', s))
        for m in re.finditer(r'data-cfemail="([0-9a-f]+)"', s):
            h = m.group(1)
            k = int(h[:2], 16)
            try:
                emails.add(bytes(int(h[i:i+2], 16) ^ k for i in range(2, len(h), 2)).decode('utf-8'))
            except Exception:
                pass
        for e in emails:
            if e.lower() not in allow:
                bad.add('%s: %s' % (f, e))
    return sorted(bad)[:30]


# 10. title / meta description length + local relative links
def c_tdk_and_links():
    pages = sorted(glob.glob('*.html') + glob.glob('blog/*.html') +
                   glob.glob('category/*.html') + glob.glob('product/*.html') +
                   glob.glob('lp/*.html'))
    probs = []
    for f in pages:
        s = open(f, encoding='utf-8', errors='ignore').read()
        # noindex 与 meta refresh 辅助页不参与 TDK 长度门禁
        indexable = not (re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', s, re.I)
                         or re.search(r'<meta[^>]+http-equiv=["\']refresh["\']', s, re.I))
        if indexable:
            m = re.search(r'<title>(.*?)</title>', s, re.S)
            t = (m.group(1).strip() if m else '')
            if not t:
                probs.append('%s 缺 title' % f)
            elif len(t) > 65:
                probs.append('%s title %d 字符 >65: %s' % (f, len(t), t[:60]))
            m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']', s, re.S | re.I)
            if not m:
                m = re.search(r'<meta[^>]+content=["\'](.*?)["\'][^>]+name=["\']description["\']', s, re.S | re.I)
            d = (m.group(1).strip() if m else '')
            if not d:
                probs.append('%s 缺 meta description' % f)
            elif len(d) > 165:
                probs.append('%s description %d 字符 >165' % (f, len(d)))
        for a in re.finditer(r'<a[^>]+href=["\']([^"\']+)["\']', s, re.I):
            href = a.group(1).split('#')[0].split('?')[0]
            if not href or re.match(r'^(https?:|mailto:|tel:|javascript:)', href, re.I):
                continue
            target = (Path(href[1:]) if href.startswith('/')
                      else Path(f).parent / unquote(href)).resolve()
            if not target.exists():
                probs.append('%s 断链: %s' % (f, href))
    return probs[:40]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--online', action='store_true')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()

    check('图片索引与磁盘一致', c_image_count)
    check('工作区干净', c_worktree)
    check('本地图片引用可达', c_local_refs)
    check('产品页四源一致', c_three_sources)
    check('JSON-LD 可解析', c_jsonld)
    check('sitemap 合法', c_sitemap)
    check('版本号统一', c_versions)
    check('无第三方邮箱残留', c_third_party_emails)
    check('TDK 长度与相对内链', c_tdk_and_links)
    if args.online:
        check('线上图片可达', c_online)

    if args.json:
        print(json.dumps({'checks': checks, 'errors': errors, 'warnings': warnings}, ensure_ascii=False, indent=2))
    else:
        print('=== 发布闸门 ===')
        for name, status, n in checks:
            print('%-20s %s%s' % (name, status, (' (%d)' % n) if n else ''))
        if errors:
            print('\n=== 错误 (%d) ===' % len(errors))
            for name, msg in errors[:60]:
                print('  [%s] %s' % (name, msg))
        else:
            print('\n全部通过，可以推送。')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
