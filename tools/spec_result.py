"""Checks the result the Studio spec run posted (scripts/studio/run_specs.luau): the file must exist,
be fresh, and report no failures. Prints the result; exits 1 if any spec failed or it's stale.

    python tools/spec_result.py <result file> [max age seconds, default 900]
"""

import os
import re
import sys
import time

path = sys.argv[1]
max_age = float(sys.argv[2]) if len(sys.argv) > 2 else 900.0
if not os.path.exists(path):
    print(f"no spec result at {path}: run scripts/studio/run_specs.luau in Studio first")
    sys.exit(1)
age = time.time() - os.path.getmtime(path)
text = open(path, encoding="utf-8").read().strip()
print(text)
if age > max_age:
    print(f"spec result is {age:.0f}s old (limit {max_age:.0f}s): run the specs again")
    sys.exit(1)
match = re.match(r"(\d+) passed, (\d+) failed", text)
if not match or int(match.group(2)) != 0 or int(match.group(1)) == 0:
    sys.exit(1)
