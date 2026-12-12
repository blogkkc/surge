#!/usr/bin/env python3
"""One-off converter: QX .list files -> Surge .rules files.

Pulls the four rule sets from the quantumult-x repo and rewrites them to
Surge rule-set syntax:
  HOST-SUFFIX -> DOMAIN-SUFFIX
  HOST         -> DOMAIN
  force-policy -> RULE-SET policy wording in header comments
Nothing else changes: same domains, same order, same narrow-vs-suffix choices.
"""
import pathlib
import re
import urllib.request

BASE = "https://raw.githubusercontent.com/devkkchan/quantumult-x/main/rules"
OUT = pathlib.Path(__file__).resolve().parent.parent / "rules"

POLICY = {
    "Direct": ("force-policy=direct", "RULE-SET policy: DIRECT"),
    "Reject": ("force-policy=reject", "RULE-SET policy: REJECT"),
    "AI": ("force-policy=AI", "RULE-SET policy: AI"),
    "China": ("force-policy=China", "RULE-SET policy: China"),
}

for name, (old, new) in POLICY.items():
    text = urllib.request.urlopen(f"{BASE}/{name}.list", timeout=30).read().decode("utf-8")
    text = text.replace(old, new)
    text = re.sub(r"\bHOST-SUFFIX\b", "DOMAIN-SUFFIX", text)
    text = re.sub(r"\bHOST\b", "DOMAIN", text)
    text = text.replace(".list", ".rules")
    (OUT / f"{name}.rules").write_text(text, encoding="utf-8")
    print(f"rules/{name}.rules written")