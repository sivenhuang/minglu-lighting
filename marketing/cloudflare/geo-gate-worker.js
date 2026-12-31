/**
 * Minglu Lighting geo gate (Cloudflare Worker, Free plan compatible)
 * Route: minglulighting.com/*
 *
 * Flow:
 *   1. Activation link /...?mlpass=<token> -> set cookie, 302 to same URL without the param.
 *   2. Whitelist (valid cookie, or CF-Connecting-IP in env.WHITELIST_IPS) -> pass to origin.
 *   3. Block: country in BLOCK_COUNTRIES, or (simplified-Chinese primary Accept-Language
 *      and country not in LANG_EXEMPT_COUNTRIES).
 *        - HTML navigation -> 200 placeholder page (no-store, noindex)
 *        - Any other request -> 403 empty (no-store)
 *   4. Everything else -> fetch origin (GitHub Pages) untouched.
 *
 * Worker vars / secrets:
 *   MLPASS_TOKEN   Secret (required for whitelist), 32+ char hex
 *   WHITELIST_IPS  Optional plain var, comma separated, e.g. "1.2.3.4,5.6.7.8"
 *
 * LANG_CHECK: 'off' | 'mild' | 'strict'
 *   mild   = simplified-Chinese primary tag (zh, zh-cn, zh-sg, zh-hans*) and country not exempt
 *   strict = any zh* primary tag and country not exempt
 */

const CONFIG = {
  BLOCK_COUNTRIES: ['CN'],
  LANG_CHECK: 'mild',
  LANG_EXEMPT_COUNTRIES: ['HK', 'MO', 'TW', 'SG', 'MY'],
  COOKIE_NAME: 'mlpass',
  COOKIE_MAX_AGE: 31536000, // 1 year
  PLACEHOLDER_PATH: '/soon.html',
  PLACEHOLDER_FALLBACK:
    '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<meta name="robots" content="noindex,nofollow"><title>Under construction | Minglu Lighting</title>' +
    '<body style="font-family:system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;background:#f8fafc;color:#0f172a;text-align:center">' +
    '<main><h1 style="font-size:1.75rem;margin:0 0 12px">Website under construction</h1>' +
    '<p style="color:#64748b;margin:0">We are rebuilding our site. Please check back soon.</p></main></body></html>',
};

function timingSafeEqual(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string') return false;
  const enc = new TextEncoder();
  const x = enc.encode(a);
  const y = enc.encode(b);
  if (x.length === 0 || x.length !== y.length) return false;
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= x[i] ^ y[i];
  return diff === 0;
}

function getCookie(request, name) {
  const raw = request.headers.get('Cookie') || '';
  for (const part of raw.split(';')) {
    const idx = part.indexOf('=');
    if (idx === -1) continue;
    if (part.slice(0, idx).trim() === name) return part.slice(idx + 1).trim();
  }
  return '';
}

function primaryLanguage(header) {
  if (!header) return '';
  return header.split(',')[0].split(';')[0].trim().toLowerCase();
}

// Simplified-Chinese primary tags only; traditional tags (zh-tw, zh-hk, zh-mo, zh-hant) are
// left to the geo check and are not treated as mainland-Chinese in mild mode.
function isSimplifiedChinese(tag) {
  return tag === 'zh' || tag === 'zh-cn' || tag === 'zh-sg' || tag === 'zh-my' || tag.startsWith('zh-hans');
}

function shouldBlock(request) {
  const cf = request.cf || {};
  const country = (cf.country || '').toUpperCase();
  if (CONFIG.BLOCK_COUNTRIES.includes(country)) return true;
  if (CONFIG.LANG_CHECK === 'off') return false;
  const lang = primaryLanguage(request.headers.get('Accept-Language') || '');
  const zh = CONFIG.LANG_CHECK === 'strict' ? lang.startsWith('zh') : isSimplifiedChinese(lang);
  if (!zh) return false;
  return !CONFIG.LANG_EXEMPT_COUNTRIES.includes(country);
}

function isWhitelisted(request, env) {
  const token = (env && env.MLPASS_TOKEN) || '';
  if (token && timingSafeEqual(getCookie(request, CONFIG.COOKIE_NAME), token)) return true;
  const ips = ((env && env.WHITELIST_IPS) || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
  if (ips.length) {
    const ip = (request.headers.get('CF-Connecting-IP') || '').trim();
    if (ip && ips.includes(ip)) return true;
  }
  return false;
}

function wantsHtml(request) {
  if (request.method !== 'GET' && request.method !== 'HEAD') return false;
  const accept = request.headers.get('Accept') || '';
  return accept.includes('text/html') || accept.trim() === '*/*';
}

async function servePlaceholder(request, url) {
  let html = CONFIG.PLACEHOLDER_FALLBACK;
  try {
    const res = await fetch(new URL(CONFIG.PLACEHOLDER_PATH, url.origin).toString(), { method: 'GET' });
    if (res.ok) {
      const text = await res.text();
      if (text && text.length > 200) html = text;
    }
  } catch (e) {
    // origin unreachable -> inline fallback
  }
  return new Response(request.method === 'HEAD' ? null : html, {
    status: 200,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store, no-cache, must-revalidate',
      'X-Robots-Tag': 'noindex, nofollow',
    },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const token = (env && env.MLPASS_TOKEN) || '';

    // 1. Whitelist activation link
    if (token && url.searchParams.has(CONFIG.COOKIE_NAME)) {
      const supplied = url.searchParams.get(CONFIG.COOKIE_NAME) || '';
      if (timingSafeEqual(supplied, token)) {
        const clean = new URL(url.toString());
        clean.searchParams.delete(CONFIG.COOKIE_NAME);
        const secure = clean.protocol === 'https:' ? '; Secure' : '';
        return new Response(null, {
          status: 302,
          headers: {
            Location: clean.pathname + clean.search + clean.hash,
            'Set-Cookie':
              CONFIG.COOKIE_NAME + '=' + token + '; Path=/; Max-Age=' + CONFIG.COOKIE_MAX_AGE +
              '; HttpOnly; SameSite=Lax' + secure,
            'Cache-Control': 'no-store',
          },
        });
      }
      // wrong token -> fall through to normal rules
    }

    // 2. Whitelisted visitors pass straight to origin
    if (isWhitelisted(request, env)) {
      return fetch(request);
    }

    // 3. Blocked audience
    if (shouldBlock(request)) {
      if (wantsHtml(request)) {
        return servePlaceholder(request, url);
      }
      return new Response(null, {
        status: 403,
        headers: { 'Cache-Control': 'no-store' },
      });
    }

    // 4. Everyone else: untouched pass-through
    return fetch(request);
  },
};
