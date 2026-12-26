#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unify WhatsApp button copy to 'WhatsApp · 24h reply' and restyle the
floating chat button as a circular badge with a fading rotating ring.

Idempotent. Run from repo root: python marketing/whatsapp_button_refresh.py
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

COPY = 'WhatsApp \u00b7 24h reply'
WA_HREF = 'https://wa.me/8618098910947'
LINK_RE = re.compile(r'<a\b[^>]*' + re.escape(WA_HREF) + r'[^>]*>.*?</a>', re.S)

# Standalone CTA labels replaced by COPY. Inline sentence links and phone
# numbers in the footer are intentionally left untouched.
TARGET_TEXTS = {
    'WhatsApp',
    'Chat on WhatsApp',
    'Chat on WhatsApp \u2192',
    'Chat on WhatsApp Now',
    'Inquiry on WhatsApp',
    'Ask Our Experts',
    'Get Quote on WhatsApp',
}

# Main stylesheet block (replaces existing .whatsapp-float rules)
MAIN_CSS = """.whatsapp-float {
    position: fixed; bottom: 32px; right: 30px; z-index: 999;
    width: 60px; height: 60px; padding: 0;
    display: flex; align-items: center; justify-content: center;
    background: #25d366; color: #0b3b24;
    border: none; border-radius: 50%;
    box-shadow: 0 8px 26px rgba(37, 211, 102, .38);
    transition: transform .3s, box-shadow .3s;
    box-sizing: border-box;
}
.whatsapp-float::after {
    content: ''; position: absolute; inset: -8px;
    border: 1px solid rgba(37, 211, 102, .22);
    border-radius: 50%; pointer-events: none;
}
.whatsapp-float::before {
    content: ''; position: absolute; inset: -8px;
    border-radius: 50%;
    background: conic-gradient(from 0deg,
        rgba(37, 211, 102, .95) 0deg,
        rgba(37, 211, 102, .62) 100deg,
        rgba(37, 211, 102, .10) 220deg,
        rgba(37, 211, 102, 0) 300deg,
        rgba(37, 211, 102, 0) 360deg);
    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 2px), #000 calc(100% - 1px));
    mask: radial-gradient(farthest-side, transparent calc(100% - 2px), #000 calc(100% - 1px));
    animation: waRingSpin 3.6s linear infinite;
    pointer-events: none;
}
@keyframes waRingSpin { to { transform: rotate(360deg); } }
.whatsapp-float.shift-left { right: 150px; }
.whatsapp-float:hover {
    transform: translateY(-4px) scale(1.05);
    box-shadow: 0 12px 34px rgba(37, 211, 102, .55);
    color: #0b3b24;
}
.whatsapp-float svg { width: 32px; height: 32px; position: relative; z-index: 1; }
.whatsapp-float span { display: none; }
/* Keep the chat button clear of the compact cookie card */
body.cookie-active .whatsapp-float,
body.cookie-active .back-to-top { bottom: 174px; }
@media (max-width: 600px) {
    body.cookie-active .whatsapp-float,
    body.cookie-active .back-to-top { bottom: 154px; }
}"""

# Compact inline CSS for the 31 blog pages
BLOG_CSS = """.whatsapp-float{position:fixed;bottom:32px;right:30px;z-index:999;width:60px;height:60px;padding:0;display:flex;align-items:center;justify-content:center;background:#25d366;color:#0b3b24;border:none;border-radius:50%;box-shadow:0 8px 26px rgba(37,211,102,.38);transition:transform .3s,box-shadow .3s;box-sizing:border-box}
.whatsapp-float::after{content:'';position:absolute;inset:-8px;border:1px solid rgba(37,211,102,.22);border-radius:50%;pointer-events:none}
.whatsapp-float::before{content:'';position:absolute;inset:-8px;border-radius:50%;background:conic-gradient(from 0deg,rgba(37,211,102,.95) 0deg,rgba(37,211,102,.62) 100deg,rgba(37,211,102,.10) 220deg,rgba(37,211,102,0) 300deg,rgba(37,211,102,0) 360deg);-webkit-mask:radial-gradient(farthest-side,transparent calc(100% - 2px),#000 calc(100% - 1px));mask:radial-gradient(farthest-side,transparent calc(100% - 2px),#000 calc(100% - 1px));animation:waRingSpin 3.6s linear infinite;pointer-events:none}
@keyframes waRingSpin{to{transform:rotate(360deg)}}
.whatsapp-float.shift-left{right:150px}
.whatsapp-float:hover{transform:translateY(-4px) scale(1.05);box-shadow:0 12px 34px rgba(37,211,102,.55);color:#0b3b24}
.whatsapp-float svg{width:32px;height:32px;position:relative;z-index:1}
.whatsapp-float span{display:none}"""

MOBILE_MAIN = """    .whatsapp-float { bottom: 20px; right: 20px; width: 52px; height: 52px; }
    .whatsapp-float.shift-left { right: 114px; }
    .whatsapp-float svg { width: 28px; height: 28px; }
    .whatsapp-float span { display: none; }"""

MOBILE_BLOG = """.whatsapp-float{bottom:20px;right:20px;width:52px;height:52px}.whatsapp-float.shift-left{right:114px}.whatsapp-float svg{width:28px;height:28px}"""


def read(path):
    raw = open(path, 'rb').read().decode('utf-8')
    nl = '\r\n' if raw.count('\r\n') > raw.count('\n') / 2 else '\n'
    return raw.replace('\r\n', '\n'), nl, raw


def write(path, s, nl, orig):
    out = s.replace('\n', nl)
    if out != orig:
        open(path, 'wb').write(out.encode('utf-8'))
        return True
    return False


def replace_text_outside_svg(content, new_text):
    """Replace visible text nodes in link content while keeping <svg> intact."""
    spans = [(m.start() + 1, m.end() + 1) for m in re.finditer(r'<svg\b.*?</svg>', content, re.S)]
    first = [True]

    def repl(m):
        pos = m.start(2)
        if any(a <= pos < b for a, b in spans):
            return m.group(0)
        pre, txt, post = m.group(1), m.group(2), m.group(3)
        if not txt.strip():
            return m.group(0)
        if first[0]:
            first[0] = False
            return pre + new_text + post
        return pre + post

    # sentinels so leading and trailing text nodes are matched too
    return re.sub(r'(>)([^<>]*)(<)', repl, '>' + content + '<')[1:-1]


def patch_link(m):
    tag = m.group(0)
    body = tag[tag.index('>') + 1:tag.rindex('</a>')]
    plain = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', body)).strip()

    if 'whatsapp-float' in tag.split('>', 1)[0]:
        new_tag = re.sub(r'\s*<span>\s*Chat Now\s*</span>', '', tag)
        label = ' aria-label="%s" title="%s"' % (COPY, COPY)
        if re.search(r'\baria-label="[^"]*"', new_tag):
            new_tag = re.sub(r'\baria-label="[^"]*"', 'aria-label="%s"' % COPY, new_tag, count=1)
            if 'title=' not in new_tag.split('>', 1)[0]:
                new_tag = new_tag.replace('aria-label="%s"' % COPY, 'aria-label="%s" title="%s"' % (COPY, COPY), 1)
        else:
            new_tag = new_tag.replace('>', label + '>', 1)
        return new_tag

    if plain in TARGET_TEXTS:
        head, body = tag.split('>', 1)
        body, tail = body.rsplit('</a>', 1)
        return head + '>' + replace_text_outside_svg(body, COPY) + '</a>' + tail
    return tag


def patch_css():
    path = 'assets/css/style.css'
    orig, nl, raw = read(path)
    s = orig
    # Replace the whole .whatsapp-float rule set up to the next section marker
    start = s.find('.whatsapp-float {')
    end = s.find('/* === Page Hero', start)
    if start < 0 or end < 0:
        raise RuntimeError('main CSS float block not found')
    s = s[:start] + MAIN_CSS + '\n\n' + s[end:]

    # Mobile overrides inside the 600px media query
    old_mobile = '    .whatsapp-float { bottom: 20px; right: 20px; padding: 0 18px; height: 44px; }\n    .whatsapp-float.shift-left { right: 100px; }\n    .whatsapp-float span { display: none; }'
    if old_mobile in s:
        s = s.replace(old_mobile, MOBILE_MAIN, 1)
    elif MOBILE_MAIN not in s:
        raise RuntimeError('main CSS mobile block not found')
    return write(path, s, nl, raw)


def patch_js():
    path = 'assets/js/main.js'
    orig, nl, raw = read(path)
    s = orig
    s = s.replace("setTimeout(function() { banner.classList.add('show'); }, 500);",
                  "setTimeout(function() { banner.classList.add('show'); document.body.classList.add('cookie-active'); }, 500);")
    old_hide = "function hideCookieBanner() {\n    var banner = document.getElementById('cookieBanner');\n    if (banner) { banner.classList.remove('show'); }\n}"
    new_hide = "function hideCookieBanner() {\n    var banner = document.getElementById('cookieBanner');\n    if (banner) { banner.classList.remove('show'); }\n    document.body.classList.remove('cookie-active');\n}"
    s = re.sub(r'function hideCookieBanner\(\) \{.*?\n\}', new_hide, s, count=1, flags=re.S)
    if old_hide not in s and new_hide not in s:
        raise RuntimeError('hideCookieBanner not found')
    return write(path, s, nl, raw)


def patch_blog_inline(path):
    orig, nl, raw = read(path)
    s = orig
    st = re.search(r'<style>(.*?)</style>', s, re.S)
    if not st:
        return False
    css = st.group(1)
    start = css.find('.whatsapp-float{')
    if start < 0:
        return False
    # Remove old float rules up to the first .back-to-top rule
    end = css.find('.back-to-top{', start)
    if end < 0:
        raise RuntimeError(path + ': inline .back-to-top not found')
    new_css = css[:start] + BLOG_CSS + '\n' + css[end:]
    # Mobile media query override
    new_css = new_css.replace(
        '.whatsapp-float,.back-to-top{bottom:20px;right:20px;padding:0 18px;height:44px;font-size:13px}'
        '.whatsapp-float.shift-left{right:100px}'
        '.whatsapp-float span,.back-to-top span{display:none}',
        '.back-to-top{bottom:20px;right:20px;padding:0 18px;height:44px;font-size:13px}'
        '.back-to-top span{display:none}' + MOBILE_BLOG, 1)
    # Drop legacy inline cookie critical CSS so the shared card rules apply
    new_css = re.sub(r'^\.cookie-banner\{[^\n]*\}\n', '', new_css, flags=re.M)
    new_css = re.sub(r'^\.cookie-banner \.container\{[^\n]*\}\n', '', new_css, flags=re.M)
    new_css = re.sub(r'^\.cookie-banner a\{[^\n]*\}\n', '', new_css, flags=re.M)
    new_css = re.sub(r'^\.cookie-btn\{[^\n]*\}\n', '', new_css, flags=re.M)
    s = s[:st.start(1)] + new_css + s[st.end(1):]
    return write(path, s, nl, raw)


def patch_html(path):
    orig, nl, raw = read(path)
    s = LINK_RE.sub(patch_link, orig)
    if path.startswith('blog/') and '<style>' in s:
        # inline CSS handled separately
        pass
    return write(path, s, nl, raw)


def main():
    changed = []
    if patch_css():
        changed.append('assets/css/style.css')
    if patch_js():
        changed.append('assets/js/main.js')
    files = [f.replace('\\', '/') for f in glob.glob('*.html')]
    for d in ('blog', 'category', 'product', 'lp'):
        files += [f.replace('\\', '/') for f in glob.glob(d + '/*.html')]
    for f in sorted(set(files)):
        if patch_html(f):
            changed.append(f)
        if f.startswith('blog/') and patch_blog_inline(f):
            if f not in changed:
                changed.append(f)
    print('changed files:', len(changed))


if __name__ == '__main__':
    main()
