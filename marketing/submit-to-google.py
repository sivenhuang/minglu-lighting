#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
提交 sitemap.xml 到 Google Search Console（Search Console API: sitemaps.submit）

为什么必须走 API
----------------
Google 已于 2023-06 正式弃用 Sitemaps ping 端点
(https://developers.google.com/search/blog/2023/06/sitemaps-lastmod-ping)：
访问 google.com/ping?sitemap=... 现在直接返回 404 与
"Sitemaps ping is deprecated" 提示。唯一有效的主动通知方式是
Search Console API 的 sitemaps.submit（PUT）。

用法
----
1) 推荐：Service Account（可无人值守，自动化首选）
   前置：Google Cloud 启用 Search Console API -> 建 Service Account ->
        在 Search Console 把该 service account 邮箱加为「用户」（完整权限）->
        下载 JSON 密钥。
   设置环境变量后运行：
       set GSC_CLIENT_EMAIL=xxx@xxx.iam.gserviceaccount.com
       set GSC_PRIVATE_KEY=<JSON 里的 private_key 字段，含字面 \\n>
       python marketing/submit-to-google.py

2) 自检：校验 slug 在 sitemap 中恰好出现一次（不触网）
       python marketing/submit-to-google.py --check <slug>

3) 验证凭证是否配置成功（只取 token，不提交、不改任何东西）
       python marketing/submit-to-google.py --verify

4) 查询收录情况（两种模式）
       python marketing/submit-to-google.py --status
           -> 调 sitemaps.get，返回 sitemap 中 submitted/indexed 数量与覆盖率
       python marketing/submit-to-google.py --inspect <URL 或斜杠后的路径>
           -> 调 URL Inspection API，查单个页面的索引状态与未收录原因
       例: --inspect product/p135.html
           --inspect https://minglulighting.com/product/p135.html

5) 列出全部 sitemap 条目
       python marketing/submit-to-google.py --list

网络说明
--------
本机 Google 域名在境内常不可直连，需走本机代理。
默认读取环境变量 HTTPS_PROXY / HTTP_PROXY；
也可用 GSC_PROXY 显式指定，例如 http://127.0.0.1:7897。

重要提示
--------
- Indexing API 不可用于普通博客页。官方明确限定其仅支持
  JobPosting 与 BroadcastEvent(VideoObject) 类型页面，滥用会导致权限被撤。
  博客收录的正确路径是 sitemap 提交。
- lastmod 需反映"实质性修改"。每周新发博客写当天日期是准确的；
  不要为了"看起来新"而乱改旧页面的 lastmod，Google 会逐渐失去信任。
"""

import os
import sys
import json
import argparse
import urllib.request
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET

# 站点在 Search Console 里是"网址前缀"资源（当年用 HTML meta 验证），
# 不是 sc-domain: 域名资源。用错格式会 403 Forbidden。
SITE_URL = os.environ.get("GSC_SITE_URL", "https://minglulighting.com/")
SITEMAP_URL = "https://minglulighting.com/sitemap.xml"
API_TMPL = "https://www.googleapis.com/webmasters/v3/sites/{site}/sitemaps/{feed}"
# URL Inspection API（查询单页索引状态）
INSPECT_API = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"

_HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(_HERE)
REPO_SITEMAP = os.path.join(REPO_ROOT, "sitemap.xml")


def _log(msg):
    print(msg, flush=True)


def _proxy_handler():
    """按 GSC_PROXY > HTTPS_PROXY > HTTP_PROXY 顺序构建 opener。"""
    proxy = os.environ.get("GSC_PROXY") or os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    if not proxy:
        return urllib.request.build_opener()
    handler = urllib.request.ProxyHandler({"https": proxy, "http": proxy})
    return urllib.request.build_opener(handler)


def read_sitemap_locals():
    if not os.path.exists(REPO_SITEMAP):
        raise SystemExit("ERROR: 找不到 %s" % REPO_SITEMAP)
    tree = ET.parse(REPO_SITEMAP)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text.strip() for e in tree.getroot().findall("s:url/s:loc", ns) if e.text]
    return locs


def check_slug(slug):
    locs = read_sitemap_locals()
    target = "https://minglulighting.com/blog/%s.html" % slug
    hits = [l for l in locs if l.rstrip("/") == target.rstrip("/")]
    _log("sitemap 总条目: %d" % len(locs))
    _log("目标 %s 命中: %d" % (target, len(hits)))
    if len(set(locs)) != len(locs):
        _log("ERROR: sitemap 存在重复 <loc>")
        return False
    if len(hits) != 1:
        _log("ERROR: 目标条目数量应为 1")
        return False
    _log("OK: slug 校验通过")
    return True


def list_entries():
    for l in read_sitemap_locals():
        _log(l)
    return True


def _load_user_env(name):
    """进程环境变量缺失时，从 Windows 注册表读取用户级变量（解决定时任务/新进程读不到的问题）。"""
    if os.environ.get(name):
        return os.environ.get(name)
    if os.name != "nt":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            val, _ = winreg.QueryValueEx(k, name)
            os.environ[name] = val  # 回填，后续调用直接可用
            return val
    except Exception:
        return None


def _get_access_token():
    email = _load_user_env("GSC_CLIENT_EMAIL")
    key = _load_user_env("GSC_PRIVATE_KEY")
    if not os.environ.get("GSC_PROXY"):
        _load_user_env("GSC_PROXY")
    if not email or not key:
        raise SystemExit(
            "ERROR: 缺少 GSC_CLIENT_EMAIL / GSC_PRIVATE_KEY。\n"
            "      首次配置步骤见本文件头部说明。\n"
            "      仅需自检可用:  python marketing/submit-to-google.py --check <slug>"
        )
    key = key.replace("\\n", "\n")
    # 让 google-auth 的 token 刷新也走 GSC_PROXY（否则会读系统 HTTPS_PROXY，国内常不通）
    gsc_proxy = os.environ.get("GSC_PROXY")
    if gsc_proxy:
        # requests/urllib 优先读取小写变量，大小写需同步覆盖
        for var in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
            os.environ[var] = gsc_proxy
    try:
        from google.auth.transport.requests import Request
        from google.oauth2 import service_account
    except ImportError:
        raise SystemExit(
            "ERROR: 缺少依赖，请先安装:\n"
            "  pip install google-auth requests"
        )
    # google-auth 2.x 要求 service account info 必须含 token_uri
    creds = service_account.Credentials.from_service_account_info(
        {
            "type": "service_account",
            "client_email": email,
            "private_key": key,
            "token_uri": "https://oauth2.googleapis.com/token",
        },
        scopes=["https://www.googleapis.com/auth/webmasters"],
    )
    creds.refresh(Request())
    return creds.token


def submit():
    token = _get_access_token()
    feed = urllib.parse.quote(SITEMAP_URL, safe="")
    site = urllib.parse.quote(SITE_URL, safe="")
    url = API_TMPL.format(site=site, feed=feed)
    _log("PUT %s" % url)
    req = urllib.request.Request(url, method="PUT")
    req.add_header("Authorization", "Bearer %s" % token)
    req.add_header("Content-Length", "0")
    try:
        with _proxy_handler().open(req, timeout=60) as r:
            _log("提交成功，状态: %s" % r.status)
            return True
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")[:800]
        _log("提交失败 HTTP %s: %s" % (e.code, e.reason))
        _log("响应: %s" % body)
        if e.code in (401, 403):
            _log("提示: 403 通常是 service account 邮箱未加入 Search Console 站点用户；"
                 "401 通常是密钥或 scope 问题。")
        return False
    except Exception as e:
        _log("提交异常: %s" % e)
        _log("提示: 国内网络访问 googleapis.com 常需代理，"
             "可设 GSC_PROXY=http://127.0.0.1:7897 后重试。")
        return False


def _api_get_json(url, token):
    """GET 一个 GSC API 端点，返回解析后的 JSON。"""
    req = urllib.request.Request(url, method="GET")
    req.add_header("Authorization", "Bearer %s" % token)
    try:
        with _proxy_handler().open(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8", "ignore"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")[:500]
        raise RuntimeError("HTTP %s: %s" % (e.code, body))


def status():
    """查询 sitemap 的 submitted/indexed 统计（Search Console sitemaps.get）。"""
    token = _get_access_token()
    feed = urllib.parse.quote(SITEMAP_URL, safe="")
    site = urllib.parse.quote(SITE_URL, safe="")
    url = API_TMPL.format(site=site, feed=feed)
    try:
        data = _api_get_json(url, token)
    except Exception as e:
        _log("查询失败: %s" % e)
        _log("提示: 若 404 说明该 sitemap 尚未被 Search Console 接受，先运行 --submit")
        return False

    sm = data.get("sitemap", {})
    contents = sm.get("contents", [])
    _log("=== Search Console sitemap 收录状态 ===")
    _log("sitemap 路径 : %s" % sm.get("path", SITEMAP_URL))
    _log("最后提交     : %s" % sm.get("lastSubmitted", "未知"))
    _log("最后抓取     : %s" % sm.get("lastDownloaded", "未知"))
    _log("待处理       : %s" % ("是" if sm.get("isPending") else "否"))
    _log("提交失败     : %s" % ("是" if sm.get("isFailed") else "否"))
    for w in sm.get("warnings", []):
        _log("警告: %s" % w.get("message", w))
    for e in sm.get("errors", []):
        _log("错误: %s" % e.get("message", e))
    _log("")
    if not contents:
        _log("尚无内容统计。Google 可能还没完成首次抓取，请稍后再查。")
        return True

    total_sub = sum(c.get("submitted", 0) for c in contents)
    total_idx = sum(c.get("indexed", 0) for c in contents)
    _log("%-10s %10s %10s %10s" % ("类型", "submitted", "indexed", "覆盖率"))
    for c in contents:
        sub = c.get("submitted", 0)
        idx = c.get("indexed", 0)
        pct = ("%.1f%%" % (idx * 100.0 / sub)) if sub else "-"
        _log("%-10s %10d %10d %10s" % (c.get("type", "-"), sub, idx, pct))
    _log("-" * 42)
    pct = ("%.1f%%" % (total_idx * 100.0 / total_sub)) if total_sub else "-"
    _log("%-10s %10d %10d %10s" % ("合计", total_sub, total_idx, pct))
    _log("")
    _log("说明: indexed 是 Google 已编入索引的 URL 数；submitted 是 sitemap 提交的 URL 数。")
    _log("      若 indexed 为 0 或很低，通常是尚未抓取完，或页面质量/重复被判定不收录。")
    return True


def inspect(raw_url):
    """查询单个 URL 的索引状态与未收录原因（URL Inspection API）。"""
    token = _get_access_token()
    url = raw_url.strip()
    if not url.startswith("http"):
        url = "https://minglulighting.com/" + url.lstrip("/")
    body = json.dumps({"inspectionUrl": url, "siteUrl": SITE_URL}).encode("utf-8")
    req = urllib.request.Request(INSPECT_API, data=body, method="POST")
    req.add_header("Authorization", "Bearer %s" % token)
    req.add_header("Content-Type", "application/json")
    try:
        with _proxy_handler().open(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8", "ignore"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:500]
        _log("查询失败 HTTP %s: %s" % (e.code, detail))
        return False
    except Exception as e:
        _log("查询异常: %s" % e)
        _log("提示: URL Inspection API 需站点已验证，且国内网络需设 GSC_PROXY")
        return False

    result = data.get("inspectionResult", {})
    idx = result.get("indexStatusResult", {})
    _log("=== URL 索引检查 ===")
    _log("URL          : %s" % url)
    _log("索引判定     : %s" % idx.get("verdict", "未知"))
    _log("最后抓取     : %s" % idx.get("lastCrawlTime", "未知"))
    _log("Google 选中  : %s" % idx.get("googleCanonical", "无"))
    _log("页面声明     : %s" % idx.get("userCanonical", "无"))
    _log("抓取来源     : %s" % idx.get("crawledAs", "未知"))
    _log("移动友好     : %s" % idx.get("mobileUsability", "未知"))
    reasons = idx.get("coverageState", "")
    if reasons:
        _log("覆盖状态     : %s" % reasons)
    page_res = result.get("pageIndexingResult", {})
    if page_res:
        _log("详情         : %s" % page_res.get("verdict", ""))
    _log("")
    _log("常见 verdict: PASS(已收录) / FAIL(未收录) / PARTIAL(部分收录) / 空(未抓取)。")
    _log("覆盖状态(coverageState) 若显示 'Submitted and indexed' 即确认已收录。")
    return True


def verify():
    """只验证凭证能否换取 access token，不做任何写操作。"""
    try:
        token = _get_access_token()
    except SystemExit:
        raise
    except Exception as e:
        _log("验证失败: %s" % e)
        _log("提示: 国内网络需设 GSC_PROXY=http://127.0.0.1:7897")
        return False
    _log("凭证验证成功，access token 已获取（长度 %d）。" % len(token))
    _log("下一步可运行: python marketing/submit-to-google.py --submit")
    return True


def main():
    ap = argparse.ArgumentParser(description="提交 sitemap 到 Google Search Console")
    ap.add_argument("--check", metavar="SLUG", help="校验 slug 在 sitemap 中恰好出现一次")
    ap.add_argument("--list", action="store_true", help="列出全部 sitemap 条目")
    ap.add_argument("--verify", action="store_true", help="只验证凭证是否可用，不提交")
    ap.add_argument("--submit", action="store_true", help="调用 Search Console API 提交")
    ap.add_argument("--status", action="store_true", help="查询 sitemap 收录统计(submitted/indexed)")
    ap.add_argument("--inspect", metavar="URL", help="查询单个 URL 的索引状态")
    args = ap.parse_args()

    if args.check:
        sys.exit(0 if check_slug(args.check) else 1)
    if args.list:
        sys.exit(0 if list_entries() else 1)
    if args.verify:
        sys.exit(0 if verify() else 1)
    if args.submit:
        sys.exit(0 if submit() else 1)
    if args.status:
        sys.exit(0 if status() else 1)
    if args.inspect:
        sys.exit(0 if inspect(args.inspect) else 1)

    _log("未指定模式。可用: --check <slug> | --list | --verify | --submit | --status | --inspect <URL>")
    sys.exit(2)


if __name__ == "__main__":
    main()
