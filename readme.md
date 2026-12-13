# surge

Self-maintained Surge for iOS remote rule sets for an overseas (inbound / 回国) setup.
No third-party rule sets are used. Every domain here was added on purpose.

**This repo is the source of truth.** The lists were originally converted
from [`quantumult-x`](https://github.com/devkkchan/quantumult-x) (same lists,
same order, same narrow-vs-suffix choices; `HOST-SUFFIX` → `DOMAIN-SUFFIX`,
`HOST` → `DOMAIN`), but since 2026-12-12 they are maintained here directly
and the QX converter has been retired — edit `rules/*.conf`, do not
re-sync from the Quantumult X repo.

## Files

| File | Policy in Surge | What goes in it |
| --- | --- | --- |
| `rules/my-direct.conf` | `DIRECT` | Residence-country local services, Apple, Microsoft system services |
| `rules/reject.conf` | `REJECT` | Ad / tracking domains |
| `rules/ai.conf` | `AI` | OpenAI, Claude, Gemini (DOMAIN rules only), Copilot, Perplexity, Grok, etc. |
| `rules/us.conf` | `School` (US by default) | Microsoft 365 mail + sign-in, US colleges (jjc.edu, lanecc.edu, northampton.edu), Duo MFA — must leave from a US IP or Microsoft revokes the session |
| `rules/china.conf` | `China` | Mainland services geo-blocked or degraded abroad (Bilibili, iQiyi, Youku, Tencent Video, NetEase Cloud Music, Mango TV, CCTV, Weibo, Zhihu, Xiaohongshu...) |
| `rules/douyin.conf` | `China` | Douyin API + video CDN (amemv.com, douyinvod.com) — Douyin modifies IP, so these follow the China group |

Telegram, WhatsApp, TikTok, Netflix, Disney+ and X are intentionally
**not** listed anywhere: they fall through to the profile's last rule,
`FINAL,DIRECT`.

YouTube and Spotify are intentionally **not** listed yet.

## Rule format

One rule per line, no policy in the `.conf` files — the `RULE-SET` line in
`surge.conf` decides where a whole set goes:

```
DOMAIN-SUFFIX, example.com
DOMAIN, api.example.com
IP-CIDR, 1.2.3.0/24, no-resolve
```

- Prefer `DOMAIN-SUFFIX` for a whole service, `DOMAIN` when only one
  subdomain should move (e.g. `v.qq.com`, `music.163.com`,
  `gemini.google.com` — never pull all of `qq.com` / `google.com` in).
- A domain suffix may live in **only one** list. First match wins in Surge,
  and the profile order is: my-direct, reject, ai, us, china, douyin.

## Setup

1. This repo is public; `surge.conf` already points at the raw URLs of
   the rule sets in `rules/`.
2. Add your proxy nodes: either paste node lines into `[Proxy]`, import
   share links in the app, or switch the `Nodes` group to your provider's
   Surge-format URL via `policy-path` (see the comments in `surge.conf`).
   **Never commit a real subscription URL or node credentials.**
3. In Surge for iOS: Profiles → Add → via URL →
   `https://raw.githubusercontent.com/blogkkc/surge/main/surge.conf`.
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
  earlier `DOMAIN-SUFFIX`, that `surge.conf` references every list
  once, in profile order, and that the GeoIP URL/rules stay wired:

```
python3 scripts/validate.py
```
