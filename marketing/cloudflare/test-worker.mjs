/**
 * Unit tests for marketing/cloudflare/geo-gate-worker.js
 * Run: node marketing/cloudflare/test-worker.mjs
 *
 * Covers: geo gate (block / whitelist / activation / pass-through),
 * WhatsApp click API (record, email, dedupe, geo drop, bad input),
 * stats API (auth, json, html), and failure tolerance (no KV / no EMAIL).
 */
import worker from './geo-gate-worker.js';

const TOKEN = 'a'.repeat(32);
const STATS_KEY = 'stats-key-for-test-123';

class MockKV {
  constructor() {
    this.map = new Map();
    this.meta = new Map();
  }
  async get(k) {
    const raw = this.map.get(k);
    if (raw === undefined) return null;
    const o = JSON.parse(raw);
    if (o.exp && o.exp <= Date.now()) {
      this.map.delete(k);
      return null;
    }
    return o.val;
  }
  async put(k, v, opts = {}) {
    const exp = opts.expirationTtl ? Date.now() + opts.expirationTtl * 1000 : 0;
    this.map.set(k, JSON.stringify({ val: String(v), exp }));
    this.meta.set(k, opts.metadata || null);
  }
  async list({ prefix = '', cursor, limit = 1000 } = {}) {
    const keys = [...this.map.keys()].filter((k) => k.startsWith(prefix)).sort();
    const start = cursor ? Number(cursor) : 0;
    const slice = keys.slice(start, start + limit);
    const complete = start + slice.length >= keys.length;
    const res = {
      keys: slice.map((name) => ({ name, metadata: this.meta.get(name) || undefined })),
      list_complete: complete,
    };
    if (!complete) res.cursor = String(start + slice.length);
    return res;
  }
}

class MockEmail {
  constructor() {
    this.sent = [];
    this.fail = false;
  }
  async send(msg) {
    if (this.fail) throw new Error('email sending failed');
    this.sent.push(msg);
  }
}

function makeEnv(overrides = {}) {
  return {
    MLPASS_TOKEN: TOKEN,
    WA_STATS_KEY: STATS_KEY,
    WA_KV: new MockKV(),
    EMAIL: new MockEmail(),
    ...overrides,
  };
}

function req(url, { method = 'GET', headers = {}, cf = {}, body, cfCountry = 'US' } = {}) {
  const r = new Request(url, { method, headers, body });
  Object.defineProperty(r, 'cf', {
    value: { country: cfCountry, city: 'Los Angeles', region: 'California', ...cf },
  });
  return r;
}

let originCalls = 0;
globalThis.fetch = async (url) => {
  // placeholder fetch (/soon.html) inside the worker is not an origin pass-through
  if (!String(url).includes('soon.html')) originCalls++;
  return new Response('ORIGIN', { status: 200, headers: { 'Content-Type': 'text/html' } });
};

const results = [];
function check(name, cond, extra = '') {
  results.push({ name, ok: !!cond, extra });
  console.log((cond ? 'PASS' : 'FAIL') + '  ' + name + (cond ? '' : '  ' + extra));
}

const HTML_HEADERS = { Accept: 'text/html,application/xhtml+xml', 'Accept-Language': 'en-US,en;q=0.9' };

function waPayload(over = {}) {
  return JSON.stringify({
    v: 1,
    page: '/category/led-high-bay-light.html',
    pageType: 'category',
    pageTitle: 'LED High Bay Light | Minglu Lighting',
    topic: 'UFO LED high bay light',
    btn: 'card',
    btnText: 'WhatsApp · 24h reply',
    ref: 'https://www.google.com/',
    utm: 'source=google, medium=cpc',
    lang: 'en-US',
    dev: 'desktop',
    sid: 'abc123def456',
    ...over,
  });
}

function clickReq(body, opts = {}) {
  return req('https://minglulighting.com/api/wa-click', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
      'Accept-Language': 'en-US,en;q=0.9',
      'CF-Connecting-IP': '203.0.113.10',
      ...(opts.headers || {}),
    },
    body,
    cfCountry: opts.country || 'US',
  });
}

/* ---------- 1. Geo gate ---------- */

{
  originCalls = 0;
  const env = makeEnv();
  const r = await worker.fetch(
    req('https://minglulighting.com/index.html', { headers: HTML_HEADERS, cfCountry: 'CN' }),
    env
  );
  const text = await r.text();
  check('CN HTML -> placeholder 200', r.status === 200 && text.includes('under construction'));
  check('CN placeholder no-store + noindex',
    (r.headers.get('Cache-Control') || '').includes('no-store') &&
    (r.headers.get('X-Robots-Tag') || '').includes('noindex'));
  check('CN placeholder does not hit origin', originCalls === 0);
}

{
  originCalls = 0;
  const r = await worker.fetch(
    req('https://minglulighting.com/assets/images/logo.webp', { headers: { Accept: 'image/avif,image/webp,*/*' }, cfCountry: 'CN' }),
    makeEnv()
  );
  check('CN asset -> 403', r.status === 403 && originCalls === 0);
}

{
  originCalls = 0;
  const r = await worker.fetch(
    req('https://minglulighting.com/index.html', { headers: HTML_HEADERS, cfCountry: 'US' }),
    makeEnv()
  );
  check('US HTML -> origin pass-through', r.status === 200 && originCalls === 1);
}

{
  originCalls = 0;
  const r = await worker.fetch(
    req('https://minglulighting.com/category/led-high-bay-light.html', {
      headers: { ...HTML_HEADERS, Cookie: 'mlpass=' + TOKEN },
      cfCountry: 'CN',
    }),
    makeEnv()
  );
  check('CN with valid cookie -> pass-through', originCalls === 1);
}

{
  originCalls = 0;
  const r = await worker.fetch(
    req('https://minglulighting.com/?mlpass=' + TOKEN, { headers: HTML_HEADERS, cfCountry: 'CN' }),
    makeEnv()
  );
  check('activation link -> 302 without token', r.status === 302 && r.headers.get('Location') === '/');
  check('activation sets HttpOnly cookie', (r.headers.get('Set-Cookie') || '').includes('mlpass=' + TOKEN));
}

{
  const r = await worker.fetch(
    req('https://minglulighting.com/index.html', { headers: { ...HTML_HEADERS, 'Accept-Language': 'zh-CN,zh;q=0.9' }, cfCountry: 'US' }),
    makeEnv()
  );
  const t = await r.text();
  check('zh-CN language outside exempt countries -> placeholder', t.includes('under construction'));
}

{
  const r = await worker.fetch(
    req('https://minglulighting.com/index.html', { headers: { ...HTML_HEADERS, 'Accept-Language': 'zh-CN,zh;q=0.9' }, cfCountry: 'HK' }),
    makeEnv()
  );
  const t = await r.text();
  check('HK zh-CN exempt -> pass-through', t === 'ORIGIN');
}

/* ---------- 2. WhatsApp click API ---------- */

{
  const env = makeEnv();
  const r = await worker.fetch(clickReq(waPayload()), env);
  const body = await r.json();
  check('click -> 200 ok emailed', r.status === 200 && body.ok && body.emailed === true && body.deduped === false);

  const mail = env.EMAIL.sent[0];
  check('email sent to confirmed address', mail && mail.to === 'hwei_344370758@163.com');
  check('email from default sender', mail && mail.from === 'wa-alerts@minglulighting.com');
  check('email subject carries topic + button', mail && mail.subject.includes('UFO LED high bay light') && mail.subject.includes('产品卡片按钮'));
  check('email html carries page + topic + country', mail && mail.html.includes('/category/led-high-bay-light.html') && mail.html.includes('UFO LED high bay light') && mail.html.includes('US'));
  check('email text carries referrer + utm', mail && mail.text.includes('google.com') && mail.text.includes('source=google'));

  const evKey = [...env.WA_KV.map.keys()].find((k) => k.startsWith('ev:'));
  const evVal = JSON.parse(await env.WA_KV.get(evKey));
  check('KV event stored with full record', evKey && evVal.topic === 'UFO LED high bay light' && evVal.country === 'US' && evVal.pageType === 'category');
  check('KV event metadata avoids raw IP', !JSON.stringify(env.WA_KV.meta.get(evKey)).includes('203.0.113.10'));

  // duplicate click, same visitor + same button + same topic
  const r2 = await worker.fetch(clickReq(waPayload()), env);
  const b2 = await r2.json();
  check('repeat click within window -> deduped, no extra email', b2.deduped === true && env.EMAIL.sent.length === 1);

  // same product, different button -> new email
  const r3 = await worker.fetch(clickReq(waPayload({ btn: 'product_cta', page: '/product/p145.html', pageType: 'product' })), env);
  const b3 = await r3.json();
  check('same topic different button -> new email', b3.deduped === false && env.EMAIL.sent.length === 2);

  // different product, same button -> new email
  const r4 = await worker.fetch(clickReq(waPayload({ topic: 'LED Flood Light' })), env);
  const b4 = await r4.json();
  check('different topic same button -> new email', b4.deduped === false && env.EMAIL.sent.length === 3);
}

{
  const env = makeEnv();
  const r = await worker.fetch(
    clickReq(waPayload(), { country: 'CN', headers: { 'Accept-Language': 'en-US' } }),
    env
  );
  check('CN click dropped (204, no email, no event)',
    r.status === 204 && env.EMAIL.sent.length === 0 && env.WA_KV.map.size === 0);
}

{
  const env = makeEnv();
  const r = await worker.fetch(clickReq('{not json'), env);
  check('bad json -> 400', r.status === 400 && env.EMAIL.sent.length === 0);

  const r2 = await worker.fetch(
    req('https://minglulighting.com/api/wa-click', { method: 'GET' }),
    env
  );
  check('GET on click endpoint -> 405', r2.status === 405);
}

{
  const env = makeEnv();
  const payload = waPayload({ topic: '<script>alert(1)</script> & "quote"', page: 'product/p145.html' });
  await worker.fetch(clickReq(payload), env);
  const mail = env.EMAIL.sent[0];
  check('email html escapes user-controlled fields', mail && !mail.html.includes('<script>alert(1)</script>') && mail.html.includes('&lt;script&gt;'));
  const evKey = [...env.WA_KV.map.keys()].find((k) => k.startsWith('ev:'));
  const evVal = JSON.parse(await env.WA_KV.get(evKey));
  check('page path is normalised to leading slash', evVal.page === '/product/p145.html');
}

/* ---------- 3. Failure tolerance ---------- */

{
  const envNoEmail = makeEnv({ EMAIL: undefined });
  const r = await worker.fetch(clickReq(waPayload()), envNoEmail);
  const b = await r.json();
  const evKey = [...envNoEmail.WA_KV.map.keys()].find((k) => k.startsWith('ev:'));
  const evVal = JSON.parse(await envNoEmail.WA_KV.get(evKey));
  check('missing EMAIL binding -> still 200, event stored with emailed=false',
    r.status === 200 && b.ok && b.emailed === false && evVal.emailed === false);
}

{
  const envFail = makeEnv();
  envFail.EMAIL.fail = true;
  const r = await worker.fetch(clickReq(waPayload()), envFail);
  const b = await r.json();
  check('email send failure -> still 200, recorded', r.status === 200 && b.ok && b.emailed === false);
}

{
  const envNoKv = makeEnv({ WA_KV: undefined });
  const r = await worker.fetch(clickReq(waPayload()), envNoKv);
  const b = await r.json();
  check('missing WA_KV -> email still sent, no crash', r.status === 200 && b.ok && b.emailed === true && envNoKv.EMAIL.sent.length === 1);
}

/* ---------- 4. Stats API ---------- */

{
  const env = makeEnv();
  await worker.fetch(clickReq(waPayload()), env);
  await worker.fetch(clickReq(waPayload({ topic: 'LED Flood Light', btn: 'product_cta', page: '/product/p114.html', pageType: 'product' })), env);
  await worker.fetch(clickReq(waPayload({ topic: 'UFO LED high bay light', btn: 'float', page: '/category/led-high-bay-light.html' })), env);

  const noKey = await worker.fetch(req('https://minglulighting.com/api/wa-stats'), env);
  check('stats without key -> 403', noKey.status === 403);

  const wrongKey = await worker.fetch(req('https://minglulighting.com/api/wa-stats?key=wrong'), env);
  check('stats wrong key -> 403', wrongKey.status === 403);

  const jres = await worker.fetch(req('https://minglulighting.com/api/wa-stats?key=' + STATS_KEY + '&format=json'), env);
  const stats = await jres.json();
  check('stats json totals', jres.status === 200 && stats.total === 3 && stats.last24h === 3 && stats.emailed === 3);
  check('stats json top products sorted', stats.topProducts[0].key === 'UFO LED high bay light' && stats.topProducts[0].count === 2);
  check('stats json has 14 daily buckets', Array.isArray(stats.daily) && stats.daily.length === 14);
  check('stats json recent newest first',
    stats.recent.length === 3 &&
    stats.recent.every((e, i, arr) => i === 0 || arr[i - 1].ts >= e.ts) &&
    stats.recent.every((e) => e.topic && e.btn));

  const hres = await worker.fetch(req('https://minglulighting.com/api/wa-stats?key=' + STATS_KEY), env);
  const html = await hres.text();
  check('stats html renders', hres.status === 200 && html.includes('WhatsApp 点击统计') && html.includes('UFO LED high bay light'));
  check('stats html no-store + noindex',
    (hres.headers.get('Cache-Control') || '').includes('no-store') &&
    (hres.headers.get('X-Robots-Tag') || '').includes('noindex'));

  const ctrl = makeEnv({ WA_STATS_KEY: undefined });
  const closed = await worker.fetch(req('https://minglulighting.com/api/wa-stats?key='), ctrl);
  check('stats closed when WA_STATS_KEY unset', closed.status === 403);
}

/* ---------- 5. Weekly report (cron + API) ---------- */

// Seed an event straight into KV in the same shape handleWaClick writes.
async function seedEvent(kv, ev) {
  const ts = ev.ts;
  const key = 'ev:' + String(ts).padStart(13, '0') + ':' + Math.random().toString(16).slice(2, 8).padEnd(6, '0');
  await kv.put(key, JSON.stringify({ ts }), {
    metadata: {
      ts,
      ty: ev.pageType || 'category',
      tp: ev.topic || 'UFO LED high bay light',
      bt: ev.btn || 'card',
      cy: ev.country || 'US',
      pg: ev.page || '/category/led-high-bay-light.html',
      em: ev.emailed === undefined ? 1 : ev.emailed,
    },
  });
}

// Fixed "Monday 09:00 Beijing" = 2027-01-04 01:00 UTC
const CRON_TIME = Date.UTC(2027, 0, 4, 1, 0, 0);

{
  const env = makeEnv();
  // prev week: Sun 2026-12-27 23:50 Beijing
  await seedEvent(env.WA_KV, { ts: Date.UTC(2026, 11, 27, 15, 50), topic: 'Prev week item' });
  // last week: Mon 2026-12-28 10:00 Beijing
  await seedEvent(env.WA_KV, { ts: Date.UTC(2026, 11, 28, 2, 0), topic: 'UFO LED high bay light' });
  // last week: Wed 2026-12-30 12:00 Beijing, product page CTA, DE
  await seedEvent(env.WA_KV, {
    ts: Date.UTC(2026, 11, 30, 4, 0),
    topic: 'UFO LED high bay light',
    btn: 'product_cta',
    page: '/product/p145.html',
    pageType: 'product',
    country: 'DE',
  });
  // last week: Sun 2027-01-03 23:30 Beijing (upper boundary, still last week)
  await seedEvent(env.WA_KV, {
    ts: Date.UTC(2027, 0, 3, 15, 30),
    topic: 'LED Flood Light',
    btn: 'float',
    page: '/blog/x.html',
    pageType: 'blog',
    country: 'GB',
  });
  // this week: Mon 2027-01-04 00:10 Beijing (must be excluded from last week)
  await seedEvent(env.WA_KV, { ts: Date.UTC(2027, 0, 3, 16, 10), topic: 'This week item' });

  let waited = null;
  const r = await worker.scheduled({ scheduledTime: CRON_TIME }, env, { waitUntil(p) { waited = p; } });
  const mail = env.EMAIL.sent[0];
  check('weekly cron sends exactly 1 email', env.EMAIL.sent.length === 1 && r.sent === true && r.total === 3);
  check('weekly cron registers waitUntil', waited && typeof waited.then === 'function');
  check('weekly to/from use defaults', mail && mail.to === 'hwei_344370758@163.com' && mail.from === 'wa-alerts@minglulighting.com');
  check(
    'weekly subject carries range, count and top product',
    mail && mail.subject === 'WhatsApp 周报 · 12-28~01-03 · 3 次点击 · UFO LED high bay light',
    mail && mail.subject
  );
  check(
    'weekly html carries range, wow delta, products, pages, countries',
    mail &&
      mail.html.includes('2026-12-28 ~ 2027-01-03') &&
      mail.html.includes('较前一周 +200%') &&
      mail.html.includes('UFO LED high bay light') &&
      mail.html.includes('/product/p145.html') &&
      mail.html.includes('DE') &&
      mail.html.includes('已发提醒邮件') &&
      mail.html.includes('打开实时统计页')
  );
  check(
    'weekly text lists each Beijing day with weekday',
    mail &&
      mail.text.includes('2026-12-28 周一：1') &&
      mail.text.includes('2026-12-29 周二：0') &&
      mail.text.includes('2026-12-30 周三：1') &&
      mail.text.includes('2027-01-03 周日：1') &&
      mail.text.includes('较前一周 +200%')
  );
  check(
    'weekly excludes out-of-range events (prev week & this week)',
    mail && !mail.html.includes('Prev week item') && !mail.html.includes('This week item') && !mail.text.includes('This week item')
  );
}

{
  // zero-click week: still sends a heartbeat email by default
  const env = makeEnv();
  await seedEvent(env.WA_KV, { ts: CRON_TIME - 30 * 86400000 });
  const r = await worker.scheduled({ scheduledTime: CRON_TIME }, env, { waitUntil() {} });
  const mail = env.EMAIL.sent[0];
  check(
    'weekly zero-click week sends 0-state email by default',
    r.sent === true && mail && mail.subject.includes('0 次点击') && mail.html.includes('没有 WhatsApp 点击记录') && mail.text.includes('统计周期内没有 WhatsApp 点击记录')
  );

  const envSkip = makeEnv({ WA_WEEKLY_SKIP_EMPTY: '1' });
  const r2 = await worker.scheduled({ scheduledTime: CRON_TIME }, envSkip, { waitUntil() {} });
  check('weekly zero-click week skipped with WA_WEEKLY_SKIP_EMPTY=1', r2.sent === false && r2.skipped === 'empty' && envSkip.EMAIL.sent.length === 0);
}

{
  // user-controlled topic must be escaped in weekly html
  const env = makeEnv();
  await seedEvent(env.WA_KV, { ts: Date.UTC(2026, 11, 29, 4, 0), topic: '<script>alert(1)</script> & "quote"' });
  await worker.scheduled({ scheduledTime: CRON_TIME }, env, { waitUntil() {} });
  const mail = env.EMAIL.sent[0];
  check('weekly html escapes user-controlled fields', mail && !mail.html.includes('<script>alert(1)</script>') && mail.html.includes('&lt;script&gt;'));
}

{
  // daily cron safety: only Beijing-Monday runs send; same week never sends twice
  const env = makeEnv();
  await seedEvent(env.WA_KV, { ts: Date.UTC(2026, 11, 29, 4, 0), topic: 'UFO LED high bay light' });

  // Sunday 2027-01-03 01:00 UTC = Sunday 09:00 Beijing -> skip
  const sun = await worker.scheduled({ scheduledTime: CRON_TIME - 86400000 }, env, { waitUntil() {} });
  check('weekly cron skips non-Monday (Sunday UTC)', sun.sent === false && sun.skipped === 'not-monday' && env.EMAIL.sent.length === 0);

  // Tuesday 2027-01-05 01:00 UTC -> skip
  const tue = await worker.scheduled({ scheduledTime: CRON_TIME + 86400000 }, env, { waitUntil() {} });
  check('weekly cron skips non-Monday (Tuesday UTC)', tue.sent === false && tue.skipped === 'not-monday' && env.EMAIL.sent.length === 0);

  const mon1 = await worker.scheduled({ scheduledTime: CRON_TIME }, env, { waitUntil() {} });
  const mon2 = await worker.scheduled({ scheduledTime: CRON_TIME + 60000 }, env, { waitUntil() {} });
  check('weekly cron sends once on Monday', mon1.sent === true && env.EMAIL.sent.length === 1);
  check('weekly cron suppresses duplicate run for same week', mon2.sent === false && mon2.skipped === 'already-sent' && env.EMAIL.sent.length === 1);
  const markerKeys = [...env.WA_KV.map.keys()].filter((k) => k.startsWith('wk:'));
  check('weekly cron writes week marker to KV', markerKeys.length === 1);

  // next Monday (2027-01-11 01:00 UTC) is a new week and must send again
  const nextMon = await worker.scheduled({ scheduledTime: CRON_TIME + 7 * 86400000 }, env, { waitUntil() {} });
  check('weekly cron sends again the following Monday', nextMon.sent === true && env.EMAIL.sent.length === 2);
}

{
  // missing EMAIL binding must not throw
  const env = makeEnv({ EMAIL: undefined });
  await seedEvent(env.WA_KV, { ts: Date.UTC(2026, 11, 29, 4, 0) });
  const r = await worker.scheduled({ scheduledTime: CRON_TIME }, env, { waitUntil() {} });
  check('weekly cron tolerates missing EMAIL binding', r && r.sent === false && r.error === 'EMAIL binding missing');
}

{
  // /api/wa-weekly: auth, JSON preview, HTML preview, manual send, method guard
  const env = makeEnv();
  await seedEvent(env.WA_KV, { ts: Date.now(), topic: 'API Preview Topic' });

  const denied = await worker.fetch(req('https://minglulighting.com/api/wa-weekly?key=wrong'), env);
  check('weekly api wrong key -> 403', denied.status === 403);
  const missing = await worker.fetch(req('https://minglulighting.com/api/wa-weekly'), env);
  check('weekly api missing key -> 403', missing.status === 403);

  const noSend = await worker.fetch(req('https://minglulighting.com/api/wa-weekly?key=' + STATS_KEY), env);
  const j = await noSend.json();
  check(
    'weekly api json preview does not send email',
    noSend.status === 200 && typeof j.subject === 'string' && j.report && j.report.total === 0 && env.EMAIL.sent.length === 0
  );

  const htmlRes = await worker.fetch(
    req('https://minglulighting.com/api/wa-weekly?key=' + STATS_KEY + '&range=this&format=html'),
    env
  );
  const h = await htmlRes.text();
  check(
    'weekly api html preview (this week) renders current events',
    htmlRes.status === 200 && h.includes('WhatsApp 点击周报') && h.includes('API Preview Topic') && (htmlRes.headers.get('X-Robots-Tag') || '').includes('noindex')
  );

  const sent = await worker.fetch(
    req('https://minglulighting.com/api/wa-weekly?key=' + STATS_KEY + '&range=this&send=1'),
    env
  );
  const sj = await sent.json();
  check(
    'weekly api send=1 sends email now',
    sent.status === 200 && sj.sent === true && env.EMAIL.sent.length === 1 && env.EMAIL.sent[0].subject.startsWith('WhatsApp 周报') && env.EMAIL.sent[0].subject.includes('1 次点击')
  );

  const post = await worker.fetch(
    req('https://minglulighting.com/api/wa-weekly?key=' + STATS_KEY, { method: 'POST' }),
    env
  );
  check('weekly api POST -> 405', post.status === 405);
}

const failed = results.filter((r) => !r.ok);
console.log('\n' + (results.length - failed.length) + '/' + results.length + ' passed');
if (failed.length) process.exit(1);
