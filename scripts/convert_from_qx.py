#!/usr/bin/env python3
"""One-off converter: QX .list files -> Surge .conf rule-set files.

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

# QX list name -> (Surge output filename, force-policy old wording, new wording)
POLICY = {
    "Direct": ("my-direct.conf", "force-policy=direct", "RULE-SET policy: DIRECT"),
    "Reject": ("reject.conf", "force-policy=reject", "RULE-SET policy: REJECT"),
    "AI": ("ai.conf", "force-policy=AI", "RULE-SET policy: AI"),
    "China": ("china.conf", "force-policy=China", "RULE-SET policy: China"),
}

for name, (out_name, old, new) in POLICY.items():
    text = urllib.request.urlopen(f"{BASE}/{name}.list", timeout=30).read().decode("utf-8")
    text = text.replace(old, new)
    text = re.sub(r"\bHOST-SUFFIX\b", "DOMAIN-SUFFIX", text)
    text = re.sub(r"\bHOST\b", "DOMAIN", text)
    # Header comment refers to the old .list name; point it at the new .conf name.
    text = text.replace(f"{name}.list", out_name)
    text = re.sub(r"\.list\b", ".conf", text)
    (OUT / out_name).write_text(text, encoding="utf-8")
    print(f"rules/{out_name} written")