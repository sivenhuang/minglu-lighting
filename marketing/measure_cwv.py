# -*- coding: utf-8 -*-
"""Measure CWV / Lighthouse without being blocked by PSI public quota (429).

Priority:
  1) GOOGLE_API_KEY (env or HKCU\\Environment) -> PageSpeed Insights v5 (field + lab)
  2) fallback -> local Chrome + Lighthouse CLI (lab metrics, no API quota)

Usage:
  python marketing/measure_cwv.py https://minglulighting.com/ --output output/minglulighting.com-audit/findings/cwv.json
"""
import argparse, importlib.util, json, os, shutil, subprocess, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SG_PATH = os.path.join(ROOT, "marketing", "submit-to-google.py")


def reg_env(name):
    if os.environ.get(name):
        return os.environ[name]
    if os.name != "nt":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            val, _ = winreg.QueryValueEx(k, name)
            os.environ[name] = val
            return val
    except Exception:
        return None


def psi(url, api_key, strategy="mobile"):
    spec = importlib.util.spec_from_file_location("submit_to_google", SG_PATH)
    sg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sg)
    q = urllib.parse.urlencode({"url": url, "strategy": strategy,
                                "category": "PERFORMANCE", "key": api_key})
    req = urllib.request.Request("https://www.googleapis.com/pagespeedonline/v5/runPagespeed?" + q)
    with sg._proxy_handler().open(req, timeout=90) as r:
        d = json.loads(r.read().decode("utf-8"))
    if d.get("error"):
        raise RuntimeError("PSI error: %s" % d["error"])
    lr = d.get("lighthouseResult", {})
    audits = lr.get("audits", {})
    return {
        "source": "pagespeed-insights-v5",
        "strategy": strategy,
        "performance_score": lr.get("categories", {}).get("performance", {}).get("score"),
        "lcp_ms": audits.get("largest-contentful-paint", {}).get("numericValue"),
        "cls": audits.get("cumulative-layout-shift", {}).get("numericValue"),
        "tbt_ms": audits.get("total-blocking-time", {}).get("numericValue"),
        "fcp_ms": audits.get("first-contentful-paint", {}).get("numericValue"),
        "field": d.get("loadingExperience", {}),
        "raw": d,
    }


def chrome_path():
    candidates = [
        os.environ.get("CHROME_PATH"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def lighthouse(url, tmp_path):
    exe = chrome_path()
    if not exe:
        raise RuntimeError("No local Chrome/Edge found for Lighthouse fallback")
    env = os.environ.copy()
    proxy = reg_env("GSC_PROXY") or "http://127.0.0.1:7897"
    env["HTTP_PROXY"] = env["HTTPS_PROXY"] = proxy
    env["CHROME_PATH"] = exe
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    cmd = [npx, "--yes", "lighthouse@12", url,
           "--only-categories=performance,accessibility,best-practices,seo",
           "--output=json", "--output-path=" + tmp_path,
           "--chrome-flags=--headless=new --no-sandbox --disable-gpu", "--quiet"]
    subprocess.run(cmd, env=env, check=True, timeout=300)
    d = json.load(open(tmp_path, "r", encoding="utf-8"))
    audits = d.get("audits", {})
    return {
        "source": "local-lighthouse (lab; PSI public quota 429 fallback)",
        "strategy": "mobile",
        "performance_score": d.get("categories", {}).get("performance", {}).get("score"),
        "accessibility_score": d.get("categories", {}).get("accessibility", {}).get("score"),
        "best_practices_score": d.get("categories", {}).get("best-practices", {}).get("score"),
        "seo_score": d.get("categories", {}).get("seo", {}).get("score"),
        "lcp_ms": audits.get("largest-contentful-paint", {}).get("numericValue"),
        "cls": audits.get("cumulative-layout-shift", {}).get("numericValue"),
        "tbt_ms": audits.get("total-blocking-time", {}).get("numericValue"),
        "fcp_ms": audits.get("first-contentful-paint", {}).get("numericValue"),
        "raw": d,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url", nargs="?", default="https://minglulighting.com/")
    ap.add_argument("--output", default=os.path.join(ROOT, "output", "minglulighting.com-audit", "findings", "cwv.json"))
    args = ap.parse_args()

    key = reg_env("GOOGLE_API_KEY")
    try:
        if not key:
            raise RuntimeError("GOOGLE_API_KEY not configured")
        result = psi(args.url, key)
        print("Using PSI v5 with GOOGLE_API_KEY")
    except Exception as e:
        print("PSI unavailable (%s); falling back to local Lighthouse" % str(e)[:120])
        tmp = args.output + ".lh.json"
        result = lighthouse(args.url, tmp)
        try:
            os.remove(tmp)
        except OSError:
            pass

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("source:", result["source"])
    print("performance_score:", result["performance_score"])
    print("LCP ms:", result["lcp_ms"], "CLS:", result["cls"], "TBT ms:", result["tbt_ms"])
    if "seo_score" in result:
        print("accessibility:", result["accessibility_score"], "best-practices:", result["best_practices_score"], "seo:", result["seo_score"])


if __name__ == "__main__":
    main()
