#!/usr/bin/env python3
"""Generate v2rayN custom routing rules JSON from Shadowrocket rulesets & greatgoose.conf.

Single Source of Truth:
  - Custom rulesets in repository root (appledirect, applepush, Applemedia, BBC,
    Gemini, google-full, aidirect, AI, Tiktok, twitter, Rednote)
  - Inline rules in greatgoose.conf [Rule] section

Output:
  - v2rayn/routing.json (compatible with both Xray-core and sing-box in v2rayN)

Usage:
  python3 scripts/build_v2rayn.py          # Generate / update v2rayn/routing.json
  python3 scripts/build_v2rayn.py --check  # Exit non-zero if v2rayn/routing.json is out of date
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONF_PATH = ROOT / "greatgoose.conf"
OUTPUT_PATH = ROOT / "v2rayn" / "routing.json"


def wildcard_to_regex(pattern: str) -> str:
    """Convert Shadowrocket DOMAIN-WILDCARD pattern (*, ?) to RE2/Go-compatible regex."""
    escaped = []
    for ch in pattern:
        if ch == "*":
            escaped.append(".*")
        elif ch == "?":
            escaped.append(".")
        elif ch == "-":
            escaped.append("-")
        else:
            escaped.append(re.escape(ch))
    return "^" + "".join(escaped) + "$"


def dedup_preserve(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def convert_rule_entry(rtype: str, value: str) -> tuple[str | None, str | None]:
    """Convert a single Shadowrocket rule (type, value) into (v2rayN domain entry, v2rayN ip entry).

    Mapping is dual-compatible with Xray-core and v2rayN's sing-box translator:
      - DOMAIN-SUFFIX  -> domain:<val>
      - DOMAIN         -> full:<val>
      - DOMAIN-KEYWORD -> <val>  (bare string: native keyword match in both Xray & sing-box)
      - DOMAIN-WILDCARD -> regexp:<regex>
      - IP-CIDR / IP-CIDR6 -> validated CIDR in ip list
    """
    t = rtype.upper()
    v = value.strip()
    if t == "DOMAIN-SUFFIX":
        return (f"domain:{v.lower()}", None)
    if t == "DOMAIN":
        return (f"full:{v.lower()}", None)
    if t == "DOMAIN-KEYWORD":
        return (v.lower(), None)
    if t == "DOMAIN-WILDCARD":
        return (f"regexp:{wildcard_to_regex(v.lower())}", None)
    if t in ("IP-CIDR", "IP-CIDR6"):
        net = ipaddress.ip_network(v, strict=True)
        return (None, str(net))
    raise ValueError(f"Unsupported Shadowrocket rule type: {rtype},{value}")


def load_ruleset(filename: str) -> tuple[list[str], list[str]]:
    """Parse a repository Shadowrocket ruleset file into (domains, ips)."""
    path = ROOT / filename
    domains: list[str] = []
    ips: list[str] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = [p.strip() for p in s.split(",")]
        if len(parts) < 2:
            raise ValueError(f"{filename}:{lineno}: malformed rule: {s}")
        dom, ip = convert_rule_entry(parts[0], parts[1])
        if dom is not None:
            domains.append(dom)
        if ip is not None:
            ips.append(ip)
    return dedup_preserve(domains), dedup_preserve(ips)


def extract_inline_conf_rules(conf_path: Path) -> dict[str, list[str]]:
    """Extract inline DOMAIN*/IP* DIRECT/PROXY rules from greatgoose.conf [Rule] section.

    Splits inline DIRECT rules into those placed before Global.list (service-specific, e.g.
    NetEase Where Winds Meet) and those placed after Global.list (domestic tail, e.g. gov.cn).
    """
    in_rule = False
    seen_global = False
    buckets: dict[str, list[str]] = {
        "direct_domains_pre_global": [],
        "direct_domains_post_global": [],
        "proxy_domains": [],
    }
    for line in conf_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            in_rule = s == "[Rule]"
            continue
        if not in_rule or not s or s.startswith("#"):
            continue
        parts = [p.strip() for p in s.split(",")]
        rtype = parts[0].upper()
        if rtype in ("RULE-SET", "DOMAIN-SET"):
            if "Global/Global.list" in parts[1]:
                seen_global = True
            continue
        if rtype in ("GEOIP", "FINAL"):
            continue
        if len(parts) < 3:
            continue
        dom, _ = convert_rule_entry(rtype, parts[1])
        policy = parts[2].upper()
        if dom is None:
            continue
        if policy == "DIRECT":
            key = "direct_domains_post_global" if seen_global else "direct_domains_pre_global"
            buckets[key].append(dom)
        elif policy == "PROXY":
            buckets["proxy_domains"].append(dom)
    return {k: dedup_preserve(v) for k, v in buckets.items()}


def make_rule(
    remarks: str,
    outbound_tag: str,
    *,
    domain: list[str] | None = None,
    ip: list[str] | None = None,
    port: str | None = None,
    network: str | None = None,
    enabled: bool = True,
) -> dict:
    # Never mix domain and ip in the same v2rayN rule (Xray/sing-box ANDs them together).
    assert not (domain and ip), f"Rule {remarks!r} must not combine domain and ip"
    obj: dict = {
        "remarks": remarks,
        "outboundTag": outbound_tag,
        "enabled": enabled,
    }
    if port is not None:
        obj["port"] = port
    if network is not None:
        obj["network"] = network
    if domain:
        obj["domain"] = dedup_preserve(domain)
    if ip:
        obj["ip"] = dedup_preserve(ip)
    return obj


def build_rules() -> list[dict]:
    inline = extract_inline_conf_rules(CONF_PATH)

    appledirect_d, appledirect_ip = load_ruleset("appledirect")
    applepush_d, applepush_ip = load_ruleset("applepush")
    applemedia_d, applemedia_ip = load_ruleset("Applemedia")
    bbc_d, bbc_ip = load_ruleset("BBC")
    gemini_d, _ = load_ruleset("Gemini")
    google_full_d, _ = load_ruleset("google-full")
    aidirect_d, _ = load_ruleset("aidirect")
    ai_d, _ = load_ruleset("AI")
    tiktok_d, _ = load_ruleset("Tiktok")
    twitter_d, twitter_ip = load_ruleset("twitter")
    rednote_d, _ = load_ruleset("Rednote")

    rules: list[dict] = [
        # 1. Block QUIC (UDP 443) — mirrors block-quic & v2rayN white-list template
        make_rule("阻断 QUIC (UDP 443)", "block", port="443", network="udp"),
        # 2. Private / LAN direct (placed at top, mirroring Lan + LocalLan)
        make_rule("绕过局域网 IP", "direct", ip=["geoip:private"]),
        make_rule("绕过局域网域名", "direct", domain=["geosite:private"]),
        make_rule(
            "绕过国内加密 DNS IP（阿里/腾讯 DoH）",
            "direct",
            ip=["223.5.5.5", "223.6.6.6", "1.12.12.12", "120.53.53.53"],
        ),
        # 3. Apple three-tier split: appledirect (direct) -> applepush (direct) -> Applemedia (proxy)
        make_rule("Apple 直连（天气/时间/支付/门户检测）", "direct", domain=appledirect_d),
    ]
    if appledirect_ip:
        rules.append(make_rule("Apple 直连 IP", "direct", ip=appledirect_ip))

    rules.append(make_rule("Apple 推送域名（APNs）", "direct", domain=applepush_d))
    if applepush_ip:
        rules.append(make_rule("Apple 推送 IP（APNs）", "direct", ip=applepush_ip))

    rules.append(make_rule("Apple 媒体与其余服务域名", "proxy", domain=applemedia_d))
    if applemedia_ip:
        rules.append(make_rule("Apple 自有 IP 段", "proxy", ip=applemedia_ip))

    # 4. BBC (Shadowrocket: 英国节点)
    rules.append(make_rule("BBC 域名（Shadowrocket 原绑英国节点）", "proxy", domain=bbc_d))
    if bbc_ip:
        rules.append(make_rule("BBC IP 段（Shadowrocket 原绑英国节点）", "proxy", ip=bbc_ip))

    # 5. Google / Gemini / YouTube
    rules.append(
        make_rule(
            "Google / Gemini / YouTube",
            "proxy",
            domain=[*gemini_d, *google_full_d, "geosite:google", "geosite:youtube"],
        )
    )

    # 6. AI: Domestic direct -> Overseas proxy
    rules.append(make_rule("国产 AI 大模型直连（DeepSeek 等）", "direct", domain=aidirect_d))
    rules.append(make_rule("海外 AI 服务", "proxy", domain=ai_d))

    # 7. TikTok & X/Twitter (Shadowrocket: TIKTOK / TWITTER groups)
    rules.append(make_rule("TikTok & Lemon8（Shadowrocket 原绑 TIKTOK 组）", "proxy", domain=tiktok_d))
    rules.append(make_rule("X / Twitter & Grok 域名（Shadowrocket 原绑 TWITTER 组）", "proxy", domain=twitter_d))
    if twitter_ip:
        rules.append(make_rule("X / Twitter IP 段（AS13414）", "proxy", ip=twitter_ip))

    # 8. Rednote / 小红书 (Shadowrocket: 香港节点; toggle or re-tag as needed)
    rules.append(make_rule("小红书 / RedNote（Shadowrocket 原绑香港节点，可按需改出站）", "proxy", domain=rednote_d))

    # 9. Direct services placed ahead of overseas game/global rules (WeChat, NetEase Where Winds Meet, SteamCN)
    direct_services = [
        "domain:wechat.com",
        "domain:weixin.com",
        "domain:servicewechat.com",
        "domain:wechatpay.cn",
        "domain:qpic.cn",
        "domain:qlogo.cn",
        *inline["direct_domains_pre_global"],
        "geosite:steam@cn",
        "geosite:category-games@cn",
    ]
    rules.append(make_rule("常用直连服务（微信、网易燕云十六声、SteamCN）", "direct", domain=direct_services))

    # 10. Overseas services (Microsoft, GitHub, Streaming, Telegram, Social, Shopping, Games)
    overseas_services = [
        *inline["proxy_domains"],
        "geosite:microsoft",
        "geosite:github",
        "geosite:netflix",
        "geosite:disney",
        "geosite:hbo",
        "geosite:spotify",
        "geosite:telegram",
        "geosite:facebook",
        "geosite:paypal",
        "geosite:amazon",
        "geosite:sony",
        "geosite:nintendo",
        "geosite:epicgames",
        "geosite:steam",
        "geosite:category-games",
    ]
    rules.append(make_rule("海外常用服务（微软/GitHub/流媒体/社交/购物/游戏）", "proxy", domain=overseas_services))

    # 11. Overseas fallback ahead of domestic rules (mirrors Global.list)
    rules.append(make_rule("境外兜底域名（置于国内规则之前）", "proxy", domain=["geosite:geolocation-!cn"]))

    # 12. Domestic direct domains & IPs (unmatched traffic falls back to proxy)
    domestic_domains = [*inline["direct_domains_post_global"], "geosite:cn"]
    rules.append(make_rule("国内直连域名（含 gov.cn / edu.cn / ac.cn 与 geosite:cn）", "direct", domain=domestic_domains))
    rules.append(make_rule("国内直连 IP", "direct", ip=["geoip:cn"]))

    return rules


def main() -> int:
    parser = argparse.ArgumentParser(description="Build v2rayn/routing.json from Shadowrocket rulesets.")
    parser.add_argument("--check", action="store_true", help="Verify v2rayn/routing.json is up to date.")
    args = parser.parse_args()

    rendered = json.dumps(build_rules(), ensure_ascii=False, indent=2) + "\n"

    if args.check:
        if not OUTPUT_PATH.exists():
            print(f"ERROR: {OUTPUT_PATH} does not exist. Run: python3 scripts/build_v2rayn.py", file=sys.stderr)
            return 1
        current = OUTPUT_PATH.read_text(encoding="utf-8")
        if current != rendered:
            print(f"ERROR: {OUTPUT_PATH} is out of sync. Run: python3 scripts/build_v2rayn.py", file=sys.stderr)
            return 1
        print(f"OK: {OUTPUT_PATH.relative_to(ROOT)} is up to date.")
        return 0

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(rendered, encoding="utf-8")
    print(f"Generated {OUTPUT_PATH.relative_to(ROOT)} ({len(json.loads(rendered))} routing rules).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
