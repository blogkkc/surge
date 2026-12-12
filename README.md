# surge

Self-maintained Surge for iOS remote rule sets for an overseas (inbound / 回国) setup.
No third-party rule sets are used. Every domain here was added on purpose.

This repo mirrors the rule design of [`quantumult-x`](https://github.com/devkkchan/quantumult-x):
same lists, same order, same narrow-vs-suffix choices — only the syntax is Surge's
(`HOST-SUFFIX` → `DOMAIN-SUFFIX`, `HOST` → `DOMAIN`).

## Files

| File | Policy in Surge | What goes in it |
| --- | --- | --- |
| `rules/Direct.rules` | `DIRECT` | Residence-country local services, Apple, Microsoft |
| `rules/Reject.rules` | `REJECT` | Ad / tracking domains |
| `rules/China.rules` | `China` | Mainland services geo-blocked or degraded abroad (Bilibili, iQiyi, Youku, Tencent Video, NetEase Cloud Music, Mango TV, CCTV, Weibo, Zhihu, Xiaohongshu...) |
| `rules/AI.rules` | `AI` | OpenAI, Claude, Gemini (DOMAIN rules only), Copilot, Perplexity, Grok, etc. |

Telegram, WhatsApp, TikTok, Netflix, Disney+ and X are intentionally
**not** listed anywhere: they fall through to the profile's last rule,
`FINAL,DIRECT`.

YouTube and Spotify are intentionally **not** listed yet.

## Rule format

One rule per line, no policy in the `.rules` files — the `RULE-SET` line in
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
  and the profile order is: Direct, Reject, AI, China.

## Setup

1. This repo is public; `surge.conf` already points at the raw URLs below.
   `scripts/convert_from_qx.py` re-syncs the lists from the Quantumult X
   repo when they change there.
2. Add your proxy nodes: either paste node lines into `[Proxy]`, import
   share links in the app, or switch the `Nodes` group to your provider's
   Surge-format URL via `policy-path` (see the comments in `surge.conf`).
   **Never commit a real subscription URL or node credentials.**
3. In Surge for iOS: Profiles → Add → via URL →
   `https://raw.githubusercontent.com/devkkchan/surge/main/surge.conf`.
   The `#!MANAGED-CONFIG` header keeps the profile and all rule sets
   auto-updating (24h interval).

Rule updates propagate automatically: edit a `.rules` file, commit, and
Surge picks up the change within the update interval (or force-refresh from
the app).

## Maintenance

- Missed a domain? Check the app's activity log, add one line to the
  right list, commit. Git history is the changelog and the rollback.
- Site broke after a Reject change? Comment the line out with `#` first.
- `scripts/validate.py` (also run by GitHub Actions on every push)
  checks line format and cross-list duplicates:

```
python3 scripts/validate.py
```