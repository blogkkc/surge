# GEOIP Database — MY + US + CN

Self-built Surge GeoIP database containing only Malaysia, the United
States and China. Any other IP returns no country.

File: `Country.mmdb`, MaxMind GeoLite2-Country format, Surge-ready.
About 1.1 MB: CN ~8.7k merged CIDRs, MY ~1.1k, US ~40.7k.

## Data sources

- CN IPv4: `17mon/china_ip_list`
- CN IPv6: `gaoyifan/china-operator-ip` (`china6.txt`)
- MY + US IPv4/IPv6: the APNIC, ARIN, RIPE NCC and LACNIC delegated
  files, country code `MY` / `US`, status `allocated` / `assigned`.
  Several RIRs are read because MY/US holders also receive allocations
  from RIRs outside their region. AFRINIC is omitted on purpose: its
  delegated file has no MY/US records (checked 2026-12-13) and its
  server drops TLS connections from GitHub Actions runners.

Insert order is CN, then MY, then US: where a curated CN range overlaps
an RIR MY/US allocation, the RIR allocation wins.

## Use in Surge

`surge.conf` already points at this database:

```
[General]
geoip-maxmind-url = https://raw.githubusercontent.com/blogkkc/surge/main/geoip/Country.mmdb
disable-geoip-db-auto-update = false

[Rule]
GEOIP,MY,DIRECT
GEOIP,US,DIRECT
GEOIP,CN,China
FINAL,DIRECT
```

Malaysia and US IPs go direct, China IPs follow the China group
(DIRECT by default, switchable to CN/HK/TW nodes), and everything
else falls through to `FINAL,DIRECT`. Only domains listed in
`rules/*.conf` take a proxy path.

## Build locally

```bash
pip install mmdb_writer netaddr maxminddb
python3 geoip/build_geoip.py
```

The script downloads all sources itself, writes `geoip/Country.mmdb`,
and verifies sample IPs (CN / MY / US, IPv4 and IPv6) before exiting.

## Auto-update

`.github/workflows/geoip.yml` rebuilds the database every Sunday
00:00 UTC (and on manual dispatch), committing `Country.mmdb` only
when it changed.
