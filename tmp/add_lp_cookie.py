import glob, re

CONSENT = ("gtag('consent', 'default', {"
           "'ad_storage': 'denied','analytics_storage': 'denied',"
           "'ad_user_data': 'denied','ad_personalization': 'denied',"
           "'wait_for_update': 500});"
           "try{if(localStorage.getItem('cookie_consent')==='accepted')"
           "gtag('consent','update',{'ad_storage':'granted','analytics_storage':'granted',"
           "'ad_user_data':'granted','ad_personalization':'granted'});}catch(e){}")

CSS = """/* Cookie consent */
.cookie-banner{position:fixed;left:0;right:0;bottom:0;z-index:9999;background:#0f172a;color:#fff;padding:16px 24px;display:none;box-shadow:0 -4px 20px rgba(0,0,0,.2)}
.cookie-banner.show{display:block}
.cookie-banner .container{max-width:1200px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;gap:20px}
.cookie-banner p{margin:0;font-size:14px;line-height:1.5}
.cookie-banner a{color:#5eead4;text-decoration:underline}
.cookie-btn{background:#0d9488;color:#fff;border:0;border-radius:6px;padding:10px 22px;font-size:14px;font-weight:700;cursor:pointer;white-space:nowrap}
.cookie-btn:hover{background:#0f766e}
@media(max-width:640px){.cookie-banner .container{flex-direction:column;text-align:center}}
"""

BANNER_LP = """<!-- Cookie Consent -->
<div class="cookie-banner" id="cookieBanner">
  <div class="container">
    <p>We use cookies to measure traffic and ad performance. Read our <a href="/privacy.html">Privacy Policy</a>.</p>
    <button class="cookie-btn" onclick="acceptCookies()">Accept</button>
  </div>
</div>
<script>
function acceptCookies(){
  try{localStorage.setItem('cookie_consent','accepted');}catch(e){}
  if(typeof gtag==='function')gtag('consent','update',{'ad_storage':'granted','analytics_storage':'granted','ad_user_data':'granted','ad_personalization':'granted'});
  var b=document.getElementById('cookieBanner');if(b)b.classList.remove('show');
}
(function(){try{if(localStorage.getItem('cookie_consent')==='accepted')return;}catch(e){}
  setTimeout(function(){var b=document.getElementById('cookieBanner');if(b)b.classList.add('show');},500);
})();
</script>
"""

MARKER = "function gtag(){dataLayer.push(arguments);}"

# ---- lp pages ----
for f in sorted(glob.glob('lp/*.html')):
    s = open(f, encoding='utf-8').read()
    if 'cookieBanner' in s:
        print('skip (already has banner)', f)
        continue
    assert s.count(MARKER) == 1, (f, s.count(MARKER))
    s = s.replace(MARKER, MARKER + CONSENT, 1)
    assert s.count('</style>') >= 1
    s = s.replace('</style>', CSS + '</style>', 1)
    assert s.count('</body>') == 1
    s = s.replace('</body>', BANNER_LP + '</body>', 1)
    open(f, 'w', encoding='utf-8', newline='\n').write(s)
    print('lp done', f)

# ---- thank-you ----
f = 'thank-you.html'
s = open(f, encoding='utf-8').read()
if 'cookieBanner' not in s:
    # Conversion page: keep unconditional reporting so Ads attribution is intact.
    # Add banner for disclosure only; main.js acceptCookies is already loaded.
    BANNER_TY = """<!-- Cookie Consent -->
<div class="cookie-banner" id="cookieBanner">
  <div class="container">
    <p>We use cookies to measure traffic and ad performance. Read our <a href="/privacy.html">Privacy Policy</a>.</p>
    <button class="cookie-btn" onclick="acceptCookies()">Accept</button>
  </div>
</div>
"""
    assert s.count('</body>') == 1
    s = s.replace('</body>', BANNER_TY + '</body>', 1)
    open(f, 'w', encoding='utf-8', newline='\n').write(s)
    print('thank-you done (banner only, no consent default)')
