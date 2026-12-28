# surge

Self-maintained Surge for iOS remote rule sets and optional modules for an overseas (inbound / 回国) setup.
Every domain in the hand-maintained sets was added on purpose. The one
exception is `rules/reject-h2y.conf`, an imported third-party ad-block
list kept in its own file (see below and [`NOTICE`](NOTICE)).

16,442 wired rules across 8 rule sets (my-direct 38, reject 38,
reject-h2y 16,227, ai 29, us 24, aws 16, china 67, douyin 3), plus
2 optional unwired sets (us-asn 302, doh-block 210) and 4 optional
modules. Import: `https://blogkkc.github.io/surge/surge.conf`
(GitHub Pages, managed, 24h auto-update).

**This repo is the source of truth.** The lists were originally converted
from [`quantumult-x`](https://github.com/devkkchan/quantumult-x) (same lists,
same order, same narrow-vs-suffix choices; `HOST-SUFFIX` → `DOMAIN-SUFFIX`,
`HOST` → `DOMAIN`), but since 2026-12-12 they are maintained here directly
and the QX converter has been retired — edit `rules/*.conf`, do not
re-sync from the Quantumult X repo.

## Files

| File | Policy in Surge | What goes in it |
| --- | --- | --- |
| `rules/my-direct.conf` | `DIRECT` | Residence-country local services (Malaysia), WhatsApp, Apple, Microsoft system services |
| `rules/reject.conf` | `REJECT` | Ad / tracking domains, Douyin ad SDK (hand-maintained) |
| `rules/reject-h2y.conf` | `REJECT` | Imported h2y Shadowrocket-ADBlock-Rules ad list, 16227 rules, upstream build 2021-03-29 — third-party, kept separate from `reject.conf`; disable its `RULE-SET` line first if a site/app breaks |
| `rules/ai.conf` | `AI` | OpenAI, Claude, Gemini (narrow rules), Copilot, Perplexity, Grok, etc. |
| `rules/us.conf` | `School` (US by default) | Microsoft 365 mail + sign-in, US colleges (jjc.edu, lanecc.edu, northampton.edu), Duo MFA — must leave from a US IP or Microsoft revokes the session |
| `rules/aws.conf` | `School` (US by default) | AWS signup/console domains only (trimmed from v2fly `data/aws`; no cloudfront.net/DNS domains) — signup must stay on one fixed US IP |
| `rules/china.conf` | `China` | Mainland services geo-blocked or degraded abroad (Bilibili, iQiyi, Youku, Tencent Video, NetEase Cloud Music, Mango TV, CCTV, Weibo, Zhihu, Xiaohongshu...) |
| `rules/douyin.conf` | `China` | Douyin API + video CDN (`amemv.com`, `douyinvod.com`, `aweme.snssdk.com`) — Douyin modifies IP, so these follow the China group |
| `rules/us-asn.conf` | — (not wired) | Optional, **not referenced by `surge.conf`**: 302 US residential-carrier ASNs as `IP-ASN` rules, converted from nanoip-org/residential-asn-dataset (CC BY 4.0, third-party — see [`NOTICE`](NOTICE)). `IP-ASN` matches the *destination* IP's ASN, not your exit node, and the source list contains false positives (e.g. AS212238 Datacamp hosting) — wire it in only with a deliberate policy choice |
| `rules/doh-block.conf` | — (not wired) | Optional, **not referenced by `surge.conf`**: 210 public DoH server hosts as exact `DOMAIN` rules, converted from blogkkc/doh-list (fork of MohamedElashri/doh-list, MIT, third-party — see [`NOTICE`](NOTICE)), excluding the owner's own DoH providers (cloudflare-dns.com, dns.google, 8888.google, dns.alidns.com, freedns.controld.com). Wire it with `REJECT` after `reject-h2y.conf` to stop apps bypassing DNS filtering via their own DoH |

Telegram, TikTok, Netflix, Disney+ and X are intentionally **not** listed
anywhere: they fall through to the profile's last rule, `FINAL,DIRECT`.

YouTube and Spotify are intentionally **not** listed yet.

## Modules (`modules/`)

Optional Surge modules that can be installed individually via URL (Modules → Install New Module):

| Module | MITM | What it does | Raw URL |
| --- | --- | --- | --- |
| `modules/httpdns-guard.sgmodule` | No | Blocks common cloud and app built-in HTTPDNS endpoints so apps cannot bypass Surge DNS routing. Supports arguments `reject_mode`, `block_app_dns`, `block_cloud_ip` (`REJECT` / `REJECT-DROP` / `DIRECT`). | `https://blogkkc.github.io/surge/modules/httpdns-guard.sgmodule` |
| `modules/douyin-no-ads.sgmodule` | Yes | Blocks Douyin live feed and Pangle ad endpoints via URL Rewrite. | `https://blogkkc.github.io/surge/modules/douyin-no-ads.sgmodule` |
| `modules/x-no-ads.sgmodule` | Yes | Filters promoted timeline entries on browser/PWA `x.com` via `modules/scripts/x-no-ads.js` (does not affect the native app due to certificate pinning). | `https://blogkkc.github.io/surge/modules/x-no-ads.sgmodule` |
| `modules/50duh.sgmodule` | Yes | 50度灰 unlock / ad cleanup, converted from a Quantumult X config by 彭于晏; scripts are not copied and still reference the original author's remote JS (see [`NOTICE`](NOTICE)). Disable other similar scripts while using it. | `https://blogkkc.github.io/surge/modules/50duh.sgmodule` |

> **MITM note:** `surge.conf` keeps `[MITM]` off by default. If you enable `douyin-no-ads.sgmodule`, `x-no-ads.sgmodule` or `50duh.sgmodule`, enable MITM and trust the Surge CA in the app.

## Rule format

One rule per line, no policy in the `.conf` files — the `RULE-SET` line in
`surge.conf` decides where a whole set goes:

```
DOMAIN-SUFFIX, example.com
DOMAIN, api.example.com
IP-CIDR, 1.2.3.0/24, no-resolve
```

- Prefer `DOMAIN-SUFFIX` for a whole service, `DOMAIN` when only one
  subdomain should move (e.g. `v.qq.com`, `music.163.com`, `gemini.google.com` — never pull
  all of `qq.com` / `google.com` in).
- A domain suffix may live in **only one** list. First match wins in Surge,
  and the profile order is: my-direct, reject, reject-h2y, ai, us, aws, china, douyin.

## Setup

1. This repo is public and published via GitHub Pages; `surge.conf`
   already points at the Pages URLs of the rule sets in `rules/`
   (`https://blogkkc.github.io/surge/rules/…`; raw GitHub URLs also work).
2. Add your proxy nodes: either paste node lines into `[Proxy]`, import
   share links in the app, or switch the `Nodes` group to your provider's
   Surge-format URL via `policy-path` (see the comments in `surge.conf`).
   **Never commit a real subscription URL or node credentials.**
3. In Surge for iOS: Profiles → Add → via URL →
   `https://blogkkc.github.io/surge/surge.conf`.
   The `#!MANAGED-CONFIG` header keeps the profile and all rule sets
   auto-updating (24h interval).

Rule updates propagate automatically: edit a `.conf` file, commit, and
Surge picks up the change within the update interval (or force-refresh from
the app).

## GeoIP database

`geoip/Country.mmdb` is a self-built GeoIP database containing only
**MY + US + CN** (about 1.1 MB; CN ~8.7k, MY ~1.1k, US ~40.7k merged
CIDRs). `surge.conf` loads it via `geoip-maxmind-url` and routes
`GEOIP,MY,DIRECT`, `GEOIP,US,DIRECT`, `GEOIP,CN,China` before
`FINAL,DIRECT` — any other IP returns no country. Sources, build
script and weekly auto-rebuild are documented in
[`geoip/README.md`](geoip/README.md).

## Maintenance

- Missed a domain? Check the app's activity log, add one line to the
  right list, commit. Git history is the changelog and the rollback.
- Site broke after a Reject change? Comment the line out with `#` first.
- `scripts/validate.py` (also run by GitHub Actions on every push)
  checks line format, cross-list duplicates, rules shadowed by an
  earlier `DOMAIN-SUFFIX`, `surge.conf` rule-set & GeoIP wiring, and
  `modules/*.sgmodule` headers, rule syntax, and local script paths:

```
python3 scripts/validate.py
```

## License

Original work in this repo is [MIT](LICENSE). The modules in
`modules/` are conversions of third-party work (zika / iZikaLi,
your98k, 彭于晏), `rules/reject-h2y.conf` is a converted third-party
ad-block list (h2y / Moshel),  `rules/us-asn.conf` is converted
from the nanoip-org residential ASN dataset (CC BY 4.0), and
`rules/doh-block.conf` is converted from MohamedElashri/doh-list
(MIT); none of
those are covered by the MIT License — see [`NOTICE`](NOTICE) for
sources and attribution.
