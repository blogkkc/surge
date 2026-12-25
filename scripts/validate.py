#!/usr/bin/env python3
"""Validate Surge rule-set files, modules, and their wiring in surge.conf.

Checks:
  1. Line format: TYPE, value[, option] -- no policy inside a rule set.
  2. Exact duplicates across all lists.
  3. Shadowing in profile order (my-direct -> reject -> reject-h2y ->
     ai -> us -> china -> douyin):
     a rule that an earlier DOMAIN-SUFFIX already covers can never match,
     so it is an error. A narrow DOMAIN placed *before* a broader suffix
     in a later list is fine -- that is the intentional exception pattern
     (e.g. copilot.microsoft.com in ai.conf, sdkapp.uve.weibo.com in
     reject.conf before weibo.com in china.conf).
  4. surge.conf references every wired rules/*.conf exactly once, in
     profile order, via this repo's GitHub Pages URLs -- so a rename cannot
     silently break the managed profile. Sets in OPTIONAL_UNWIRED are
     format-checked only and must stay out of surge.conf.
  5. surge.conf points geoip-maxmind-url at this repo's
     geoip/Country.mmdb (MY+US+CN) and keeps the GEOIP rules
     MY,DIRECT / US,DIRECT / CN,China in that order before FINAL.
  6. modules/*.sgmodule have required headers (#!name, #!desc), valid
     [Rule] entries, and valid local script-path references.

Usage: python3 scripts/validate.py [repo-root]
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else \
    pathlib.Path(__file__).resolve().parent.parent
PROFILE_ORDER = ["my-direct.conf", "reject.conf", "reject-h2y.conf",
                 "ai.conf", "us.conf", "aws.conf",
                 "china.conf", "douyin.conf"]
# Optional rule sets kept in the repo but deliberately NOT wired into
# surge.conf. Their lines are still format/duplicate checked, but they
# do not count toward the profile rule total.
OPTIONAL_UNWIRED = ["us-asn.conf", "doh-block.conf"]
REPO_RAW_PREFIX = "https://blogkkc.github.io/surge/"
RAW_PREFIX = REPO_RAW_PREFIX + "rules/"
TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6",
         "IP-SUFFIX", "IP-ASN", "GEOIP", "PROCESS-NAME", "USER-AGENT",
         "URL-REGEX", "DEST-PORT", "SRC-IP-CIDR"}
OPTIONS = {"no-resolve", "extended-matching"}
MODULE_RULE_OPTIONS = OPTIONS | {"pre-matching"}

errors = []
seen = {}          # (type, value) -> "file:line"
earlier_suffixes = {}  # suffix -> "file:line", in profile order
rule_count = 0
optional_count = 0
module_count = 0



rules_dir = ROOT / "rules"
on_disk = sorted(p.name for p in rules_dir.glob("*.conf"))
for name in on_disk:
    if name not in PROFILE_ORDER and name not in OPTIONAL_UNWIRED:
        errors.append(f"rules/{name}: not in PROFILE_ORDER in validate.py; "
                      "add it there and to surge.conf, in matching order, "
                      "or list it in OPTIONAL_UNWIRED if deliberately "
                      "not wired into the profile")

for name in PROFILE_ORDER + OPTIONAL_UNWIRED:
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
        if name in OPTIONAL_UNWIRED:
            optional_count += 1
        else:
            rule_count += 1
        key = (rtype, value)
        duplicate = key in seen
        if duplicate:
            errors.append(f"{where}: duplicate of {seen[key]}: {line}")
        seen[key] = where
        if not duplicate and rtype in ("DOMAIN", "DOMAIN-SUFFIX"):
            # A rule is shadowed iff it or any parent domain is an
            # earlier DOMAIN-SUFFIX; check parents directly instead of
            # scanning every earlier suffix (reject-h2y.conf alone has
            # 16k+ suffixes, so the scan was quadratic).
            labels = value.split(".")
            for i in range(len(labels)):
                suffix = ".".join(labels[i:])
                if suffix in earlier_suffixes:
                    errors.append(
                        f"{where}: unreachable, already covered by "
                        f"DOMAIN-SUFFIX,{suffix} at "
                        f"{earlier_suffixes[suffix]}: {line}")
                    break
            if rtype == "DOMAIN-SUFFIX":
                earlier_suffixes[value] = where

# surge.conf must reference each list once, in profile order.
conf = ROOT / "surge.conf"
if conf.exists():
    conf_text = conf.read_text(encoding="utf-8")
    referenced = re.findall(
        r"^RULE-SET," + re.escape(RAW_PREFIX) + r"([A-Za-z0-9._-]+\.conf),",
        conf_text, flags=re.MULTILINE)
    if referenced != PROFILE_ORDER:
        errors.append(
            f"surge.conf: RULE-SET order {referenced} != profile order "
            f"{PROFILE_ORDER}")
    geoip_url = ("geoip-maxmind-url = https://blogkkc.github.io/"
                 "surge/geoip/Country.mmdb")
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

# Validate modules/*.sgmodule
modules_dir = ROOT / "modules"
if modules_dir.exists():
    for mod in sorted(modules_dir.glob("*.sgmodule")):
        module_count += 1
        text = mod.read_text(encoding="utf-8")
        lines = text.splitlines()
        has_name = any(l.startswith("#!name=") and l[7:].strip() for l in lines)
        has_desc = any(l.startswith("#!desc=") and l[7:].strip() for l in lines)
        if not has_name:
            errors.append(f"modules/{mod.name}: missing #!name= header")
        if not has_desc:
            errors.append(f"modules/{mod.name}: missing #!desc= header")

        section = None
        for lineno, raw in enumerate(lines, 1):
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith("//"):
                continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip()
                continue
            where = f"modules/{mod.name}:{lineno}"
            if section == "Rule":
                parts = [p.strip() for p in line.split(",")]
                if len(parts) < 3 or parts[0].upper() not in TYPES or not parts[1] or not parts[2]:
                    errors.append(f"{where}: bad module rule: {raw}")
                    continue
                if any(p not in MODULE_RULE_OPTIONS for p in parts[3:]):
                    errors.append(f"{where}: bad module rule options: {raw}")
            elif section == "Script":
                m = re.search(r"script-path=([^,\s]+)", line)
                if m and m.group(1).startswith(REPO_RAW_PREFIX):
                    rel = m.group(1)[len(REPO_RAW_PREFIX):]
                    if not (ROOT / rel).exists():
                        errors.append(f"{where}: missing referenced script: {rel}")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"OK: {rule_count} rules, {module_count} modules, no duplicates, "
      f"nothing shadowed, surge.conf wiring clean "
      f"(+{optional_count} optional unwired rules).")
