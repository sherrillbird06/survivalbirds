#!/usr/bin/env python3
"""Checks every Field Manual line in Config/FieldManual against the voice rule (SHEET: LOADING SCREENS)."""
import pathlib
import re
import sys

MAX_WORDS = 16
source = (pathlib.Path(__file__).parent.parent / "src/shared/Config/FieldManual.luau").read_text("utf-8")
# every quoted string inside a `lines = { ... }` block is a line, however the block is laid out
STRING = r'"((?:[^"\\]|\\.)*)"'
blocks = re.findall(r"lines\s*=\s*\{((?:[^{}\"]|" + STRING + r")*)\}", source)
lines = [line for block in blocks for line in re.findall(STRING, block[0])]

failures = []
for line in lines:
    if not line.endswith(".") or re.search(r"[.!?]", line[:-1]):
        failures.append(("not one sentence", line))
    if re.search(r"[:;\-\u2013\u2014]", line):
        failures.append(("colon or dash", line))
    if len(line.split()) > MAX_WORDS:
        failures.append((f"over {MAX_WORDS} words", line))
if not lines:
    failures.append(("no lines found", ""))

for reason, line in failures:
    print(f"FAIL {reason}: {line}")
print(f"{len(lines)} lines, {len(failures)} failures, longest {max((len(t.split()) for t in lines), default=0)} words")
sys.exit(1 if failures else 0)
