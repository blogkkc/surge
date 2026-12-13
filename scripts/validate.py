#!/usr/bin/env python3
"""Validate Surge rule-set files and their wiring in surge.conf.

Checks:
  1. Line format: TYPE, value[, option] -- no policy inside a rule set.
  2. Exact duplicates across all lists.
  3. Shadowing in profile order (my-direct -> reject -> ai -> us -> china -> douyin):
     a rule that an earlier DOMAIN-SUFFIX already covers can never match,
     so it is an error. A narrow DOMAIN placed *before* a broader suffix
     in a later list is fine -- that is the intentional exception pattern
     (e.g. copilot.microsoft.com in ai.conf, sdkapp.uve.weibo.com in
     reject.conf before weibo.com in china.conf).
  4. surge.conf references every rules/*.conf exactly once, in profile
     order, via this repo's raw URLs -- so a rename cannot silently
     break the managed profile.
  5. surge.conf points geoip-maxmind-url at this repo's
     geoip/Country.mmdb (MY+US+CN) and keeps the GEOIP rules
     MY,DIRECT / US,DIRECT / CN,China in that order before FINAL.

Usage: python3 scripts/validate.py [repo-root]
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else \
    pathlib.Path(__file__).resolve().parent.parent
PROFILE_ORDER = ["my-direct.conf", "reject.conf", "ai.conf", "us.conf",
                 "china.conf", "douyin.conf"]
RAW_PREFIX = "https://raw.githubusercontent.com/blogkkc/surge/main/rules/"
TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6",
         "IP-SUFFIX", "IP-ASN", "GEOIP", "PROCESS-NAME", "USER-AGENT",
         "URL-REGEX", "DEST-PORT", "SRC-IP-CIDR"}
OPTIONS = {"no-resolve", "extended-matching"}

errors = []
seen = {}          # (type, value) -> "file:line"
earlier_suffixes = []  # (suffix, "file:line") in profile order
rule_count = 0


def covered_by(value, suffix):
    return value == suffix or value.endswith("." + suffix)


rules_dir = ROOT / "rules"
on_disk = sorted(p.name for p in rules_dir.glob("*.conf"))
for name in on_disk:
    if name not in PROFILE_ORDER:
        errors.append(f"rules/{name}: not in PROFILE_ORDER in validate.py; "
                      "add it there and to surge.conf, in matching order")

for name in PROFILE_ORDER:
    path = rules_dir / name
    if not path.exists():
        errors.append(f"rules/{name}: missing")
        continue
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        where = f"{name}:{lineno}"
        parts = [p.strip() for p in line.split(",")]
        if parts[0].upper() == "FINAL":
            errors.append(f"{where}: FINAL is not allowed in a rule set")
            continue
        if len(parts) < 2 or parts[0].upper() not in TYPES or not parts[1]:
            errors.append(f"{where}: bad line: {raw}")
            continue
        if len(parts) > 3 or any(p not in OPTIONS for p in parts[2:]):
            errors.append(f"{where}: bad options: {raw}")
            continue
        rtype, value = parts[0].upper(), parts[1].lower()
        if not re.fullmatch(r"[A-Za-z0-9._\-/:*]+", parts[1]):
            errors.append(f"{where}: suspicious value: {parts[1]}")
            continue
        rule_count += 1
        key = (rtype, value)
        duplicate = key in seen
        if duplicate:
            errors.append(f"{where}: duplicate of {seen[key]}: {line}")
        seen[key] = where
        if not duplicate and rtype in ("DOMAIN", "DOMAIN-SUFFIX"):
            for suffix, swhere in earlier_suffixes:
                if covered_by(value, suffix):
                    errors.append(
                        f"{where}: unreachable, already covered by "
                        f"DOMAIN-SUFFIX,{suffix} at {swhere}: {line}")
                    break
            if rtype == "DOMAIN-SUFFIX":
                earlier_suffixes.append((value, where))

# surge.conf must reference each list once, in profile order.
conf = ROOT / "surge.conf"
if conf.exists():
    referenced = re.findall(
        r"^RULE-SET," + re.escape(RAW_PREFIX) + r"([A-Za-z0-9._-]+\.conf),",
        conf.read_text(encoding="utf-8"), flags=re.MULTILINE)
    if referenced != PROFILE_ORDER:
        errors.append(
            f"surge.conf: RULE-SET order {referenced} != profile order "
            f"{PROFILE_ORDER}")
    conf_text = conf.read_text(encoding="utf-8")
    geoip_url = ("geoip-maxmind-url = https://raw.githubusercontent.com/"
                 "blogkkc/surge/main/geoip/Country.mmdb")
    if geoip_url not in conf_text:
        errors.append("surge.conf: geoip-maxmind-url must point at "
                      "blogkkc/surge geoip/Country.mmdb")
    geoip_rules = re.findall(r"^GEOIP,([A-Z]{2}),([A-Za-z]+)",
                             conf_text, flags=re.MULTILINE)
    if geoip_rules != [("MY", "DIRECT"), ("US", "DIRECT"), ("CN", "China")]:
        errors.append(
            f"surge.conf: GEOIP rules {geoip_rules} != "
            "[MY,DIRECT / US,DIRECT / CN,China]")
    if not (ROOT / "geoip" / "Country.mmdb").exists():
        errors.append("geoip/Country.mmdb: missing")
else:
    errors.append("surge.conf: missing")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"OK: {rule_count} rules, no duplicates, nothing shadowed, "
      "surge.conf wiring clean.")
