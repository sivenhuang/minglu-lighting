# WhatsApp 点击统计 + 实时邮件（方案 A）

2027-01-02 上线。官网每次点击 `wa.me` 链接 → Cloudflare Worker 记录事件 → 实时发一封邮件到 `hwei_344370758@163.com`，同一访客短时间内重复点同一按钮只发一封。

## 1. 架构

```
访客点击 wa.me 链接 (assets/js/main.js v14)
   └─ navigator.sendBeacon('/api/wa-click', JSON)      ← 页面不跳转、不阻塞
        └─ Cloudflare Worker: minglu-geo-gate (Route minglulighting.com/*)
             ├─ 同一访客(IP)+同一按钮+同一产品，15 分钟内去重 (KV dd:...)
             ├─ env.EMAIL.send(...)  → 实时邮件到 WA_TO（默认 hwei_344370758@163.com）
             └─ env.WA_KV.put('ev:...', 完整记录, TTL 180 天, metadata 供聚合)
统计页: GET https://minglulighting.com/api/wa-stats?key=<WA_STATS_KEY>   (60 秒自动刷新)
JSON : GET https://minglulighting.com/api/wa-stats?key=<WA_STATS_KEY>&format=json
```

代码位置：

| 文件 | 作用 |
|---|---|
| `assets/js/main.js` | 新增 `initWhatsAppTracking()` / `buildWaClickPayload()` / `sendWaClick()`；全站 153 个 HTML 的 `main.js?v=13` 已升到 `v=14` |
| `marketing/cloudflare/geo-gate-worker.js` | 原 geo gate + `/api/wa-click` + `/api/wa-stats`（同一 Worker，无需新增 Route） |
| `marketing/cloudflare/test-worker.mjs` | Node 单元测试（38 项），`node marketing/cloudflare/test-worker.mjs` |

## 2. 采集字段（前端上报）

| 字段 | 含义 | 示例 |
|---|---|---|
| `page` / `pageType` / `pageTitle` | 点击发生的来源页面及类型（home / product / category / blog / products / other） | `/category/led-high-bay-light.html` · category |
| `topic` | 意向产品：优先取链接 `text=` 里 `need a quote for: X`；产品页悬浮按钮取页面 H1；否则 `General inquiry` | `UFO LED high bay light` |
| `btn` | 按钮位置：`product_cta` 产品页主按钮 / `card` 产品卡片按钮 / `float` 右下角悬浮按钮 / `cta` 页面 CTA / `header` / `footer` / `contact_form` / `link` | `card` |
| `btnText` | 按钮文字 | `WhatsApp · 24h reply` |
| `ref` | 来源站点（document.referrer） | `https://www.google.com/` |
| `utm` | utm_source / medium / campaign / term / content | `source=google, medium=cpc` |
| `lang` / `dev` / `sid` | 浏览器语言 / 设备宽度档位 / 会话 ID（sessionStorage，12 位十六进制） | `en-US` / `desktop` / `a1b2…` |

服务端还会自动补充：`country` / `city` / `region`（Cloudflare `request.cf`）、浏览器与系统（由 User-Agent 解析）。**不把访客原始 IP 写入 KV**；IP 只参与去重哈希，哈希结果不出现在邮件/统计里。

## 3. 去重规则

- Key：`sha256(访客 IP | 按钮 | 产品名小写)` 前 32 位，存 KV `dd:<hash>`，TTL **900 秒（15 分钟）**。
- 15 分钟内同一访客对**同一按钮 + 同一产品**的重复点击：不再发邮件、不再记事件，直接返回 `{deduped:true}`。
- 换按钮（如卡片按钮 → 产品页主按钮）或换产品：视为新的意向，重新发邮件。
- 调节窗口：改 `geo-gate-worker.js` 顶部 `WA.DEDUPE_TTL`。

## 4. Cloudflare 后台配置（一次性）

> Worker 名称：`minglu-geo-gate`。所有绑定/密钥都加在 **Production** 环境。

1. **创建 KV namespace**
   Dashboard → 左侧 `Storage & Databases` → `KV` → `Create a namespace`，名称随意（如 `minglu-wa-kv`）。
2. **绑定 KV 到 Worker**
   `Workers & Pages` → `minglu-geo-gate` → `Settings` → `Bindings` → `Add` → `KV namespace`：
   Variable name 填 **`WA_KV`**，选择刚建的 namespace。
3. **开启 Email Sending 并绑定 `EMAIL`**（2027-01-02 实际后台路径）
   左侧 `Email Service` → `Email Sending` → onboarding：Zone 选 `minglulighting.com`，Subdomain **留空**（用顶级域名，否则 `wa-alerts@minglulighting.com` 发不出去）→ 核对自动写入的 `cf-bounce.minglulighting.com` MX/SPF/DKIM 记录 → `Activate`。
   免费账户只能发给已验证收件地址：`Email Service → Email Routing → Destination addresses` 添加 `hwei_344370758@163.com`，到 163 邮箱点验证链接至状态 `Verified`。
   回到 Worker `Settings` → `Bindings` → `Add binding` → **`Email Service`**（不是 Service binding），Variable name 填 **`EMAIL`**，勾 Production，右侧示例为 `env.EMAIL.send({ from, to, subject, text })`。Worker 直接调用该 API，代码无 `import`。
4. **新增 Secret `WA_STATS_KEY`**
   Worker `Settings` → `Variables and Secrets` → `Add` → Type 选 `Secret`，Name 填 `WA_STATS_KEY`，Value 填统计页访问 key（已单独发给 Siven，勿写入仓库）。
   （`MLPASS_TOKEN` 保持不动。）
5. **部署新代码**
   打开 `minglu-geo-gate` → `Edit code` → 用仓库里 `marketing/cloudflare/geo-gate-worker.js` 全文覆盖 → `Deploy`。

可选变量（`Variables and Secrets` 里按需加，均为普通变量）：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `WA_TO` | `hwei_344370758@163.com` | 收件邮箱，多个用英文逗号分隔即可被 `EMAIL.send` 接受（需为字符串） |
| `WA_FROM` | `wa-alerts@minglulighting.com` | 发件地址，必须属于已验证的发送域名 |

## 5. 上线后验证

1. 用海外节点 / 白名单打开任意产品页或分类页，点一次 WhatsApp 按钮。
2. 约 5–20 秒内 `hwei_344370758@163.com` 收到「WhatsApp 点击 · 产品名 · 按钮」邮件。
3. 连续快速点同一按钮多次，只应收到 1 封。
4. 打开统计页：`https://minglulighting.com/api/wa-stats?key=<WA_STATS_KEY>`，能看到总数 / 近 24h / Top 产品 / Top 来源页 / 明细。

## 6. 本地自检命令

```bash
node --check assets/js/main.js
node --check marketing/cloudflare/geo-gate-worker.js
node marketing/cloudflare/test-worker.mjs        # 61/61
python3 marketing/publish-gate.py                # 10/10（提交后工作区干净时）
```

浏览器实测（headless Chrome，验证 7 种按钮位置的上报内容）：见 `tmp/wa_browser_test.mjs` + `tmp/wa_test_server.py`（临时文件，未入库）。

## 7. 常见问题

- **点击后没收到邮件**：`POST /api/wa-click` 返回 `emailed:false` 表示 `EMAIL` 绑定未生效或发信域名未验证。该次点击仍会写入 KV（`emailError` 字段记录原因，但统计页不展示）。
- **统计页 403**：`WA_STATS_KEY` 未绑定到 Production，或 URL 里的 key 不一致。
- **KV 免费额度**：每天 1000 次写入。每次有效点击 = 2 次写（去重 key + 事件），约 500 次/天；超出后邮件仍会发，只是统计写入失败。
- **邮件里出现「General inquiry」**：访客点的是不带预填文案的按钮（悬浮按钮在非产品页、页脚、博客内链接等）。
- **想去掉某类按钮的邮件**：在 Worker `handleWaClick` 里判断 `rec.btn` 即可，例如 `if (rec.btn === 'footer') return jsonResponse({ok:true, skipped:true})`。

## 8. 每周一自动周报（Cron Trigger，2027-01-02 新增）

每周一 09:00（北京时间）Worker 自动汇总**上一整周**（周一 00:00 至周日 24:00，北京时间）的点击，发一封周报到 `WA_TO`。与实时邮件同一个 Worker、同一个发件地址，不需要打开电脑。

### 开通步骤（一次性）

1. `Workers & Pages` → `minglu-geo-gate` → `Settings` → **Trigger events** → **Cron triggers** → Add。
2. 表达式填 **`0 1 * * *`**（每天 01:00 UTC = 北京时间 09:00）→ Add。
   - 为什么用「每天」而不是 `0 1 * * 1`：Worker 内只在**北京时间周一**才发周报，其余日子直接跳过（`skipped:'not-monday'`）。这样不依赖后台对 day-of-week 的展示/解释（2027-01-02 实测 Cloudflare 该预览框不随输入刷新，且默认给出周日）；`0 1 * * 1` 也能正常工作，但不是必需。
   - 若后台预览仍显示旧时间，直接点 Add 保存即可；实际以保存后的 Cron 字符串为准。
3. 用仓库最新 `marketing/cloudflare/geo-gate-worker.js` 覆盖 `Edit code` 并 Deploy（新增 `scheduled()` 与 `/api/wa-weekly`）。
4. 同一周只发一封：发送成功后写入 KV 标记 `wk:<周一00:00时间戳>`（TTL 9 天），重复触发/重试会跳过（`skipped:'already-sent'`）；发送失败不写标记。

### 周报内容

- 邮件标题：`WhatsApp 周报 · 12-28~01-03 · 14 次点击 · UFO LED High Bay Light 150W`；上周 0 点击时为 `… · 0 次点击`。
- 正文：总点击（含较前一周增减 %）、已发提醒邮件数、涉及产品数、来源页面数、覆盖国家/地区数；每日点击柱图（周一至周日）；意向产品 Top 8；来源页面 Top 8；按钮位置 / 页面类型 / 国家地区分布；「打开实时统计页」按钮。
- 上周 0 点击默认仍发一封心跳邮件；在 `Variables and Secrets` 增加普通变量 `WA_WEEKLY_SKIP_EMPTY=1` 可改为 0 点击不发送。

### 手动预览 / 补发（需 `WA_STATS_KEY`）

| 用途 | URL |
|---|---|
| 预览上周 JSON（不发信） | `https://minglulighting.com/api/wa-weekly?key=<key>` |
| 预览本周至今邮件 HTML（不发信） | `https://minglulighting.com/api/wa-weekly?key=<key>&range=this&format=html` |
| 立即发送本周至今周报（会真发信） | `https://minglulighting.com/api/wa-weekly?key=<key>&range=this&send=1` |

### 注意

- 周界固定按北京时间周一 00:00 计算，与访客所在时区无关；`scheduled()` 只在北京时间周一 09:00 那次触发时发送。
- 免费账户只能发给已验证的收件地址：若改 `WA_TO`，新地址需先在 `Email Routing → Destination addresses` 验证。
- 本地自检：`node marketing/cloudflare/test-worker.mjs` 已覆盖周界（周一 00:00 前后）、非周一跳过、同周去重、次周再发、环比、零点击、转义、缺 EMAIL 绑定、API 鉴权等 23 项。
