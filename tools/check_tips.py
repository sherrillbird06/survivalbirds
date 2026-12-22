#!/usr/bin/env python3
"""Checks every loading tip in Config/Hints against the voice rule (SHEET: LOADING SCREENS)."""
import pathlib
import re
import sys

MAX_WORDS = 16
source = (pathlib.Path(__file__).parent.parent / "src/shared/Config/Hints.luau").read_text("utf-8")
# every quoted string inside a `tips = { ... }` block is a tip, however the block is laid out
STRING = r'"((?:[^"\\]|\\.)*)"'
blocks = re.findall(r"tips\s*=\s*\{((?:[^{}\"]|" + STRING + r")*)\}", source)
tips = [tip for block in blocks for tip in re.findall(STRING, block[0])]

failures = []
for tip in tips:
    if not tip.endswith(".") or re.search(r"[.!?]", tip[:-1]):
        failures.append(("not one sentence", tip))
    if re.search(r"[:;\-\u2013\u2014]", tip):
        failures.append(("colon or dash", tip))
    if len(tip.split()) > MAX_WORDS:
        failures.append((f"over {MAX_WORDS} words", tip))
    if " to " not in tip:
        failures.append(('not "do X to do Y"', tip))
if not tips:
    failures.append(("no tips found", ""))

for reason, tip in failures:
    print(f"FAIL {reason}: {tip}")
print(f"{len(tips)} tips, {len(failures)} failures, longest {max((len(t.split()) for t in tips), default=0)} words")
sys.exit(1 if failures else 0)
