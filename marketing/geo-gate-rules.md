# 中国访客拦截规则（geo gate）速查

> 线上组件：Cloudflare Worker `minglu-geo-gate`，代码 `marketing/cloudflare/geo-gate-worker.js`，绑定 Route `minglulighting.com/*`。
> 本文档对应 **2027-01-02 线上生效版本**；以后改规则请同步更新本文件。
> 一句话：**以 IP 归属地为主判据（Cloudflare `request.cf.country`），浏览器请求头 `Accept-Language` 首选语言为辅**；命中后返回「建设中」占位页或 403；白名单（Cookie / 固定 IP）放行。

## 1. 判定流程（按顺序检查，命中即停）

| 步骤 | 条件 | 结果 |
|---|---|---|
| 0 | 路径是 `/api/wa-click`、`/api/wa-stats`、`/api/wa-weekly` | 先于拦截处理：统计接口照常（需 key）；`/api/wa-click` 对命中第 3/4 步的请求**静默丢弃**（204，不记统计、不发邮件） |
| 1 | URL 带 `?mlpass=<token>` 且与 Secret `MLPASS_TOKEN` 相同 | 302 跳转到去掉该参数的同一 URL，并写入 1 年期 Cookie `mlpass` |
| 2 | Cookie `mlpass` 合法，**或** `CF-Connecting-IP` 在变量 `WHITELIST_IPS` 中 | **放行**，直接回源（GitHub Pages） |
| 3 | **IP 规则**：`cf.country`（大写两位）为 `CN` | **拦截**（不看语言） |
| 4 | **语言规则**：`Accept-Language` 首选语言命中简体中文 family，**且** IP 国家不在豁免名单 | **拦截** |
| 5 | 其他一切 | **放行**，回源 |

> 步 1 用错 token → 不报错，继续按正常规则判定（大陆访客看到占位页）。

## 2. 两条拦截规则的具体口径

### 2.1 IP 规则（主判据）
- 来源：Cloudflare 边缘节点根据访客 IP 得出的国家代码 `request.cf.country`。
- `CN` = 中国大陆；中国香港 `HK`、中国澳门 `MO`、中国台湾 `TW` 是独立代码，不在拦截名单。
- 名单由代码顶部 `CONFIG.BLOCK_COUNTRIES` 控制，当前 `['CN']`。
- 代理 / VPN：判定的是**实际出口 IP**。走海外节点 = 境外 IP；大陆直连/大陆出口 = CN。

### 2.2 语言规则（辅判据，`LANG_CHECK: 'mild'`）
- 读的是 HTTP 请求头 **`Accept-Language` 的第一项**（逗号分隔取首段、分号前部分、转小写）——即浏览器/客户端设置的首选语言，**不是**页面语言，也不是 JS 的 `navigator.language`。
- `mild` 模式命中集合：`zh`、`zh-cn`、`zh-sg`、`zh-my`、`zh-hans*`（简体中文 family）。
- 不命中：`zh-tw`、`zh-hk`、`zh-mo`、`zh-hant*`（繁体）、`en-*`、`ja`、`de` 等。
- 请求头缺失或为空 → 只按 IP 规则判定。
- **豁免名单** `LANG_EXEMPT_COUNTRIES = ['HK','MO','TW','SG','MY']`：这些地区的访客即使浏览器是简体中文也不因语言被拦（但 IP 是 `CN` 仍会被规则 3 拦）。
- 换 `strict` 模式则任意 `zh*`（含繁中）都可能被拦，当前**未使用**。

### 2.3 场景对照表

| 访客情况 | 结果 |
|---|---|
| 中国大陆 IP + 英文浏览器 | 拦截（规则 3） |
| 中国大陆 IP + 简体中文浏览器 | 拦截（规则 3） |
| 美国 IP + 简体中文浏览器（`zh-CN`） | 拦截（规则 4） |
| 美国 IP + 英文浏览器 | 放行 |
| 中国香港 IP + 简体中文浏览器 | 放行（规则 4 豁免） |
| 新加坡 IP + `zh-Hans` | 放行（豁免） |
| 中国台湾 IP + `zh-TW` | 放行 |
| 日本 IP + `zh-TW` | 放行（非简体 family） |
| 中国大陆 IP + 已点激活链接（带 `mlpass` Cookie） | 放行（规则 2 白名单优先） |
| Googlebot（美国 IP、`en-US`） | 放行（两条都不命中，无需单独 UA 白名单） |

## 3. 命中拦截后返回什么

| 请求类型 | 响应 |
|---|---|
| **HTML 导航**：GET/HEAD 且 `Accept` 含 `text/html`（或 `*/*`） | **200** + `soon.html` 占位页（Worker 从源站抓取 `/soon.html`，抓不到用内联兜底）。头部：`Content-Type: text/html; charset=utf-8`、`Cache-Control: no-store, no-cache, must-revalidate`、`X-Robots-Tag: noindex, nofollow`。地址栏 URL 不变，不是 302 |
| **非 HTML 资源**：JS / CSS / 图片 / `sitemap.xml` / `robots.txt` / POST 等 | **403** 空响应，`Cache-Control: no-store` |

占位页 `soon.html`（根目录）：纯英文 `Website under construction`，无邮箱、无导航、`<meta name="robots" content="noindex, nofollow">`，**不写入 sitemap**，不被 Google 索引。实测大小约 2,796 字节。

## 4. 白名单（你自己访问）

| 方式 | 用法 |
|---|---|
| 激活链接 | 浏览器打开 `https://minglulighting.com/?mlpass=<token>` → 302 去参并种 Cookie，有效期 **1 年**：`mlpass=<token>; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax; Secure` |
| 固定 IP（可选） | Worker 变量 `WHITELIST_IPS`，逗号分隔 IP，例如 `1.2.3.4,5.6.7.8`；当前**未设置** |
| 清除 | 清浏览器中 `minglulighting.com` 的 Cookie 即失效；换设备/换浏览器重新点激活链接 |

- `<token>` 即 Secret `MLPASS_TOKEN`（32 位十六进制，可用 `openssl rand -hex 16` 重新生成），**不写入仓库**；激活链接等同于密码，勿外发/截图泄露。
- 若泄露：在 Cloudflare 改 `MLPASS_TOKEN` → 重新 Deploy → 用新 token 重新点激活链接（旧 Cookie 立即失效）。
- 你在中国大陆直接访问（无 Cookie）同样会看到占位页，这是预期行为。

## 5. 可调开关（Worker 顶部 `CONFIG`）

| 常量 | 当前值 | 备选 | 含义 |
|---|---|---|---|
| `BLOCK_COUNTRIES` | `['CN']` | 任意国家代码数组 | IP 规则拦截名单 |
| `LANG_CHECK` | `'mild'` | `'off'` 只看 IP；`'strict'` 任意 `zh*` | 语言规则模式 |
| `LANG_EXEMPT_COUNTRIES` | `['HK','MO','TW','SG','MY']` | 可增删 | 语言规则的地区豁免 |
| `COOKIE_NAME` | `'mlpass'` | — | 白名单 Cookie 名 |
| `COOKIE_MAX_AGE` | `31536000`（1 年） | 秒数 | Cookie 有效期 |
| `PLACEHOLDER_PATH` | `'/soon.html'` | — | 占位页源站路径 |

### 改规则的固定流程
1. 改 `marketing/cloudflare/geo-gate-worker.js` 顶部 `CONFIG`（若调整判定逻辑，同步改 `marketing/cloudflare/test-worker.mjs` 用例）。
2. 本地自检：`node --check marketing/cloudflare/geo-gate-worker.js && node marketing/cloudflare/test-worker.mjs`（当前 61/61）。
3. Cloudflare 后台 `Workers & Pages → minglu-geo-gate → Edit code`，用仓库文件**全文覆盖** → **Deploy**。
4. 线上复验（见 §7），确认占位页、403、白名单、Googlebot 均正常。
5. 更新本文件的「当前值」与日期。

## 6. Cloudflare 后台配置现状（2027-01-02）

| 项 | 值 / 位置 |
|---|---|
| Worker | `minglu-geo-gate`（Production） |
| Route | `minglulighting.com/*`（**不要**写 `*.minglulighting.com/*`；新版界面在 `Settings → Domains` 标签） |
| Route 故障模式 | **Fail open**（Worker 报错时回源放行） |
| Secret | `MLPASS_TOKEN`（必须选 **Secret** 并勾 **Production**；普通明文变量读不到） |
| 普通变量（可选） | `WHITELIST_IPS`（未设置） |
| 同 Worker 其他功能 | `/api/wa-click`、`/api/wa-stats`、`/api/wa-weekly`、Cron 周报；依赖 `WA_KV`、`EMAIL`、`WA_STATS_KEY`，详见 `marketing/whatsapp-click-tracking.md` |
| 回滚拦截 | 删除该 Route 即立刻停止拦截；或恢复旧代码重新 Deploy |

## 7. 自检 / 线上验证方法

```bash
# 1) 单元测试（覆盖 geo gate：CN HTML→占位页、CN 资源→403、US→回源、Cookie→放行、激活链接 302+Cookie、zh-CN 拦截、HK zh-CN 豁免 等）
node marketing/cloudflare/test-worker.mjs

# 2) 线上：海外节点（Clash 7897）应返回正常页面
curl -s -x http://127.0.0.1:7897 -A "Mozilla/5.0" https://minglulighting.com/index.html -o /tmp/a.html -w "%{http_code}\n"

# 3) 线上：大陆出口（不带 -x，走会话默认代理）应返回占位页 200
curl -s -A "Mozilla/5.0" -H "Accept: text/html" https://minglulighting.com/index.html | grep -o "<title>[^<]*</title>"

# 4) 线上：大陆出口请求静态资源应 403
curl -s -A "Mozilla/5.0" -o /dev/null -w "%{http_code}\n" https://minglulighting.com/assets/js/main.js

# 5) 语言规则：海外节点带简体中文头 → 占位页；带繁体头 → 正常页
curl -s -x http://127.0.0.1:7897 -A "Mozilla/5.0" -H "Accept-Language: zh-CN,zh;q=0.9" https://minglulighting.com/index.html | grep -o "<title>[^<]*</title>"
curl -s -x http://127.0.0.1:7897 -A "Mozilla/5.0" -H "Accept-Language: zh-TW,zh;q=0.9" https://minglulighting.com/index.html | grep -o "<title>[^<]*</title>"

# 6) 激活链接：应 302 + Set-Cookie: mlpass=...
curl -s -x http://127.0.0.1:7897 -A "Mozilla/5.0" -D - -o /dev/null "https://minglulighting.com/?mlpass=<token>" | grep -iE "^HTTP|location|set-cookie"

# 7) Googlebot 侧：应 200 正常页且无 noindex
curl -s -x http://127.0.0.1:7897 -A "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)" https://minglulighting.com/index.html | grep -c "noindex"
```

> 线上 curl 必须带 `-A "Mozilla/5.0"`，否则 Cloudflare 直接 403；验证海外/大陆差异时通过 `-x http://127.0.0.1:7897` 切换出口。

## 8. 常见问题

- **为什么人在中国、浏览器是英文也被拦？** → 规则 3 只看 IP，`CN` 一律拦。
- **为什么人在美国、Chrome 简体中文也看到施工页？** → 规则 4 语言规则；若觉得误伤目标客户，把 `LANG_CHECK` 改为 `'off'`（只按 IP 拦）并重新 Deploy。
- **Googlebot / Bingbot 会受影响吗？** → 不会。它们从美国抓取、`en-US`，两条规则都不命中，代码里没有也不需要单独 UA 白名单；GSC 复查关键 URL 为 PASS，占位页带 noindex 且不入 sitemap。
- **会影响站点 SEO / sitemap 吗？** → 不会。sitemap、robots.txt 内容不变；大陆访客的 403 只针对非 HTML 资源。
- **换手机/清缓存后又要看怎么办？** → 重新打开一次激活链接；或把当前出口 IP 加入 `WHITELIST_IPS`。
- **统计会被大陆请求污染吗？** → 不会。`/api/wa-click` 对命中拦截规则的请求返回 204 静默丢弃，不记事件、不发邮件。
- **为什么 `?mlpass=` 链接不要随便发？** → 它就是万能钥匙，谁拿到谁 1 年内可绕过拦截；泄露就轮换 `MLPASS_TOKEN`。

## 9. 相关文件

| 文件 | 作用 |
|---|---|
| `marketing/cloudflare/geo-gate-worker.js` | Worker 代码（含 `CONFIG`、geo gate、WhatsApp 统计、周报） |
| `marketing/cloudflare/test-worker.mjs` | Node 单元测试（61 项，含 geo gate 10 项） |
| `soon.html` | 占位页源文件（纯英文、noindex、不进 sitemap） |
| `marketing/whatsapp-click-tracking.md` | 点击统计 + 实时邮件 + 周报文档 |
| `marketing/preview_server.py` | 本地无缓存预览服务（端口 8765） |
