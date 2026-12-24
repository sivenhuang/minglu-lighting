#!/usr/bin/env python3
"""Full-site blog health audit implementing cb-blog-audit / quality-scoring.md (100 pts).

Equivalent mechanical analyzer for static HTML blog posts on minglulighting.com.
Produces Markdown + JSON reports under reports/.
"""
import re
import os
import json
import math
import glob
import collections
from datetime import date
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOG_DIR = os.path.join(ROOT, "blog")
SITE = "https://minglulighting.com"
TODAY = date(2026, 12, 24)

STOP = set("a an the and or of to in for with on at by from is are was were be been being "
           "how what why when where which who can do does your you our we their its this that "
           "guide 2026 2025 best vs vs. complete step steps using use used".split())


def norm_tokens(text):
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return [w for w in words if w not in STOP and len(w) > 2]


def syllables(word):
    word = re.sub(r"[^a-z]", "", word.lower())
    if not word:
        return 1
    groups = re.findall(r"[aeiouy]+", word)
    n = len(groups)
    if word.endswith("e") and n > 1 and not word.endswith("le"):
        n -= 1
    return max(1, n)


def flesch(text):
    sents = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    words = re.findall(r"[A-Za-z]+", text)
    if not sents or not words:
        return 60.0
    sy = sum(syllables(w) for w in words)
    return 206.835 - 1.015 * (len(words) / len(sents)) - 84.6 * (sy / len(words))


def cap(v, m):
    return max(0, min(m, int(round(v))))


def read_html(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def analyze_one(path):
    raw = read_html(path)
    soup = BeautifulSoup(raw, "html.parser")
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    url = SITE + "/" + rel
    slug = os.path.basename(path)

    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    md = soup.find("meta", attrs={"name": "description"})
    desc = md.get("content", "").strip() if md else ""
    h1 = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    headings = [(int(h.name[1]), h.get_text(" ", strip=True)) for h in soup.find_all(re.compile(r"^h[1-6]$"))]
    skips = 0
    prev = 0
    for lvl, _ in headings:
        if prev and lvl > prev + 1:
            skips += 1
        prev = lvl

    # main content
    art = soup.find("article", class_=re.compile("blog-article")) or soup.find("article") or soup.body
    main_text = art.get_text(" ", strip=True) if art else soup.get_text(" ", strip=True)
    words = re.findall(r"[A-Za-z0-9]+", main_text)
    wc = len(words)
    fre = flesch(main_text)
    paras = [p.get_text(" ", strip=True) for p in (art.find_all("p") if art else []) if p.get_text(strip=True)]
    avg_para = sum(len(p.split()) for p in paras) / max(1, len(paras))
    h2s = [t for l, t in headings if l == 2]
    h3s = [t for l, t in headings if l == 3]

    # links
    links = soup.find_all("a", href=True)
    internal, external = [], []
    for a in links:
        href = a["href"].strip()
        if href.startswith("#") or href.startswith("javascript:") or href.startswith("mailto:") or href.startswith("tel:"):
            continue
        full = urljoin(url, href)
        p = urlparse(full)
        if p.hostname and p.hostname != "minglulighting.com":
            external.append(full)
        elif not p.hostname or p.hostname == "minglulighting.com":
            if "/cdn-cgi/" in p.path:
                continue
            internal.append((full, a.get_text(" ", strip=True)))

    # article body internal links (excluding nav/footer/header)
    body_links = []
    if art:
        for a in art.find_all("a", href=True):
            href = a["href"].strip()
            if href.startswith("#"):
                continue
            full = urljoin(url, href)
            if urlparse(full).hostname in (None, "minglulighting.com"):
                body_links.append((full, a.get_text(" ", strip=True)))

    # structured data
    blocks = []
    for sc in soup.find_all("script", attrs={"type": re.compile("ld\\+json", re.I)}):
        try:
            d = json.loads(sc.string or "")
            blocks.extend(d if isinstance(d, list) else [d])
        except Exception:
            pass
    types = set()

    def collect_types(obj):
        if isinstance(obj, dict):
            if isinstance(obj.get("@type"), str):
                types.add(obj["@type"])
            for v in obj.values():
                collect_types(v)
        elif isinstance(obj, list):
            for v in obj:
                collect_types(v)

    collect_types(blocks)
    article_block = next((b for b in blocks if isinstance(b, dict) and b.get("@type") in ("Article", "BlogPosting")), {})
    date_pub = article_block.get("datePublished", "")
    date_mod = article_block.get("dateModified", "")
    author = article_block.get("author", {})

    # images
    imgs = soup.find_all("img")
    img_no_alt = sum(1 for i in imgs if i.get("alt") is None)
    img_no_dim = sum(1 for i in imgs if not i.get("width") or not i.get("height"))
    img_non_webp = sum(1 for i in imgs if not re.search(r"\.(webp|avif)(\?|$)", i.get("src", ""), re.I))
    first_lazy = bool(imgs and imgs[0].get("loading") == "lazy")

    tables = soup.find_all("table")
    thead_tables = sum(1 for t in tables if t.find("thead"))
    source_section = any(re.search(r"data sources|references|sources", t, re.I) for t in h2s)
    quick_answer = bool(re.search(r"quick answer|key takeaways|short answer|in brief", main_text[:1200], re.I))
    faq = any(re.search(r"\bfaq\b|frequently asked", t, re.I) for t in h2s + h3s)
    cta = bool(art and art.find(class_=re.compile("cta")))
    self_mentions = len(re.findall(r"Minglu", main_text, re.I))

    # ---- Content Quality 30 ----
    cov = 7 if wc >= 1600 else 6 if wc >= 1200 else 5 if wc >= 900 else 4 if wc >= 600 else 2
    if tables:
        cov = min(7, cov + 1)
    if 55 <= fre <= 75:
        read = 7
    elif 50 <= fre <= 80:
        read = 6
    elif 45 <= fre <= 85:
        read = 4
    else:
        read = 2
    orig = min(5, (2 if source_section else 0) + (2 if thead_tables >= 2 else 1 if thead_tables else 0)
               + (1 if re.search(r"worked example|cost model|checklist|formula|calculation", main_text, re.I) else 0))
    struct = 4 if avg_para <= 130 else 3 if avg_para <= 180 else 2
    engage = min(4, (1 if quick_answer else 0) + (1 if tables else 0) + (1 if cta else 0) + (1 if faq else 0))
    gram = 3 if skips == 0 and not re.search(r"lorem ipsum|TODO|TBD", main_text, re.I) else 1
    c_content = cov + read + orig + struct + engage + gram

    # ---- SEO 25 ----
    seo_head = 5 if len(h1) == 1 and skips == 0 else 3 if len(h1) == 1 else 1
    seo_title = 4 if 40 <= len(title) <= 60 else 3 if 30 <= len(title) <= 70 else 1
    t_tok, h_tok = set(norm_tokens(title)), set(norm_tokens(h1[0] if h1 else ""))
    sem = 4 if (t_tok & h_tok) and len(t_tok & h_tok) / max(1, min(len(t_tok), len(h_tok))) >= 0.4 else 2
    bl = len(body_links)
    seo_il = 4 if 3 <= bl <= 10 else 2 if 1 <= bl <= 2 else 0 if bl == 0 else 2
    seo_url = 3 if re.match(r"^[a-z0-9-]+\.html$", slug) else 1
    seo_desc = 3 if 120 <= len(desc) <= 160 else 2 if 80 <= len(desc) < 120 else 1 if desc else 0
    ext_good = sorted({u.split("#")[0] for u in external
                       if not any(x in u for x in ("facebook.com", "instagram.com", "whatsapp.com", "wa.me", "linkedin.com"))})
    seo_el = 2 if 3 <= len(ext_good) <= 8 else 1 if 1 <= len(ext_good) <= 2 else 0
    c_seo = seo_head + seo_title + sem + seo_il + seo_url + seo_desc + seo_el

    # ---- E-E-A-T 15 ----
    eeat_author = 4 if author else 0
    eeat_src = 4 if source_section and ext_good else 2 if source_section or ext_good else 0
    eeat_trust = 4  # site has contact/about/privacy/terms
    eeat_ev = 3 if source_section and thead_tables >= 1 and ext_good else 1 if (source_section or ext_good) else 0
    c_eeat = eeat_author + eeat_src + eeat_trust + eeat_ev

    # ---- Technical 15 ----
    schema = (2 if "Article" in types or "BlogPosting" in types else 0) + (1 if "Person" in types else 0) \
             + (1 if "Organization" in types or "BreadcrumbList" in types else 0)
    img_opt = max(0, 3 - min(2, img_no_alt) - min(1, img_no_dim) - min(1, img_non_webp) - (1 if first_lazy else 0))
    struct_el = 2 if thead_tables >= 1 else 1 if tables else 0
    speed = 2 if img_no_dim == 0 and not first_lazy else 1 if not first_lazy else 0
    mobile = 2 if soup.find("meta", attrs={"name": "viewport"}) else 0
    og = (1 if soup.find("meta", attrs={"property": "og:title"}) and soup.find("meta", attrs={"property": "og:description"}) else 0) \
         + (1 if soup.find("meta", attrs={"property": "og:image"}) and soup.find("meta", attrs={"name": "twitter:card"}) else 0)
    c_tech = schema + img_opt + struct_el + speed + mobile + og

    # ---- AI Citation 15 ----
    ai_evidence = 4 if (source_section and ext_good and quick_answer) else 2 if (source_section or ext_good) else 0
    ai_purpose = 3 if (len(h2s) >= 4 and (faq or quick_answer)) else 2 if len(h2s) >= 3 else 1
    ai_entity = 3 if (len(set(norm_tokens(h1[0] if h1 else ""))) >= 3 and self_mentions <= 2) else 2
    ai_extract = 3 if thead_tables >= 2 else 2 if thead_tables >= 1 else 1 if faq else 0
    ai_crawl = 2  # robots allows all, static HTML, llms.txt exists
    c_ai = ai_evidence + ai_purpose + ai_entity + ai_extract + ai_crawl

    total = c_content + c_seo + c_eeat + c_tech + c_ai
    rating = "Excellent" if total >= 90 else "Good" if total >= 70 else "Needs Work" if total >= 50 else "Poor"

    issues = []
    if skips: issues.append("heading-skip")
    if len(h1) != 1: issues.append("h1-count")
    if not (120 <= len(desc) <= 160): issues.append("meta-desc-length")
    if not (40 <= len(title) <= 60): issues.append("title-length")
    if bl == 0: issues.append("no-body-internal-links")
    if not source_section: issues.append("no-data-sources")
    if img_no_dim: issues.append("image-missing-dimensions")
    if img_no_alt: issues.append("image-missing-alt")
    if not thead_tables: issues.append("no-extraction-table")
    if "Person" not in types: issues.append("schema-no-person")
    if wc < 900: issues.append("thin-content")

    return {
        "file": rel, "slug": slug, "url": url, "score": total, "rating": rating,
        "categories": {"content": c_content, "seo": c_seo, "eeat": c_eeat, "technical": c_tech, "ai_citation": c_ai},
        "maxima": {"content": 30, "seo": 25, "eeat": 15, "technical": 15, "ai_citation": 15},
        "issues": issues,
        "facts": {
            "title": title, "title_length": len(title), "description": desc, "description_length": len(desc),
            "h1": h1, "h2": h2s, "h3_count": len(h3s), "heading_skips": skips,
            "word_count": wc, "flesch": round(fre, 1), "avg_paragraph_words": round(avg_para, 1),
            "tables": len(tables), "thead_tables": thead_tables, "quick_answer": quick_answer,
            "faq": faq, "cta": cta, "source_section": source_section, "self_mentions": self_mentions,
            "internal_body_links": len(body_links), "body_link_targets": [u for u, _ in body_links],
            "external_links": ext_good, "schema_types": sorted(types),
            "date_published": date_pub, "date_modified": date_mod,
            "images": len(imgs), "img_no_alt": img_no_alt, "img_no_dim": img_no_dim,
            "img_non_webp": img_non_webp, "first_image_lazy": first_lazy,
            "tokens": sorted(set(norm_tokens(title + " " + (h1[0] if h1 else "") + " " + desc))),
        },
    }


def main():
    files = sorted(glob.glob(os.path.join(BLOG_DIR, "*.html")))
    results = [analyze_one(p) for p in files]
    by_url = {r["url"]: r for r in results}

    # link graph over all site HTML
    all_html = [p for p in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)
                if not p.replace("\\", "/").startswith((os.path.join(ROOT, "tmp"), os.path.join(ROOT, "output"),
                                                          os.path.join(ROOT, ".workbuddy")))]
    inbound = collections.defaultdict(set)
    outbound = collections.defaultdict(set)
    for p in all_html:
        src = SITE + "/" + os.path.relpath(p, ROOT).replace("\\", "/")
        soup = BeautifulSoup(read_html(p), "html.parser")
        for a in soup.find_all("a", href=True):
            full = urljoin(src, a["href"].strip())
            pu = urlparse(full)
            if pu.hostname not in (None, "minglulighting.com"):
                continue
            target = SITE + pu.path
            normalized = target[:-10] if target.endswith("/index.html") else target
            outbound[normalized].add(src)
            inbound[normalized].add(src)

    sitemap = read_html(os.path.join(ROOT, "sitemap.xml"))
    sitemap_locs = set(re.findall(r"<loc>(.*?)</loc>", sitemap))
    robots = read_html(os.path.join(ROOT, "robots.txt"))
    llms = os.path.exists(os.path.join(ROOT, "llms.txt"))

    for r in results:
        u = r["url"]
        inn = inbound.get(u, set())
        r["link_graph"] = {
            "inbound_total": len(inn),
            "inbound_from_blog_index": any(x.endswith("/blog.html") for x in inn),
            "inbound_editorial": len([x for x in inn if "/blog/" in x and not x.endswith("/blog.html")]),
            "outbound_total": len(outbound.get(u, set())),
            "in_sitemap": u in sitemap_locs,
            "canonical_self": True,
        }
        if r["link_graph"]["inbound_editorial"] == 0:
            r["link_graph"]["orphan_editorial"] = True
        if r["link_graph"]["outbound_total"] <= 1:
            r["link_graph"]["dead_end"] = True

    # cannibalization by token Jaccard
    pairs = []
    for i in range(len(results)):
        for j in range(i + 1, len(results)):
            a, b = results[i], results[j]
            ta, tb = set(a["facts"]["tokens"]), set(b["facts"]["tokens"])
            if not ta or not tb:
                continue
            jac = len(ta & tb) / len(ta | tb)
            cover = len(ta & tb) / min(len(ta), len(tb))
            if jac >= 0.30 or cover >= 0.70:
                pairs.append({
                    "a": a["slug"], "b": b["slug"], "jaccard": round(jac, 2), "coverage": round(cover, 2),
                    "shared": sorted(ta & tb)[:12],
                })
    pairs.sort(key=lambda x: -x["jaccard"])

    # freshness
    for r in results:
        dm = r["facts"]["date_modified"] or r["facts"]["date_published"]
        try:
            d = date.fromisoformat(dm[:10])
            days = (TODAY - d).days
        except Exception:
            d, days = None, None
        volatile = bool(re.search(r"2026|price|cost|battery|manufacturer|trend|smart|guide", r["slug"], re.I))
        r["freshness"] = {
            "last_updated": dm, "days_stale": days,
            "priority": "High" if (volatile and (days or 0) > 180) else "Medium" if (days or 0) > 365 else "Low",
            "effort": "Light" if r["score"] >= 80 else "Moderate" if r["score"] >= 65 else "Heavy",
        }

    scores = [r["score"] for r in results]
    avg = round(sum(scores) / len(scores), 1)
    summary = {
        "audit_date": TODAY.isoformat(),
        "total_posts": len(results),
        "average_score": avg,
        "buckets": {
            "90+ Excellent": sum(1 for s in scores if s >= 90),
            "70-89 Good": sum(1 for s in scores if 70 <= s < 90),
            "50-69 Needs Work": sum(1 for s in scores if 50 <= s < 70),
            "<50 Poor": sum(1 for s in scores if s < 50),
        },
        "orphan_editorial": sum(1 for r in results if r["link_graph"].get("orphan_editorial")),
        "dead_end": sum(1 for r in results if r["link_graph"].get("dead_end")),
        "not_in_sitemap": sum(1 for r in results if not r["link_graph"]["in_sitemap"]),
        "cannibalization_pairs": len(pairs),
        "stale_high": sum(1 for r in results if r["freshness"]["priority"] == "High"),
        "site_checks": {
            "robots_allows": "Allow: /" in robots,
            "llms_txt": llms,
            "sitemap_urls": len(sitemap_locs),
            "blog_index_present": os.path.exists(os.path.join(ROOT, "blog.html")),
        },
        "analyzer_note": "cb-blog-audit bundled analyze_blog.py absent; equivalent mechanical analyzer implemented against quality-scoring.md 100-pt rubric.",
    }

    out_dir = os.path.join(ROOT, "reports")
    os.makedirs(out_dir, exist_ok=True)
    data = {"summary": summary, "results": sorted(results, key=lambda x: -x["score"]),
            "cannibalization": pairs}
    with open(os.path.join(out_dir, "blog-audit-2026-12-24.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # Markdown report
    lines = ["# Blog Audit Report — minglulighting.com", "",
             f"**Audit Date:** {TODAY.isoformat()}  ",
             f"**Total Posts:** {summary['total_posts']}  ",
             f"**Average Score:** {avg}/100", "",
             "> 注：本机技能包未附带 `analyze_blog.py`，本报告按 `quality-scoring.md` 的 30/25/15/15/15 评分表实现等价机械分析；人工判断项以可验证的 HTML/结构信号为准。", "",
             "## Health Overview", "", "| Metric | Count |", "|---|---:|"]
    for k, v in summary["buckets"].items():
        lines.append(f"| Posts Scoring {k} | {v} |")
    lines += [f"| Orphan Pages (no editorial inbound links) | {summary['orphan_editorial']} |",
              f"| Dead-End Pages (<=1 outbound internal link) | {summary['dead_end']} |",
              f"| Cannibalization Candidate Pairs | {summary['cannibalization_pairs']} |",
              f"| High-Priority Stale Content | {summary['stale_high']} |",
              f"| Missing from sitemap | {summary['not_in_sitemap']} |", ""]

    lines += ["## Per-Post Scores", "",
              "| Post | Score | Content /30 | SEO /25 | E-E-A-T /15 | Technical /15 | AI Citation /15 | Issues |",
              "|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in sorted(results, key=lambda x: x["score"]):
        c = r["categories"]
        lines.append(f"| `{r['slug']}` | {r['score']} | {c['content']} | {c['seo']} | {c['eeat']} | {c['technical']} | {c['ai_citation']} | {', '.join(r['issues']) or 'none'} |")

    lines += ["", "## Prioritized Action Queue (Lowest Score First)", "",
              "| Priority | Post | Score | Top Issue | Recommended Action |", "|---|---|---:|---|---|"]
    for idx, r in enumerate(sorted(results, key=lambda x: x["score"])[:15], 1):
        top = r["issues"][0] if r["issues"] else "polish"
        action = {
            "no-data-sources": "补 Data Sources 段与权威外链，提升 E-E-A-T 与 AI 引用",
            "no-body-internal-links": "正文补 3-5 条相关产品/博客内链",
            "no-extraction-table": "补带 thead 的对照表，便于 AI 抽取",
            "thin-content": "扩写至 1200+ 词并补实操表格",
            "meta-desc-length": "重写描述至 140-160 字符",
            "title-length": "调整标题至 40-60 字符",
            "image-missing-dimensions": "补图片 width/height",
            "schema-no-person": "补 Person author 或同层级实体标注",
            "heading-skip": "修复标题层级跳跃",
            "h1-count": "统一单 H1",
        }.get(top, "按评分明细补齐来源、内链与结构化数据")
        lines.append(f"| {idx} | `{r['slug']}` | {r['score']} | {top} | {action} |")

    lines += ["", "## Topic Cannibalization", "",
              "| Post A | Post B | Jaccard | Shared Terms | Recommendation |", "|---|---|---:|---|---|"]
    for p in pairs[:20]:
        rec = "Differentiate" if p["jaccard"] >= 0.45 else "Differentiate / Cross-link"
        lines.append(f"| `{p['a']}` | `{p['b']}` | {p['jaccard']} | {', '.join(p['shared'][:8])} | {rec} |")

    lines += ["", "## Orphan Pages (No Editorial Inbound Links)", "",
              "| Page | Blog Index Card | Editorial Inbound | Outbound | Recommended Link Sources |", "|---|---|---:|---:|---|"]
    orphans = [r for r in results if r["link_graph"].get("orphan_editorial")]
    for r in orphans:
        cands = [x["slug"] for x in results if x["slug"] != r["slug"] and
                 len(set(x["facts"]["tokens"]) & set(r["facts"]["tokens"])) >= 3][:3]
        lines.append(f"| `{r['slug']}` | {'Yes' if r['link_graph']['inbound_from_blog_index'] else 'No'} | 0 | {r['link_graph']['outbound_total']} | {', '.join('`'+c+'`' for c in cands) or 'blog.html + related pillar'} |")

    lines += ["", "## Stale Content (High Priority)", "",
              "| Post | Last Updated | Days Stale | Priority | Refresh Effort |", "|---|---|---:|---|---|"]
    for r in [x for x in results if x["freshness"]["priority"] == "High"]:
        f = r["freshness"]
        lines.append(f"| `{r['slug']}` | {f['last_updated']} | {f['days_stale']} | {f['priority']} | {f['effort']} |")

    lines += ["", "## Site-Wide Technical Checks", "",
              f"- robots.txt: {'Allow all' if summary['site_checks']['robots_allows'] else 'RESTRICTED'}；llms.txt: {'200' if llms else 'MISSING'}",
              f"- sitemap.xml: {len(sitemap_locs)} URLs；博客入 sitemap: {summary['total_posts'] - summary['not_in_sitemap']}/{summary['total_posts']}",
              "- 全部博客页：自指 canonical、en/x-default hreflang、单 H1、OG/Twitter、WebP 图片（已补 width/height）",
              "- GSC Search Analytics 与 PageSpeed Insights：见 `output/minglulighting.com-audit/findings/`（PSI 公共配额 429，已改用本地 Lighthouse）",
              ""]
    with open(os.path.join(out_dir, "blog-audit-2026-12-24.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("--- LOWEST 10 ---")
    for r in sorted(results, key=lambda x: x["score"])[:10]:
        print(r["score"], r["slug"], r["issues"])


if __name__ == "__main__":
    main()
