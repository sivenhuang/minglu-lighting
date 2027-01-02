/**
 * Minglu Lighting edge worker (Cloudflare Workers, ES module)
 * Route: minglulighting.com/*
 *
 * 一、中国访客拦截（geo gate）
 *   1. Activation link /...?mlpass=<token> -> set cookie, 302 to same URL without the param.
 *   2. Whitelist (valid cookie, or CF-Connecting-IP in env.WHITELIST_IPS) -> pass to origin.
 *   3. Block: country in BLOCK_COUNTRIES, or (simplified-Chinese primary Accept-Language
 *      and country not in LANG_EXEMPT_COUNTRIES).
 *        - HTML navigation -> 200 placeholder page (no-store, noindex)
 *        - Any other request -> 403 empty (no-store)
 *   4. Everything else -> fetch origin (GitHub Pages) untouched.
 *
 * 二、WhatsApp 点击统计 + 实时邮件
 *   POST /api/wa-click   前端（main.js）sendBeacon 上报一次点击
 *                        -> 记录到 KV；同一访客(IP)+同一按钮+同一产品 15 分钟内只发一封邮件
 *   GET  /api/wa-stats?key=<WA_STATS_KEY>[&format=json]
 *                        -> 统计页（总点击 / 近 24h / 近 7 天 / Top 产品 / Top 来源页 / 明细）
 *
 * Worker variables / secrets / bindings:
 *   MLPASS_TOKEN   Secret (required for whitelist), 32+ char hex
 *   WHITELIST_IPS  Optional plain var, comma separated, e.g. "1.2.3.4,5.6.7.8"
 *   WA_STATS_KEY   Secret, 统计页访问 key（未设置则统计页完全关闭）
 *   WA_TO          Optional plain var, 收件邮箱，默认 hwei_344370758@163.com
 *   WA_FROM        Optional plain var, 发件地址，默认 wa-alerts@minglulighting.com
 *   EMAIL          Send Email binding（Cloudflare Email Sending）
 *   WA_KV          KV namespace binding（去重 + 事件存储，保留 180 天）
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

const WA = {
  CLICK_PATH: '/api/wa-click',
  STATS_PATH: '/api/wa-stats',
  TO_DEFAULT: 'hwei_344370758@163.com',
  FROM_DEFAULT: 'wa-alerts@minglulighting.com',
  SITE_ORIGIN: 'https://minglulighting.com',
  DEDUPE_TTL: 900, // 同一访客 + 同一按钮 + 同一产品，15 分钟内只发一封邮件
  EVENT_TTL: 180 * 86400, // 事件在 KV 保留 180 天
  MAX_BODY: 4096,
  MAX_LIST_PAGES: 20,
};

const PAGE_TYPE_LABELS = {
  home: '首页',
  product: '产品页',
  category: '分类页',
  blog: '博客',
  products: '产品总览',
  other: '其他页面',
};

const BUTTON_LABELS = {
  product_cta: '产品页主按钮',
  card: '产品卡片按钮',
  float: '右下角悬浮按钮',
  hero_cta: '首页主 CTA',
  cta: '页面 CTA 按钮',
  header: '顶部导航图标',
  footer: '页脚链接',
  contact_form: '联系表单提交',
  link: '其他链接',
};

/* ========================= Geo gate helpers ========================= */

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

/* ========================= WhatsApp click helpers ========================= */

function jsonResponse(obj, status) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
    },
  });
}

function cleanText(value, maxLen) {
  return String(value == null ? '' : value)
    .replace(/[\u0000-\u001f\u007f]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, maxLen);
}

function pad(n, len) {
  let s = String(n);
  while (s.length < len) s = '0' + s;
  return s;
}

function randHex(bytes) {
  const arr = new Uint8Array(bytes);
  crypto.getRandomValues(arr);
  return Array.from(arr)
    .map((b) => pad(b.toString(16), 2))
    .join('');
}

async function sha256Hex(input) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(input));
  return Array.from(new Uint8Array(buf))
    .map((b) => pad(b.toString(16), 2))
    .join('');
}

function describeUa(ua) {
  const u = ua || '';
  let browser = '';
  if (/Edg\//.test(u)) browser = 'Edge';
  else if (/OPR\//.test(u)) browser = 'Opera';
  else if (/Chrome\//.test(u)) browser = 'Chrome';
  else if (/Firefox\//.test(u)) browser = 'Firefox';
  else if (/Safari\//.test(u)) browser = 'Safari';
  else if (/bot|crawl|spider|slurp/i.test(u)) browser = 'Bot';
  if (!browser) return '未知浏览器';
  let os = '';
  if (/iPhone|iPad|iPod/.test(u)) os = 'iOS';
  else if (/Android/.test(u)) os = 'Android';
  else if (/Mac OS X/.test(u)) os = 'macOS';
  else if (/Windows/.test(u)) os = 'Windows';
  else if (/Linux/.test(u)) os = 'Linux';
  return os ? browser + ' · ' + os : browser;
}

function escapeHtml(value) {
  return String(value == null ? '' : value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function beijingTime(ts) {
  const d = new Date(ts + 8 * 3600000);
  return d.toISOString().replace('T', ' ').slice(0, 19);
}

function utcTime(ts) {
  return new Date(ts).toISOString().replace('T', ' ').slice(0, 19);
}

function pageTypeLabel(type) {
  return PAGE_TYPE_LABELS[type] || '其他页面';
}

function buttonLabel(btn) {
  return BUTTON_LABELS[btn] || btn || '其他链接';
}

function refDisplay(ref) {
  if (!ref) return '直接访问';
  if (ref.startsWith('/')) return WA.SITE_ORIGIN + ref;
  return ref;
}

function formatWaEmail(rec) {
  const btn = buttonLabel(rec.btn);
  const type = pageTypeLabel(rec.pageType);
  const pageUrl = WA.SITE_ORIGIN + rec.page;
  const loc = [rec.country, rec.city, rec.region].filter(Boolean).join(' / ') || '未知';
  const ref = refDisplay(rec.ref);
  const utm = rec.utm || '—';
  const time = beijingTime(rec.ts) + ' (北京时间) · ' + utcTime(rec.ts) + ' UTC';
  const device = (rec.dev ? rec.dev + ' · ' : '') + rec.browser;

  const subject =
    'WhatsApp 点击 · ' + rec.topic.slice(0, 80) + ' · ' + btn;

  const text = [
    'WhatsApp 点击通知',
    '',
    '意向产品: ' + rec.topic,
    '来源页面: ' + pageUrl + ' (' + type + ')',
    '页面标题: ' + (rec.pageTitle || '—'),
    '按钮位置: ' + btn + (rec.btnText ? ' [' + rec.btnText + ']' : ''),
    '访客位置: ' + loc,
    '设备环境: ' + device + ' · ' + (rec.lang || '未知语言'),
    '来源站点: ' + ref,
    'UTM: ' + utm,
    '时间: ' + time,
    '会话 ID: ' + (rec.sid || '—'),
  ].join('\n');

  const rows = [
    ['来源页面', '<a href="' + escapeHtml(pageUrl) + '" style="color:#0d9488;text-decoration:underline;word-break:break-all">' + escapeHtml(rec.page) + '</a> <span style="color:#64748b">(' + escapeHtml(type) + ')</span>', false],
    ['页面标题', escapeHtml(rec.pageTitle || '—'), false],
    ['按钮位置', escapeHtml(btn) + (rec.btnText ? ' <span style="color:#64748b">[' + escapeHtml(rec.btnText) + ']</span>' : ''), false],
    ['访客位置', escapeHtml(loc), false],
    ['设备环境', escapeHtml(device) + ' · ' + escapeHtml(rec.lang || '未知语言'), false],
    ['来源站点', '<span style="word-break:break-all">' + escapeHtml(ref) + '</span>', false],
    ['UTM', escapeHtml(utm), false],
    ['时间', escapeHtml(time), false],
    ['会话 ID', escapeHtml(rec.sid || '—'), false],
  ];

  const rowsHtml = rows
    .map((r) => {
      const labelCell =
        '<td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#64748b;font-size:13px;white-space:nowrap;vertical-align:top;width:92px">' +
        escapeHtml(r[0]) +
        '</td>';
      const valueCell =
        '<td style="padding:10px 12px;border-bottom:1px solid #e2e8f0;color:#0f172a;font-size:14px;line-height:1.55;' +
        (r[2] ? 'font-weight:700;' : '') +
        '">' +
        r[1] +
        '</td>';
      return '<tr>' + labelCell + valueCell + '</tr>';
    })
    .join('');

  const html =
    '<!doctype html><html><body style="margin:0;padding:0;background:#f1f5f9">' +
    '<div style="max-width:600px;margin:0 auto;padding:24px 12px">' +
    '<div style="background:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #e2e8f0;font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',\'PingFang SC\',\'Microsoft YaHei\',Arial,sans-serif">' +
    '<div style="background:#0d9488;padding:18px 24px;color:#ffffff">' +
    '<div style="font-size:12px;letter-spacing:1px;opacity:.85">MINGLU LIGHTING · 官网实时提醒</div>' +
    '<div style="font-size:20px;font-weight:700;margin-top:6px">WhatsApp 点击通知</div>' +
    '</div>' +
    '<div style="padding:18px 24px 6px">' +
    '<div style="font-size:13px;color:#64748b">意向产品</div>' +
    '<div style="font-size:19px;font-weight:700;color:#0f172a;margin-top:4px;line-height:1.4">' +
    escapeHtml(rec.topic) +
    '</div>' +
    '</div>' +
    '<div style="padding:10px 12px 4px">' +
    '<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="border-collapse:collapse">' +
    rowsHtml +
    '</table>' +
    '</div>' +
    '<div style="padding:16px 24px 22px">' +
    '<a href="' + escapeHtml(pageUrl) + '" style="display:inline-block;background:#0d9488;color:#ffffff;text-decoration:none;font-size:14px;font-weight:600;padding:10px 20px;border-radius:8px">打开来源页面</a>' +
    '</div>' +
    '</div>' +
    '<div style="text-align:center;color:#94a3b8;font-size:12px;padding:14px 0 0">同一点击 15 分钟内只提醒一次 · minglulighting.com</div>' +
    '</div>' +
    '</body></html>';

  return { subject, text, html };
}

async function sendWaEmail(env, rec) {
  if (!env || !env.EMAIL || typeof env.EMAIL.send !== 'function') {
    return { sent: false, error: 'EMAIL binding missing' };
  }
  const to = ((env.WA_TO || WA.TO_DEFAULT) || '').trim();
  const from = ((env.WA_FROM || WA.FROM_DEFAULT) || '').trim();
  const mail = formatWaEmail(rec);
  try {
    await env.EMAIL.send({
      from,
      to,
      subject: mail.subject,
      text: mail.text,
      html: mail.html,
    });
    return { sent: true };
  } catch (e) {
    return { sent: false, error: String((e && e.message) || e).slice(0, 200) };
  }
}

async function handleWaClick(request, env) {
  const silent = () => new Response(null, { status: 204, headers: { 'Cache-Control': 'no-store' } });

  // 被拦截地区的请求不计入（站点对中国访客本来也不可见）
  if (shouldBlock(request)) return silent();

  let raw = '';
  try {
    raw = await request.text();
  } catch (e) {
    raw = '';
  }
  if (!raw || raw.length > WA.MAX_BODY) return jsonResponse({ ok: false, error: 'bad_body' }, 400);

  let data;
  try {
    data = JSON.parse(raw);
  } catch (e) {
    return jsonResponse({ ok: false, error: 'bad_json' }, 400);
  }
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    return jsonResponse({ ok: false, error: 'bad_json' }, 400);
  }

  const cf = request.cf || {};
  const now = Date.now();
  const ua = request.headers.get('User-Agent') || '';
  let page = cleanText(data.page, 140) || '/';
  if (page.charAt(0) !== '/') page = '/' + page;
  let pageType = cleanText(data.pageType, 16) || 'other';
  if (!PAGE_TYPE_LABELS[pageType]) pageType = 'other';
  let btn = cleanText(data.btn, 24) || 'link';
  if (!BUTTON_LABELS[btn]) btn = 'link';

  const rec = {
    ts: now,
    page,
    pageType,
    pageTitle: cleanText(data.pageTitle, 120),
    topic: cleanText(data.topic, 140) || 'General inquiry',
    btn,
    btnText: cleanText(data.btnText, 40),
    ref: cleanText(data.ref, 200),
    utm: cleanText(data.utm, 120),
    lang: cleanText(data.lang, 20),
    dev: cleanText(data.dev, 10),
    sid: cleanText(data.sid, 24),
    country: String(cf.country || '').toUpperCase().slice(0, 2),
    city: cleanText(cf.city, 60),
    region: cleanText(cf.region, 40),
    browser: describeUa(ua),
  };

  const kv = env && env.WA_KV;

  // 去重：同一访客(IP) + 同一按钮 + 同一产品/主题，15 分钟内只发一封
  let deduped = false;
  if (kv) {
    try {
      const ip = request.headers.get('CF-Connecting-IP') || '';
      const dedupeSrc = [ip, rec.btn, rec.topic.toLowerCase()].join('|');
      const dedupeKey = 'dd:' + (await sha256Hex(dedupeSrc)).slice(0, 32);
      const seen = await kv.get(dedupeKey);
      if (seen) {
        deduped = true;
      } else {
        await kv.put(dedupeKey, String(now), { expirationTtl: WA.DEDUPE_TTL });
      }
    } catch (e) {
      // KV 异常不阻断邮件
      deduped = false;
    }
  }
  if (deduped) return jsonResponse({ ok: true, deduped: true, emailed: false });

  // 实时邮件
  const mail = await sendWaEmail(env, rec);
  rec.emailed = mail.sent;
  if (!mail.sent && mail.error) rec.emailError = mail.error;

  // 写入事件（metadata 供统计页快速聚合，value 保留完整记录）
  if (kv) {
    try {
      const evKey = 'ev:' + pad(now, 13) + ':' + randHex(3);
      const meta = {
        ts: now,
        ty: rec.pageType,
        tp: rec.topic.slice(0, 70),
        bt: rec.btn,
        cy: rec.country,
        pg: rec.page.slice(0, 80),
        em: mail.sent ? 1 : 0,
      };
      await kv.put(evKey, JSON.stringify(rec), {
        expirationTtl: WA.EVENT_TTL,
        metadata: meta,
      });
    } catch (e) {
      // 统计写入失败不影响响应
    }
  }

  return jsonResponse({ ok: true, deduped: false, emailed: mail.sent });
}

/* ========================= Stats ========================= */

async function loadWaEvents(env) {
  const out = [];
  const kv = env && env.WA_KV;
  if (!kv) return out;
  let cursor;
  let pages = 0;
  try {
    do {
      const res = await kv.list({ prefix: 'ev:', cursor, limit: 1000 });
      const keys = (res && res.keys) || [];
      for (const k of keys) {
        const m = k.metadata || {};
        const parts = String(k.name || '').split(':');
        out.push({
          ts: Number(m.ts) || Number(parts[1]) || 0,
          ty: m.ty || 'other',
          tp: m.tp || '',
          bt: m.bt || '',
          cy: m.cy || '',
          pg: m.pg || '',
          em: m.em ? 1 : 0,
        });
      }
      cursor = res && !res.list_complete ? res.cursor : undefined;
      pages++;
    } while (cursor && pages < WA.MAX_LIST_PAGES);
  } catch (e) {
    // KV list 失败时返回已取到的部分
  }
  out.sort((a, b) => b.ts - a.ts);
  return out;
}

function summarizeWaEvents(events, now) {
  const day = 86400000;
  const total = events.length;
  let last24h = 0;
  let last7d = 0;
  let last30d = 0;
  let emailed = 0;
  const byType = {};
  const byTopic = {};
  const byBtn = {};
  const byCountry = {};
  const byPage = {};
  const dailyMap = {};

  for (let i = 13; i >= 0; i--) {
    const d = new Date(now - i * day + 8 * 3600000).toISOString().slice(0, 10);
    dailyMap[d] = 0;
  }

  for (const e of events) {
    const age = now - e.ts;
    if (age <= day) last24h++;
    if (age <= 7 * day) last7d++;
    if (age <= 30 * day) last30d++;
    if (e.em) emailed++;
    byType[e.ty] = (byType[e.ty] || 0) + 1;
    if (e.tp) byTopic[e.tp] = (byTopic[e.tp] || 0) + 1;
    if (e.bt) byBtn[e.bt] = (byBtn[e.bt] || 0) + 1;
    if (e.cy) byCountry[e.cy] = (byCountry[e.cy] || 0) + 1;
    if (e.pg) byPage[e.pg] = (byPage[e.pg] || 0) + 1;
    if (e.ts) {
      const d = new Date(e.ts + 8 * 3600000).toISOString().slice(0, 10);
      if (d in dailyMap) dailyMap[d]++;
    }
  }

  const top = (obj, n) =>
    Object.entries(obj)
      .sort((a, b) => b[1] - a[1])
      .slice(0, n)
      .map(([key, count]) => ({ key, count }));

  return {
    generatedAt: now,
    total,
    last24h,
    last7d,
    last30d,
    emailed,
    byType: top(byType, 10),
    byButton: top(byBtn, 10),
    byCountry: top(byCountry, 10),
    topProducts: top(byTopic, 15),
    topPages: top(byPage, 15),
    daily: Object.entries(dailyMap).map(([date, count]) => ({ date, count })),
    recent: events.slice(0, 60).map((e) => ({
      ts: e.ts,
      topic: e.tp,
      btn: e.bt,
      page: e.pg,
      pageType: e.ty,
      country: e.cy,
      emailed: e.em,
    })),
  };
}

function renderWaStatsHtml(stats) {
  const esc = escapeHtml;
  const maxDaily = Math.max(1, ...stats.daily.map((d) => d.count));
  const maxProduct = Math.max(1, ...stats.topProducts.map((d) => d.count));
  const maxPage = Math.max(1, ...stats.topPages.map((d) => d.count));

  const dailyBars = stats.daily
    .map((d) => {
      const h = Math.round((d.count / maxDaily) * 70);
      return (
        '<div style="flex:1;display:flex;flex-direction:column;align-items:center;min-width:0" title="' +
        esc(d.date) +
        '：' +
        d.count +
        ' 次">' +
        '<div style="font-size:11px;color:#64748b;margin-bottom:4px">' +
        (d.count || '') +
        '</div>' +
        '<div style="width:70%;max-width:22px;height:' +
        h +
        'px;background:#0d9488;border-radius:3px 3px 0 0;min-height:' +
        (d.count ? '3' : '0') +
        'px"></div>' +
        '<div style="font-size:10px;color:#94a3b8;margin-top:5px;white-space:nowrap">' +
        esc(d.date.slice(5)) +
        '</div>' +
        '</div>'
      );
    })
    .join('');

  const barList = (items, max, labelFn) => {
    if (!items.length) return '<p style="color:#94a3b8;font-size:13px;margin:8px 0">暂无数据</p>';
    return items
      .map((it) => {
        const pct = Math.max(4, Math.round((it.count / max) * 100));
        return (
          '<div style="margin:8px 0">' +
          '<div style="display:flex;justify-content:space-between;gap:12px;font-size:13px;color:#0f172a;margin-bottom:3px">' +
          '<span style="word-break:break-word">' +
          esc(labelFn(it.key)) +
          '</span><strong style="white-space:nowrap">' +
          it.count +
          '</strong></div>' +
          '<div style="height:6px;background:#e2e8f0;border-radius:3px;overflow:hidden"><div style="height:6px;width:' +
          pct +
          '%;background:#0d9488;border-radius:3px"></div></div>' +
          '</div>'
        );
      })
      .join('');
  };

  const pillList = (items, labelFn) => {
    if (!items.length) return '<span style="color:#94a3b8;font-size:13px">暂无数据</span>';
    return items
      .map(
        (it) =>
          '<span style="display:inline-block;background:#f0fdfa;border:1px solid #99f6e4;color:#0f766e;font-size:12px;padding:3px 9px;border-radius:999px;margin:0 6px 6px 0">' +
          esc(labelFn(it.key)) +
          ' <strong>' +
          it.count +
          '</strong></span>'
      )
      .join('');
  };

  const recentRows = stats.recent.length
    ? stats.recent
        .map((e) => {
          const pageUrl = e.page ? WA.SITE_ORIGIN + e.page : WA.SITE_ORIGIN + '/';
          return (
            '<tr>' +
            '<td style="padding:8px 10px;border-bottom:1px solid #e2e8f0;white-space:nowrap;color:#475569;font-size:12px">' +
            esc(beijingTime(e.ts).slice(5)) +
            '</td>' +
            '<td style="padding:8px 10px;border-bottom:1px solid #e2e8f0;font-weight:600;color:#0f172a">' +
            esc(e.topic) +
            '</td>' +
            '<td style="padding:8px 10px;border-bottom:1px solid #e2e8f0;color:#475569;white-space:nowrap">' +
            esc(buttonLabel(e.btn)) +
            '</td>' +
            '<td style="padding:8px 10px;border-bottom:1px solid #e2e8f0;word-break:break-all"><a href="' +
            esc(pageUrl) +
            '" target="_blank" rel="noopener" style="color:#0d9488;text-decoration:none">' +
            esc(e.page || '/') +
            '</a> <span style="color:#94a3b8">(' +
            esc(pageTypeLabel(e.pageType)) +
            ')</span></td>' +
            '<td style="padding:8px 10px;border-bottom:1px solid #e2e8f0;color:#475569;white-space:nowrap">' +
            esc(e.country || '—') +
            '</td>' +
            '<td style="padding:8px 10px;border-bottom:1px solid #e2e8f0;white-space:nowrap">' +
            (e.emailed ? '<span style="color:#0d9488;font-weight:600">已发</span>' : '<span style="color:#94a3b8">—</span>') +
            '</td>' +
            '</tr>'
          );
        })
        .join('')
    : '<tr><td colspan="6" style="padding:24px;text-align:center;color:#94a3b8">还没有 WhatsApp 点击记录</td></tr>';

  const statCard = (label, value, accent) =>
    '<div style="flex:1;min-width:130px;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;padding:14px 16px">' +
    '<div style="font-size:12px;color:#64748b">' +
    esc(label) +
    '</div>' +
    '<div style="font-size:26px;font-weight:700;color:' +
    (accent || '#0f172a') +
    ';margin-top:4px;line-height:1.1">' +
    esc(value) +
    '</div>' +
    '</div>';

  const card = (title, body, extraStyle) =>
    '<section style="background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;padding:18px 20px;margin-top:16px;' +
    (extraStyle || '') +
    '">' +
    '<h2 style="font-size:15px;margin:0 0 12px;color:#0f172a">' +
    esc(title) +
    '</h2>' +
    body +
    '</section>';

  return (
    '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<meta name="robots" content="noindex,nofollow">' +
    '<meta http-equiv="refresh" content="60">' +
    '<title>WhatsApp 点击统计 · Minglu Lighting</title>' +
    '</head><body style="margin:0;background:#f1f5f9;font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',\'PingFang SC\',\'Microsoft YaHei\',Arial,sans-serif;color:#0f172a">' +
    '<div style="max-width:1080px;margin:0 auto;padding:24px 16px 48px">' +
    '<div style="display:flex;align-items:flex-end;justify-content:space-between;gap:12px;flex-wrap:wrap">' +
    '<div><div style="font-size:12px;letter-spacing:1.5px;color:#0d9488;font-weight:700">MINGLU LIGHTING</div>' +
    '<h1 style="font-size:24px;margin:4px 0 0">WhatsApp 点击统计</h1></div>' +
    '<div style="font-size:12px;color:#64748b">更新于 ' +
    esc(beijingTime(stats.generatedAt)) +
    '（北京时间）· 每 60 秒自动刷新</div>' +
    '</div>' +
    '<div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:18px">' +
    statCard('总点击', stats.total, '#0d9488') +
    statCard('近 24 小时', stats.last24h) +
    statCard('近 7 天', stats.last7d) +
    statCard('近 30 天', stats.last30d) +
    statCard('已发邮件', stats.emailed, '#f59e0b') +
    '</div>' +
    card('近 14 天趋势', '<div style="display:flex;align-items:flex-end;gap:4px;height:110px;padding-top:6px">' + dailyBars + '</div>') +
    '<div style="display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start">' +
    '<div style="flex:1;min-width:300px">' +
    card('意向产品 Top 15', barList(stats.topProducts, maxProduct, (k) => k)) +
    card('按钮位置分布', pillList(stats.byButton, (k) => buttonLabel(k))) +
    '</div>' +
    '<div style="flex:1;min-width:300px">' +
    card('来源页面 Top 15', barList(stats.topPages, maxPage, (k) => k)) +
    card('页面类型', pillList(stats.byType, (k) => pageTypeLabel(k))) +
    card('访客国家/地区', pillList(stats.byCountry, (k) => k || '未知')) +
    '</div>' +
    '</div>' +
    card(
      '最近 60 条点击明细',
      '<div style="overflow-x:auto"><table cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse;font-size:13px">' +
        '<thead><tr style="text-align:left;color:#64748b;font-size:12px">' +
        '<th style="padding:6px 10px;border-bottom:2px solid #e2e8f0">时间</th>' +
        '<th style="padding:6px 10px;border-bottom:2px solid #e2e8f0">意向产品</th>' +
        '<th style="padding:6px 10px;border-bottom:2px solid #e2e8f0">按钮</th>' +
        '<th style="padding:6px 10px;border-bottom:2px solid #e2e8f0">来源页面</th>' +
        '<th style="padding:6px 10px;border-bottom:2px solid #e2e8f0">国家</th>' +
        '<th style="padding:6px 10px;border-bottom:2px solid #e2e8f0">邮件</th>' +
        '</tr></thead><tbody>' +
        recentRows +
        '</tbody></table></div>'
    ) +
    '<p style="font-size:12px;color:#94a3b8;margin-top:14px">同一访客 15 分钟内重复点击同一按钮/产品只记录一次并只发一封邮件；事件保留 180 天。</p>' +
    '</div></body></html>'
  );
}

async function handleWaStats(request, env, url) {
  const expected = (env && env.WA_STATS_KEY) || '';
  const supplied = url.searchParams.get('key') || '';
  const deny = () =>
    new Response('403 Forbidden', {
      status: 403,
      headers: {
        'Content-Type': 'text/plain; charset=utf-8',
        'Cache-Control': 'no-store',
        'X-Robots-Tag': 'noindex, nofollow',
      },
    });
  if (!expected || !timingSafeEqual(supplied, expected)) return deny();

  const events = await loadWaEvents(env);
  const stats = summarizeWaEvents(events, Date.now());
  if ((url.searchParams.get('format') || '').toLowerCase() === 'json') {
    return new Response(JSON.stringify(stats), {
      status: 200,
      headers: {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': 'no-store',
        'X-Robots-Tag': 'noindex, nofollow',
      },
    });
  }
  return new Response(renderWaStatsHtml(stats), {
    status: 200,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Robots-Tag': 'noindex, nofollow',
    },
  });
}

/* ========================= Worker entry ========================= */

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    // 0. Internal JSON APIs (never cached, never indexed)
    if (url.pathname === WA.CLICK_PATH) {
      if (request.method !== 'POST') {
        return new Response('Method Not Allowed', {
          status: 405,
          headers: { Allow: 'POST', 'Cache-Control': 'no-store' },
        });
      }
      return handleWaClick(request, env);
    }
    if (url.pathname === WA.STATS_PATH) {
      if (request.method !== 'GET') {
        return new Response('Method Not Allowed', {
          status: 405,
          headers: { Allow: 'GET', 'Cache-Control': 'no-store' },
        });
      }
      return handleWaStats(request, env, url);
    }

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
