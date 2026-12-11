# Mihomo（v2rayN Custom）独立配置

本目录提供一套**完全独立于 Shadowrocket 配置**的 Mihomo（Clash.Meta）配置文件 `greatgoose.yaml`，专用于 v2rayN 7.x 的 `[Custom] [mihomo]` 可视化分流模式。

## 独立性说明
- 已将仓库现有的全部 250 条自定义规则（Apple、BBC、Google/Gemini、国产/海外 AI、TikTok、X/Twitter、小红书）与网易燕云十六声、`gov.cn`/`edu.cn`/`ac.cn` 规则**独立复制内联**到 `greatgoose.yaml` 中。
- 不引用本仓库的 `greatgoose.conf` 或根目录规则集链接；后续你在本地或本文件内随意修改规则与策略组，**完全不会影响 Shadowrocket**。

## 使用步骤（v2rayN 7.x）
1. 下载本目录下的 `greatgoose.yaml` 到本地电脑（例如桌面或文档目录）。
2. 用记事本 / VS Code 打开，找到 `proxy-providers` → `my_airport` → `url`，将其替换为你的机场 **Clash / Mihomo 订阅链接**：
   ```yaml
   proxy-providers:
     my_airport:
       type: http
       url: "https://请替换为你的机场订阅链接"
   ```
   > 如需同时挂载多个机场，可取消 `airport2` 注释，并在各策略组的 `use:` 列表追加 `airport2`。
   > ⚠️ **切勿将填入个人订阅链接的文件提交回公开仓库。**
3. 打开 v2rayN → 顶部 **配置文件 → 添加自定义配置**：
   - **别名**：自定（如 `greatgoose-mihomo`）
   - **地址**：点击「浏览」选择刚改好的本地 `greatgoose.yaml`
   - **核心类型**：选择 **`mihomo`**
   - 点击确认保存。
4. 在主列表选中该条目并设为活动服务器（确认底部状态栏显示 `[Custom] [mihomo]`），点击底部左侧 **「当前代理」** 标签页，即可按 `PROXY`、`NETFLIX`、`TIKTOK`、`TWITTER`、`BBC`、`AI`、`小红书`、`Telegram`、`PAYPAL`、`AMAZON`、`游戏平台`、`Path of Exile 2` 及各地区 `url-test` 组自由切换节点。
   - **Path of Exile 2 提示**：该分组同时列出各地区组与全部单节点（建议根据游戏内所选 Gateway 固定选一个低抖动单节点，避免刷图时自动测速切线掉线）；同时需保持 v2rayN 底部 **启用 Tun** 开启，以确保游戏客户端直连 IP 的副本流量被进程规则接管。
