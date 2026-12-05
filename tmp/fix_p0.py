import re, glob, os

CONSENT_JS = ("gtag('consent', 'default', {"
              "'ad_storage': 'denied',"
              "'analytics_storage': 'denied',"
              "'ad_user_data': 'denied',"
              "'ad_personalization': 'denied',"
              "'wait_for_update': 500});"
              "try{if(localStorage.getItem('cookie_consent')==='accepted')"
              "gtag('consent','update',{'ad_storage':'granted','analytics_storage':'granted',"
              "'ad_user_data':'granted','ad_personalization':'granted'});}catch(e){}")

# ---- 1. inject consent default into all pages with banner + gtag ----
n_inject = 0
for f in glob.glob('**/*.html', recursive=True):
    p = f.replace('\\', '/')
    if p.startswith(('tmp/', 'output/', '.git/', 'marketing/')):
        continue
    s = open(f, encoding='utf-8').read()
    if 'cookieBanner' not in s or 'gtag/js' not in s:
        continue
    if 'gtag(\'consent\', \'default\'' in s or "gtag('consent','default'" in s:
        continue
    # inject right after gtag function definition, before gtag('js')
    marker = "function gtag(){dataLayer.push(arguments);}"
    assert s.count(marker) == 1, (f, s.count(marker))
    s = s.replace(marker, marker + CONSENT_JS, 1)
    open(f, 'w', encoding='utf-8', newline='\n').write(s)
    n_inject += 1
print('consent injected:', n_inject)

# ---- 2. acceptCookies -> gtag consent update ----
p = 'assets/js/main.js'
s = open(p, encoding='utf-8').read()
old = """function acceptCookies() {
    localStorage.setItem('cookie_consent', 'accepted');
    var banner = document.getElementById('cookieBanner');
    if (banner) { banner.classList.remove('show'); }
}"""
new = """function acceptCookies() {
    localStorage.setItem('cookie_consent', 'accepted');
    if (typeof gtag === 'function') {
        gtag('consent', 'update', {
            'ad_storage': 'granted',
            'analytics_storage': 'granted',
            'ad_user_data': 'granted',
            'ad_personalization': 'granted'
        });
    }
    var banner = document.getElementById('cookieBanner');
    if (banner) { banner.classList.remove('show'); }
}"""
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('acceptCookies updated')

# ---- 3. thank-you.html: fix send_to + unify dedup key ----
p = 'thank-you.html'
s = open(p, encoding='utf-8').read()
assert s.count("'send_to': 'AW-18267116692'") == 1
s = s.replace("'send_to': 'AW-18267116692'",
              "'send_to': 'AW-18267116692/ONaACOu2sswcEJSpuIZE'")
assert s.count('lead_conversion_fired') == 2
s = s.replace('lead_conversion_fired', 'minglu_lead_fired')
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('thank-you fixed: send_to + dedup key')

# ---- 4. remove stale placeholder comment in gtag config (all pages) ----
n_c = 0
for f in glob.glob('**/*.html', recursive=True):
    p = f.replace('\\', '/')
    if p.startswith(('tmp/', 'output/', '.git/', 'marketing/')):
        continue
    s = open(f, encoding='utf-8').read()
    o = s
    s = s.replace("gtag('config', 'AW-18267116692');    // Google Ads — 替换为真实转化 ID",
                  "gtag('config', 'AW-18267116692');")
    s = s.replace("gtag('config', 'AW-18267116692');    // Google Ads",
                  "gtag('config', 'AW-18267116692');")
    if s != o:
        open(f, 'w', encoding='utf-8', newline='\n').write(s)
        n_c += 1
print('placeholder comments removed:', n_c)
