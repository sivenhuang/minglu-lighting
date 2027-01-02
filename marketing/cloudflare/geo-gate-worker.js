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
 *   GET  /api/wa-weekly?key=<WA_STATS_KEY>[&range=last|this][&format=html][&send=1]
 *                        -> 周报预览（JSON / 邮件 HTML）；send=1 立即发送
 *   Cron Trigger: 推荐 "0 1 * * *" (UTC，每天 09:00 北京时间)，scheduled() 仅在周一发送上周周报到 WA_TO
 *
 * Worker variables / secrets / bindings:
 *   MLPASS_TOKEN   Secret (required for whitelist), 32+ char hex
 *   WHITELIST_IPS  Optional plain var, comma separated, e.g. "1.2.3.4,5.6.7.8"
 *   WA_STATS_KEY   Secret, 统计页访问 key（未设置则统计页完全关闭）
 *   WA_TO          Optional plain var, 收件邮箱，默认 hwei_344370758@163.com
 *   WA_FROM        Optional plain var, 发件地址，默认 wa-alerts@minglulighting.com
 *   WA_WEEKLY_SKIP_EMPTY  Optional plain var, "1" 时上周 0 点击不发送周报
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
  WEEKLY_PATH: '/api/wa-weekly',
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

/* ========================= Weekly report ========================= */

const BJ_OFFSET_MS = 8 * 3600000;
const DAY_MS = 86400000;
const WEEKDAY_CN = ['日', '一', '二', '三', '四', '五', '六'];

// 以北京时间周一 00:00 为周界。mode='last' 返回上一整周；mode='this' 返回本周至今（预览/测试用）。
function weeklyRanges(now, mode) {
  const bj = new Date(now + BJ_OFFSET_MS);
  const midnightBjAsUtc = Date.UTC(bj.getUTCFullYear(), bj.getUTCMonth(), bj.getUTCDate());
  const daysSinceMonday = (bj.getUTCDay() + 6) % 7;
  const weekStart = midnightBjAsUtc - daysSinceMonday * DAY_MS - BJ_OFFSET_MS; // 本周一 00:00 北京时间 的 UTC 毫秒
  if (mode === 'this') {
    return { start: weekStart, end: now + 1, prevStart: weekStart - 7 * DAY_MS, prevEnd: weekStart, preview: true };
  }
  return {
    start: weekStart - 7 * DAY_MS,
    end: weekStart,
    prevStart: weekStart - 14 * DAY_MS,
    prevEnd: weekStart - 7 * DAY_MS,
    preview: false,
  };
}

function aggregateWeekly(events, start, end) {
  const inRange = [];
  const byTopic = {};
  const byPage = {};
  const byBtn = {};
  const byType = {};
  const byCountry = {};
  let emailed = 0;

  for (const e of events) {
    if (e.ts < start || e.ts >= end) continue;
    inRange.push(e);
    if (e.em) emailed++;
    if (e.tp) byTopic[e.tp] = (byTopic[e.tp] || 0) + 1;
    if (e.pg) byPage[e.pg] = (byPage[e.pg] || 0) + 1;
    if (e.bt) byBtn[e.bt] = (byBtn[e.bt] || 0) + 1;
    const ty = e.ty || 'other';
    byType[ty] = (byType[ty] || 0) + 1;
    if (e.cy) byCountry[e.cy] = (byCountry[e.cy] || 0) + 1;
  }

  const top = (obj, n) =>
    Object.entries(obj)
      .sort((a, b) => b[1] - a[1])
      .slice(0, n)
      .map(([key, count]) => ({ key, count }));

  return {
    total: inRange.length,
    emailed,
    events: inRange,
    topProducts: top(byTopic, 10),
    topPages: top(byPage, 10),
    byButton: top(byBtn, 10),
    byType: top(byType, 10),
    byCountry: top(byCountry, 10),
    productCount: Object.keys(byTopic).length,
    pageCount: Object.keys(byPage).length,
    countryCount: Object.keys(byCountry).length,
  };
}

function buildWeeklyReport(events, now, mode) {
  const ranges = weeklyRanges(now, mode);
  const cur = aggregateWeekly(events, ranges.start, ranges.end);
  const prev = aggregateWeekly(events, ranges.prevStart, ranges.prevEnd);

  const daily = [];
  for (let t = ranges.start; t < ranges.end && daily.length < 7; t += DAY_MS) {
    const dt = new Date(t + BJ_OFFSET_MS);
    daily.push({
      date: dt.toISOString().slice(0, 10),
      weekday: '周' + WEEKDAY_CN[dt.getUTCDay()],
      count: cur.events.filter((e) => e.ts >= t && e.ts < t + DAY_MS).length,
    });
  }

  const firstDate = daily.length ? daily[0].date : beijingTime(ranges.start).slice(0, 10);
  const lastDate = daily.length ? daily[daily.length - 1].date : beijingTime(ranges.end - 1).slice(0, 10);

  let deltaText;
  if (prev.total === 0) deltaText = cur.total > 0 ? '前一周 0 次，本周新增' : '与前一周持平';
  else {
    const pct = Math.round(((cur.total - prev.total) / prev.total) * 100);
    deltaText = pct === 0 ? '与前一周持平' : '较前一周 ' + (pct > 0 ? '+' : '') + pct + '%';
  }

  return {
    preview: ranges.preview,
    generatedAt: now,
    rangeStart: ranges.start,
    rangeEnd: ranges.end,
    rangeLabel: firstDate + ' ~ ' + lastDate,
    rangeShort: firstDate.slice(5) + '~' + lastDate.slice(5),
    total: cur.total,
    prevTotal: prev.total,
    emailed: cur.emailed,
    deltaText,
    productCount: cur.productCount,
    pageCount: cur.pageCount,
    countryCount: cur.countryCount,
    daily,
    topProducts: cur.topProducts,
    topPages: cur.topPages,
    byButton: cur.byButton,
    byType: cur.byType,
    byCountry: cur.byCountry,
  };
}

function formatWeeklyEmail(report, env) {
  const esc = escapeHtml;
  const empty = report.total === 0;
  const topTopic = report.topProducts.length ? report.topProducts[0].key : '';
  let topicShort = topTopic;
  if (topicShort.length > 40) {
    const cut = topicShort.slice(0, 40);
    const sp = cut.lastIndexOf(' ');
    topicShort = (sp > 20 ? cut.slice(0, sp) : cut).trim() + '…';
  }
  const subject =
    'WhatsApp 周报 · ' +
    report.rangeShort +
    ' · ' +
    (empty ? '0 次点击' : report.total + ' 次点击' + (topicShort ? ' · ' + topicShort : ''));

  const statsKey = (env && env.WA_STATS_KEY) || '';
  const statsUrl = WA.SITE_ORIGIN + WA.STATS_PATH + (statsKey ? '?key=' + encodeURIComponent(statsKey) : '');
  const ctaLabel = statsKey ? '打开实时统计页' : '打开官网';

  // ---------- plain text ----------
  const lines = [
    'WhatsApp 点击周报 · Minglu Lighting',
    '统计周期：' + report.rangeLabel + '（北京时间，周一至周日）' + (report.preview ? ' · 本周至今预览' : ''),
    '',
    '总点击：' + report.total + '（' + report.deltaText + '，前一周 ' + report.prevTotal + ' 次）',
    '已发提醒邮件：' + report.emailed + ' 封（同一访客 15 分钟内重复点击只计一次）',
    '涉及产品：' + report.productCount + ' 个 · 来源页面：' + report.pageCount + ' 个 · 国家/地区：' + report.countryCount + ' 个',
  ];
  if (empty) {
    lines.push('', '统计周期内没有 WhatsApp 点击记录。');
  } else {
    lines.push('', '每日点击：');
    for (const d of report.daily) lines.push('  ' + d.date + ' ' + d.weekday + '：' + d.count);
    lines.push('', '意向产品 Top ' + Math.min(5, report.topProducts.length) + '：');
    report.topProducts.slice(0, 5).forEach((p, i) => lines.push('  ' + (i + 1) + '. ' + p.key + ' — ' + p.count));
    lines.push('', '来源页面 Top ' + Math.min(5, report.topPages.length) + '：');
    report.topPages.slice(0, 5).forEach((p, i) => lines.push('  ' + (i + 1) + '. ' + p.key + ' — ' + p.count));
    lines.push(
      '',
      '按钮位置：' + report.byButton.map((x) => buttonLabel(x.key) + ' ' + x.count).join('、'),
      '页面类型：' + report.byType.map((x) => pageTypeLabel(x.key) + ' ' + x.count).join('、'),
      '国家/地区：' + report.byCountry.map((x) => (x.key || '未知') + ' ' + x.count).join('、')
    );
  }
  lines.push('', ctaLabel + '：' + statsUrl);
  const text = lines.join('\n');

  // ---------- html ----------
  const kpi = (label, value, color, sub) =>
    '<td width="50%" valign="top" style="padding:5px">' +
    '<div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px 14px">' +
    '<div style="font-size:12px;color:#64748b">' + esc(label) + '</div>' +
    '<div style="font-size:24px;font-weight:700;color:' + color + ';line-height:1.15;margin-top:2px">' + esc(String(value)) + '</div>' +
    '<div style="font-size:11px;color:#94a3b8;margin-top:3px">' + esc(sub || '') + '</div>' +
    '</div></td>';

  const kpiHtml =
    '<div style="padding:14px 19px 0">' +
    '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">' +
    '<tr>' +
    kpi('总点击', report.total, '#0d9488', report.deltaText) +
    kpi('已发提醒邮件', report.emailed, '#f59e0b', '去重后新意向') +
    '</tr><tr>' +
    kpi('涉及产品', report.productCount, '#0f172a', '来自 ' + report.pageCount + ' 个来源页面') +
    kpi('覆盖国家/地区', report.countryCount, '#0f172a', '上周共 ' + report.prevTotal + ' 次点击') +
    '</tr></table></div>';

  let dailyHtml = '';
  if (!empty) {
    const maxDaily = Math.max(1, ...report.daily.map((d) => d.count));
    let countRow = '';
    let barRow = '';
    let labelRow = '';
    for (const d of report.daily) {
      const h = d.count ? Math.max(4, Math.round((d.count / maxDaily) * 40)) : 2;
      countRow += '<td align="center" style="font-size:11px;color:#64748b;padding-bottom:4px">' + (d.count || '') + '</td>';
      barRow +=
        '<td align="center" valign="bottom" height="44" style="height:44px;padding:0 8px">' +
        '<div style="height:' + h + 'px;background:' + (d.count ? '#0d9488' : '#e2e8f0') + ';border-radius:3px 3px 0 0;font-size:1px;line-height:1px">&nbsp;</div>' +
        '</td>';
      labelRow +=
        '<td align="center" style="font-size:10px;color:#94a3b8;padding-top:5px;line-height:1.45">' +
        esc(d.weekday) + '<br>' + esc(d.date.slice(5)) +
        '</td>';
    }
    dailyHtml =
      '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;table-layout:fixed">' +
      '<tr>' + countRow + '</tr><tr>' + barRow + '</tr><tr>' + labelRow + '</tr></table>';
  }

  const listHtml = (items, max, labelFn, linkFn) => {
    if (!items.length) return '<div style="font-size:13px;color:#94a3b8;padding:2px 0">暂无数据</div>';
    return (
      '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse">' +
      items
        .map((it) => {
          const pct = Math.max(4, Math.round((it.count / max) * 100));
          const label = esc(labelFn(it.key));
          const labelHtml = linkFn
            ? '<a href="' + esc(linkFn(it.key)) + '" style="color:#0f172a;text-decoration:none">' + label + '</a>'
            : label;
          return (
            '<tr>' +
            '<td style="padding:7px 0 3px;font-size:13px;color:#0f172a;font-weight:600;line-height:1.4;word-break:break-word">' + labelHtml + '</td>' +
            '<td align="right" valign="top" style="padding:7px 0 3px;font-size:13px;font-weight:700;color:#0d9488;white-space:nowrap;width:40px">' + it.count + '</td>' +
            '</tr>' +
            '<tr><td colspan="2" style="padding:0 0 6px">' +
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;table-layout:fixed"><tr>' +
            '<td width="' + pct + '%" style="background:#0d9488;height:4px;font-size:1px;line-height:1px">&nbsp;</td>' +
            '<td style="background:#e2e8f0;height:4px;font-size:1px;line-height:1px">&nbsp;</td>' +
            '</tr></table></td></tr>'
          );
        })
        .join('') +
      '</table>'
    );
  };

  const pills = (items, labelFn) => {
    if (!items.length) return '<span style="color:#94a3b8;font-size:12px">暂无数据</span>';
    return items
      .map(
        (it) =>
          '<span style="display:inline-block;background:#f0fdfa;border:1px solid #99f6e4;color:#0f766e;font-size:12px;padding:3px 9px;border-radius:999px;margin:0 6px 6px 0">' +
          esc(labelFn(it.key)) + ' <strong>' + it.count + '</strong></span>'
      )
      .join('');
  };

  const section = (title, body) =>
    '<div style="padding:16px 24px 0">' +
    '<div style="font-size:13px;font-weight:700;color:#0f172a;margin-bottom:8px">' + esc(title) + '</div>' +
    body +
    '</div>';

  const bodyHtml = empty
    ? '<div style="padding:18px 24px 0"><div style="background:#f8fafc;border:1px dashed #cbd5e1;border-radius:10px;padding:18px 16px;text-align:center;font-size:13px;color:#64748b;line-height:1.7">' +
      '统计周期内没有 WhatsApp 点击记录。<br>可以在官网页面点击几次 WhatsApp 按钮试一下，下一次周报会显示在这里。</div></div>'
    : kpiHtml +
      section('每日点击', dailyHtml) +
      section(
        '意向产品 Top ' + Math.min(8, report.topProducts.length),
        listHtml(report.topProducts.slice(0, 8), Math.max(1, report.topProducts[0].count), (k) => k)
      ) +
      section(
        '来源页面 Top ' + Math.min(8, report.topPages.length),
        listHtml(report.topPages.slice(0, 8), Math.max(1, report.topPages[0].count), (k) => k, (k) => WA.SITE_ORIGIN + k)
      ) +
      section('按钮位置', pills(report.byButton, (k) => buttonLabel(k))) +
      section('页面类型', pills(report.byType, (k) => pageTypeLabel(k))) +
      section('访客国家/地区', pills(report.byCountry, (k) => k || '未知'));

  const html =
    '<!doctype html><html><body style="margin:0;padding:0;background:#f1f5f9">' +
    '<div style="max-width:600px;margin:0 auto;padding:24px 12px">' +
    '<div style="background:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #e2e8f0;font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',\'PingFang SC\',\'Microsoft YaHei\',Arial,sans-serif">' +
    '<div style="background:#0d9488;padding:18px 24px;color:#ffffff">' +
    '<div style="font-size:12px;letter-spacing:1px;opacity:.85">MINGLU LIGHTING · 每周汇总</div>' +
    '<div style="font-size:20px;font-weight:700;margin-top:6px">WhatsApp 点击周报</div>' +
    '<div style="font-size:12px;opacity:.9;margin-top:6px">统计周期：' + esc(report.rangeLabel) + '（北京时间，周一至周日）' +
    (report.preview ? ' · 本周至今预览' : '') + '</div>' +
    '</div>' +
    bodyHtml +
    '<div style="padding:20px 24px 22px">' +
    '<a href="' + esc(statsUrl) + '" style="display:inline-block;background:#0d9488;color:#ffffff;text-decoration:none;font-size:14px;font-weight:600;padding:10px 20px;border-radius:8px">' + esc(ctaLabel) + '</a>' +
    '</div>' +
    '</div>' +
    '<div style="text-align:center;color:#94a3b8;font-size:12px;line-height:1.7;padding:14px 0 0">每周一 09:00（北京时间）自动发送 · 数据来自官网 WhatsApp 按钮点击<br>统计页链接含访问 key，请勿转发 · minglulighting.com</div>' +
    '</div></body></html>';

  return { subject, text, html };
}

async function sendWeeklyEmail(env, report) {
  if (!env || !env.EMAIL || typeof env.EMAIL.send !== 'function') {
    return { sent: false, error: 'EMAIL binding missing' };
  }
  const to = ((env.WA_TO || WA.TO_DEFAULT) || '').trim();
  const from = ((env.WA_FROM || WA.FROM_DEFAULT) || '').trim();
  const mail = formatWeeklyEmail(report, env);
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

async function handleWeeklyCron(env, scheduledTime) {
  const now = Number(scheduledTime) || Date.now();

  // 只在「北京时间周一」发周报。建议 Cron 配成每天 01:00 UTC（0 1 * * *）：
  // 每天触发一次，非周一直接跳过，避免不同后台对 day-of-week 的展示/解释差异。
  const bj = new Date(now + BJ_OFFSET_MS);
  if (bj.getUTCDay() !== 1) {
    return { sent: false, skipped: 'not-monday', total: 0 };
  }

  const events = await loadWaEvents(env);
  const report = buildWeeklyReport(events, now, 'last');

  // 同一周的周报只发一次（防重试/重复触发），只在发送成功后落标记
  const markerKey = 'wk:' + report.rangeStart;
  if (env && env.WA_KV) {
    try {
      if (await env.WA_KV.get(markerKey)) {
        return { sent: false, skipped: 'already-sent', total: report.total, range: report.rangeLabel };
      }
    } catch (e) {
      // KV 读取失败不阻断发送
    }
  }

  if (report.total === 0 && String((env && env.WA_WEEKLY_SKIP_EMPTY) || '') === '1') {
    return { sent: false, skipped: 'empty', total: 0, range: report.rangeLabel };
  }
  const mail = await sendWeeklyEmail(env, report);
  if (mail.sent && env && env.WA_KV) {
    try {
      await env.WA_KV.put(markerKey, String(now), { expirationTtl: 9 * 86400 });
    } catch (e) {
      // 标记写入失败不影响已发出的邮件
    }
  }
  return { sent: mail.sent, error: mail.error || null, total: report.total, range: report.rangeLabel };
}

async function handleWeeklyApi(request, env, url) {
  const expected = (env && env.WA_STATS_KEY) || '';
  const supplied = url.searchParams.get('key') || '';
  if (!expected || !timingSafeEqual(supplied, expected)) {
    return new Response('403 Forbidden', {
      status: 403,
      headers: {
        'Content-Type': 'text/plain; charset=utf-8',
        'Cache-Control': 'no-store',
        'X-Robots-Tag': 'noindex, nofollow',
      },
    });
  }
  const mode = (url.searchParams.get('range') || 'last').toLowerCase() === 'this' ? 'this' : 'last';
  const events = await loadWaEvents(env);
  const report = buildWeeklyReport(events, Date.now(), mode);
  const mail = formatWeeklyEmail(report, env);

  if (url.searchParams.get('send') === '1') {
    const res = await sendWeeklyEmail(env, report);
    return jsonResponse({
      ok: res.sent,
      sent: res.sent,
      error: res.error || null,
      subject: mail.subject,
      range: report.rangeLabel,
      rangeKind: mode,
      total: report.total,
    });
  }
  if ((url.searchParams.get('format') || '').toLowerCase() === 'html') {
    return new Response(mail.html, {
      status: 200,
      headers: {
        'Content-Type': 'text/html; charset=utf-8',
        'Cache-Control': 'no-store',
        'X-Robots-Tag': 'noindex, nofollow',
      },
    });
  }
  return jsonResponse({ subject: mail.subject, text: mail.text, report });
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
    if (url.pathname === WA.WEEKLY_PATH) {
      if (request.method !== 'GET') {
        return new Response('Method Not Allowed', {
          status: 405,
          headers: { Allow: 'GET', 'Cache-Control': 'no-store' },
        });
      }
      return handleWeeklyApi(request, env, url);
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

  // Cron Trigger: 建议 0 1 * * * (UTC，每天 09:00 北京时间)，函数内只在周一发送上周周报；
  // 也兼容 0 1 * * 1（每周一 01:00 UTC = 北京周一 09:00）
  async scheduled(event, env, ctx) {
    const job = handleWeeklyCron(env, event && event.scheduledTime).catch(() => ({
      sent: false,
      error: 'weekly cron failed',
    }));
    if (ctx && typeof ctx.waitUntil === 'function') ctx.waitUntil(job);
    return job;
  },
};
