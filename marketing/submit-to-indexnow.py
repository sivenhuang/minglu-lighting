#!/usr/bin/env python3
"""IndexNow 提交脚本（Bing / Yandex / Naver 等参与引擎的即时发现通道）。

协议依据：https://www.indexnow.org/documentation 与 https://www.bing.com/indexnow/getstarted
- key 为 32 位十六进制，保存在站点根目录 <key>.txt，内容必须等于 key 本身
- POST https://api.indexnow.org/indexnow
- JSON payload: host, key, keyLocation, urlList（单次最多 10000 条）
- HTTP 200 / 202 表示已接收

用法：
  python3 marketing/submit-to-indexnow.py --check            # 本地校验 key 与 sitemap
  python3 marketing/submit-to-indexnow.py --verify-key       # 校验线上 key 文件
  python3 marketing/submit-to-indexnow.py --submit           # 推送 sitemap 全部规范 URL
  python3 marketing/submit-to-indexnow.py --slug <slug>      # 推送单篇新博客（自动化用）
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

HOST = 'minglulighting.com'
SITE = 'https://' + HOST + '/'
KEY = '3de5fbb28edee0251909c81275eed354'
KEY_FILE = KEY + '.txt'
KEY_LOCATION = SITE + KEY_FILE
ENDPOINT = 'https://api.indexnow.org/indexnow'
UA = 'Mozilla/5.0'


def proxy_handler():
    """覆盖会话注入的不可用代理，统一走本地 Clash 7897。"""
    proxy = os.environ.get('GSC_PROXY') or 'http://127.0.0.1:7897'
    for k in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'all_proxy'):
        os.environ[k] = proxy
    return urllib.request.ProxyHandler({'http': proxy, 'https': proxy})


def sitemap_urls():
    s = open('sitemap.xml', encoding='utf-8').read()
    locs = re.findall(r'<loc>(.*?)</loc>', s)
    return [u.strip() for u in locs if u.strip().startswith(SITE)]


def check_local():
    probs = []
    if not os.path.isfile(KEY_FILE):
        probs.append('缺少根目录 key 文件: ' + KEY_FILE)
    else:
        content = open(KEY_FILE, encoding='utf-8').read().strip()
        if content != KEY:
            probs.append('key 文件内容与脚本常量不一致')
    urls = sitemap_urls()
    if not urls:
        probs.append('sitemap 无规范 URL')
    if len(urls) > 10000:
        probs.append('单批 URL 超过 10000 条: %d' % len(urls))
    return probs, urls


def verify_key():
    opener = urllib.request.build_opener(proxy_handler())
    req = urllib.request.Request(KEY_LOCATION, headers={'User-Agent': UA, 'Cache-Control': 'no-cache'})
    try:
        with opener.open(req, timeout=20) as r:
            body = r.read().decode('utf-8', errors='ignore').strip()
            return r.status, body == KEY, body[:40]
    except Exception as e:
        return 0, False, str(e)[:120]


def post_urls(urls):
    if not urls:
        print('无 URL 可提交')
        return 1
    if len(urls) > 10000:
        print('单批最多 10000 条，当前 %d 条' % len(urls))
        return 1
    payload = {
        'host': HOST,
        'key': KEY,
        'keyLocation': KEY_LOCATION,
        'urlList': urls,
    }
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(ENDPOINT, data=data, method='POST',
                                 headers={'Content-Type': 'application/json; charset=utf-8',
                                          'User-Agent': UA})
    opener = urllib.request.build_opener(proxy_handler())
    try:
        with opener.open(req, timeout=45) as r:
            body = r.read().decode('utf-8', errors='ignore')
            print('HTTP %d | submitted=%d | %s' % (r.status, len(urls), body[:200]))
            return 0 if r.status in (200, 202) else 1
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', errors='ignore')
        print('HTTP %d | submitted=%d | %s' % (e.code, len(urls), body[:300]))
        return 1
    except Exception as e:
        print('请求失败: %s' % str(e)[:200])
        return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', help='本地校验 key 与 sitemap')
    ap.add_argument('--verify-key', action='store_true', help='校验线上 key 文件')
    ap.add_argument('--submit', action='store_true', help='推送 sitemap 全部规范 URL')
    ap.add_argument('--slug', metavar='SLUG', help='推送博客单页，如 how-many-solar-street-lights-do-i-need')
    ap.add_argument('--urls', nargs='+', metavar='URL', help='推送指定完整 URL')
    args = ap.parse_args()

    probs, urls = check_local()
    if probs:
        for p in probs:
            print('ERROR:', p)
        return 1
    if args.check:
        print('本地校验 OK | key=%s | sitemap 规范 URL=%d' % (KEY_FILE, len(urls)))
        return 0
    if args.verify_key:
        code, ok, body = verify_key()
        print('线上 key: HTTP %d | match=%s | %s' % (code, ok, body))
        return 0 if ok else 1
    if args.slug or args.urls:
        target = args.urls or [SITE + 'blog/' + args.slug.strip('/') + '.html']
        known = set(urls)
        unknown = [u for u in target if u not in known]
        if unknown:
            print('ERROR: 以下 URL 不在 sitemap 中，禁止推送:', unknown)
            return 1
        return post_urls(target)
    if args.submit:
        return post_urls(urls)
    ap.print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
