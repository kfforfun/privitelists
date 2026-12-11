# privitelists

自用 Shadowrocket 主配置与精细化分流规则集仓库。

## 1. 配置结构

| 文件 | 角色 | 说明 |
| --- | --- | --- |
| `greatgoose.conf` | 主配置 | 合并 DNS 泄漏防护、代理策略组、分流规则、`[Host]` 与 `[MITM]` 设置（远程订阅更新地址指向 `main/greatgoose.conf`） |
| `appledirect` | 自定义规则集 | Apple 天气、时间同步、Apple Pay 与门户检测（`DIRECT`） |
| `applepush` | 自定义规则集 | Apple 推送通知服务 APNs 域名与官方推送 IP 段（`DIRECT`） |
| `Applemedia` | 自定义规则集 | 其余全部 Apple / iCloud / App Store / Siri AI 流量（`PROXY`） |
| `BBC` | 自定义规则集 | BBC iPlayer & Sounds 域名、Akamai 通配符与 AS2818 IP 段（`英国节点`） |
| `Gemini` | 自定义规则集 | Google Gemini / AI Studio / NotebookLM 及相关 API（`PROXY`） |
| `google-full` | 自定义规则集 | Google 核心域、认证、媒体与云服务（`PROXY`） |
| `aidirect` | 自定义规则集 | 国产大模型直连：DeepSeek、Kimi、千问/通义、豆包/火山方舟、智谱、MiniMax、元宝、文心、星火、阶跃星辰、硅基流动等（`DIRECT`） |
| `AI` | 自定义规则集 | 海外 AI 服务：OpenAI、Anthropic、Perplexity、xAI、Meta AI、Mistral、Groq、OpenRouter、Cursor、Windsurf、Copilot、Midjourney 等（`PROXY`） |
| `Tiktok` | 自定义规则集 | TikTok Global、Lemon8、CapCut 及海外字节系域名（`TIKTOK`） |
| `twitter` | 自定义规则集 | X / Twitter、xAI / Grok 域名与 AS13414 IP 段（`TWITTER`） |
| `Rednote` | 自定义规则集 | 小红书 / RedNote 主站、CDN、短链与系统域名（`香港节点`） |
| `v2rayn/routing.json` | v2rayN 路由规则 | 自动生成的 v2rayN 自定义路由 JSON（兼容 Xray-core 与 sing-box，可直接 URL 导入） |
| `scripts/build_v2rayn.py` | 转换脚本 | 从 11 个自定义规则集与 `greatgoose.conf` 生成并校验 `v2rayn/routing.json` |

> 原独立实验配置 `greatgoose1.conf` 中的 DNS 防护项已合并入 `greatgoose.conf` 并移除重复文件。

---

## 2. DNS 架构与隐私防护

`greatgoose.conf` 的 `[General]` 采用**直连/代理分流加密 DoH + 全端口 53 劫持 + STUN 伪装**的折中防护架构：

| 参数 | 配置值 | 作用说明 |
| --- | --- | --- |
| `always-real-ip` | `*.lan,*.local,yysls.cn,*.yysls.cn,*.yuntiancloud.com,*.163.com,*.netease.com,*.163yun.com` | 局域网与网易燕云十六声域名始终返回真实 IP（不走 Fake-IP） |
| `direct-dns-server` | `https://223.5.5.5/dns-query,https://223.6.6.6/dns-query` | 直连域名使用阿里双线 IP 形式加密 DoH，避免引导解析触发明文 DNS |
| `proxy-dns-server` | `https://223.5.5.5/dns-query,https://1.12.12.12/dns-query` | 代理节点服务器域名解析使用国内 IP 形式加密 DoH |
| `dns-server` | `https://8.8.8.8/dns-query#proxy` | 客户端覆写 DNS 经代理节点转发至 Google DoH |
| `fallback-dns-server` | `https://1.1.1.1/dns-query#proxy` | 主 DNS 异常时经代理节点回退至 Cloudflare DoH |
| `dns-direct-system` | `false` | 禁用系统默认明文 DNS |
| `dns-direct-fallback-proxy` | `true` | 直连 DNS 失败时自动回退代理 DNS |
| `hijack-dns` | `:53` | 接管隧道内全部 53 端口明文 DNS 查询（不覆盖隧道排除路由或应用内置 443 端口 DoH） |
| `stun-response-ip` / `stun-response-ipv6` | `1.1.1.1` / `::1` | 伪装 STUN 响应地址，降低 WebRTC 探测暴露真实出口 IP 的风险 |
| `block-quic` | `all-proxy` | 代理流量阻断 QUIC（UDP 443），回退 TCP 以提升规则匹配与稳定性 |
| `udp-policy-not-supported-behaviour` | `REJECT` | 节点不支持 UDP 时直接拒绝而非回落直连，防止 UDP 泄漏 |
| `tun-excluded-routes` | 保留私网段、`100.64.0.0/10`、组播与 `ff02::fb/128` | 已移除 `198.18.0.0/15`（Fake-IP 段）及被 `224.0.0.0/4` 覆盖的重复 `239.255.255.250/32` |
| `skip-proxy` | 内网段、`100.64.0.0/10`、`localhost`、`*.local`、`captive.apple.com` 及银行域名 | 已移除末尾非必要的 `www.baidu.com`、`www.163.com` |

---

## 3. 规则优先级

`greatgoose.conf` 中 `[Rule]` 自上而下按顺序匹配：

1. **网易燕云十六声 & 局域网直连（置顶）**：`yysls.cn`、`163.com`、`163yun.com`、`yuntiancloud.com`、`netease.com` 与 SynlenceRule `Lan` + `LocalLan` → `DIRECT`，确保游戏与内网设备、路由器、`.local` / mDNS 及私有 IP 段优先直连且返回真实 IP。
2. **Apple 三段式精细分流**：
   - `appledirect` → `DIRECT`（天气、时间同步、支付、Captive Portal 检测）
   - `applepush` → `DIRECT`（纯 APNs 推送域名与推送专用 IP 段）
   - `Applemedia` → `PROXY`（含 `apple.com` / `icloud.com` / `cdn-apple.com` 兜底及 `17.0.0.0/8` 等自有 IP 段，保证 `ls.apple.com`、美区媒体与 Apple Intelligence 走代理）
3. **专项服务分流**：
   - 媒体与地区服务：`BBC`（`英国节点`）、`Tiktok`（`TIKTOK`）、`twitter`（`TWITTER`）、`Rednote`（`香港节点`）、`Telegram`（`香港节点`）
   - Google & AI：`Gemini` → `google-full` → `Google` / `YouTube`（`PROXY`）；`aidirect`（国产大模型 `DIRECT`）→ `AI`（海外 AI `PROXY`）
   - 常用直连服务：`WeChat`（`DIRECT`）
   - 常用代理服务：`Microsoft`、`GitHub`、`Netflix`、`Disney`、`HBO`、`Spotify`、`Facebook`、`PayPal`、`Amazon`、`SteamCN`、`Sony`、`Nintendo`、`Epic`、`Steam`、`Game`（`PROXY`）
4. **境外兜底（置于国内与 GEOIP 之前）**：SynlenceRule `Global` → `PROXY`，让常见境外域名在命中 `GEOIP,CN` 前直接走代理，减少未知域名触发本地 DNS 解析。
5. **国内直连（轻量化日更源 + 高确定性境内后缀 + 日更中国 IPv4/IPv6）**：
   - `https://ruleset.skk.moe/List/non_ip/domestic.conf` → `DIRECT`
   - `https://ruleset.skk.moe/List/non_ip/domestic_cdn.conf` → `DIRECT`
   - `DOMAIN-SUFFIX,gov.cn,DIRECT` / `DOMAIN-SUFFIX,edu.cn,DIRECT` / `DOMAIN-SUFFIX,ac.cn,DIRECT`（替代宽泛的 `DOMAIN-SUFFIX,cn`，避免误直连海外 `.cn`）
   - `https://ruleset.skk.moe/List/ip/china_ip.conf`（日更中国 IPv4）→ `DIRECT`
   - `https://ruleset.skk.moe/List/ip/china_ip_ipv6.conf`（日更中国 IPv6）→ `DIRECT`
   - `GEOIP,CN,DIRECT`（内置 GeoIP 兜底）
6. **最终兜底**：`FINAL,PROXY`。

---

## 4. 规则集清单

### 4.1 仓库自定义规则集（11 个）

| 规则集 | 有效条数 | 绑定策略 | 说明 |
| --- | ---: | --- | --- |
| `appledirect` | 13 | `DIRECT` | WeatherKit、时间同步、Apple Pay、`captive.apple.com` |
| `applepush` | 11 | `DIRECT` | APNs 推送域名 + 5 条 IPv4 / 4 条 IPv6 官方推送段（均带 `no-resolve`） |
| `Applemedia` | 23 | `PROXY` | App Store、iCloud、Siri AI 中继、`apple.com` 兜底与 Apple IP 段（已无损去除 40 条内部冗余子域及 DigiCert 域） |
| `BBC` | 12 | `英国节点` | BBC 主域、流媒体、`*-uk-live.akamaized.net` 通配符、`bbcfmt` 关键字及 AS2818 段 `212.58.224.0/19` |
| `Gemini` | 7 | `PROXY` | Gemini Web UI、AI Studio、NotebookLM 与 Vertex / Generative Language API |
| `google-full` | 21 | `PROXY` | Google 核心域与媒体/开发域名（已无损去除 22 条内部冗余子域） |
| `aidirect` | 35 | `DIRECT` | DeepSeek、Kimi、千问/通义、豆包/火山方舟、智谱、MiniMax、元宝、文心、星火、阶跃星辰、硅基流动等国产大模型 |
| `AI` | 50 | `PROXY` | 主流海外 AI 服务与风控验证域 |
| `Tiktok` | 30 | `TIKTOK` | TikTok Global、Lemon8、CapCut 与海外字节系 API/CDN |
| `twitter` | 27 | `TWITTER` | X / Twitter、xAI / Grok 及全部 7 条 AS13414 IP 段（均带 `no-resolve`） |
| `Rednote` | 21 | `香港节点` | 小红书 / RedNote 主站、CDN、短链与底层系统域 |

### 4.2 外部规则集（26 个）

- **SynlenceRule（22 个）**：`https://raw.githubusercontent.com/SynlenceLab/SynlenceRule/main/Rules/Shadowrocket/<Name>/<Name>.list`
  - 直连（3）：`Lan`、`LocalLan`、`WeChat`
  - 节点组（1）：`Telegram`（`香港节点`）
  - 代理（18）：`Google`、`YouTube`、`Microsoft`、`GitHub`、`Netflix`、`Disney`、`HBO`、`Spotify`、`Facebook`、`PayPal`、`Amazon`、`SteamCN`、`Sony`、`Nintendo`、`Epic`、`Steam`、`Game`、`Global`
- **Sukka's Ruleset（4 个，轻量化日更国内源）**：
  - `https://ruleset.skk.moe/List/non_ip/domestic.conf`（`DIRECT`）
  - `https://ruleset.skk.moe/List/non_ip/domestic_cdn.conf`（`DIRECT`）
  - `https://ruleset.skk.moe/List/ip/china_ip.conf`（`DIRECT`，中国 IPv4 CIDR）
  - `https://ruleset.skk.moe/List/ip/china_ip_ipv6.conf`（`DIRECT`，中国 IPv6 CIDR）

---

## 5. 使用与安全说明

### 5.1 Shadowrocket 导入
- 在 Shadowrocket 中通过以下链接下载/更新配置：
  ```text
  https://raw.githubusercontent.com/kfforfun/privitelists/main/greatgoose.conf
  ```
- **MITM 说明**：`[MITM]` 仅启用 `enable = true` 与 `h2 = true` 以配合外部 MITM 模块使用；HTTPS 解密证书请在 Shadowrocket 客户端内单独生成并信任，**严禁将 `ca-p12` 私钥或 `ca-passphrase` 口令提交到本仓库**。

### 5.2 v2rayN 导入（Xray-core / sing-box 双内核兼容）
- 仓库提供由 `scripts/build_v2rayn.py` 自动生成的 v2rayN 路由规则文件 `v2rayn/routing.json`（与 11 个自定义规则集及 `greatgoose.conf` 同步，通用规则复用本地 `geosite` / `geoip`）：
  ```text
  https://raw.githubusercontent.com/kfforfun/privitelists/main/v2rayn/routing.json
  ```
- **导入步骤**：
  1. 打开 v2rayN → **设置 → 路由设置** → 点击 **添加**（例如命名为 `greatgoose`），**域名策略** 设为 `IPIfNonMatch`。
  2. 点击 **导入规则 → 从 URL 导入规则**，填入上方链接（或复制文件内容后选「从剪贴板导入规则」）。
  3. 选中 `greatgoose` 点击 **设为活动路由** → 确认，主界面底部路由切换为 `greatgoose` 即可生效。
  4. 如修改了仓库中的规则集或 `greatgoose.conf`，运行 `python3 scripts/build_v2rayn.py` 即可重新生成 `v2rayn/routing.json`（`--check` 可校验是否同步）。
  5. 提示：`BBC`、`Tiktok`、`twitter`、`Rednote` 在 v2rayN 中默认指向 `proxy`，如需绑定特定地区节点/策略组，可在导入后的规则列表中直接修改对应条目的出站标签。
