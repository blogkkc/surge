#!/usr/bin/env python3
"""Validate Surge .conf rule-set files: line format + cross-list duplicates.

Mirrors scripts/validate.py from the quantumult-x repo, adapted to Surge
rule-set syntax (no policy component allowed inside a rule set file).
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6",
         "IP-SUFFIX", "IP-ASN", "GEOIP", "PROCESS-NAME", "USER-AGENT",
         "URL-REGEX", "DEST-PORT", "SRC-IP-CIDR"}
# Options allowed as the third field of a rule-set line.
OPTIONS = {"no-resolve", "extended-matching"}
seen = {}
errors = []

for path in sorted((ROOT / "rules").glob("*.conf")):
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 2 or parts[0].upper() not in TYPES or not parts[1]:
            errors.append(f"{path.name}:{lineno}: bad line: {raw}")
            continue
        if parts[0].upper() == "FINAL":
            errors.append(f"{path.name}:{lineno}: FINAL is not allowed in a rule set")
            continue
        if len(parts) > 3 or any(p not in OPTIONS for p in parts[2:]):
            errors.append(f"{path.name}:{lineno}: bad options: {raw}")
            continue
        key = (parts[0].upper(), parts[1].lower())
        if key in seen:
            errors.append(f"{path.name}:{lineno}: duplicate of "
                          f"{seen[key]}: {line}")
        seen[key] = f"{path.name}:{lineno}"
        if not re.fullmatch(r"[A-Za-z0-9._\-/:*]+", parts[1]):
            errors.append(f"{path.name}:{lineno}: suspicious value: {parts[1]}")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"OK: {len(seen)} rules, no duplicates, format clean.")