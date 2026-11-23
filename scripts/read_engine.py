"""Print exact line ranges from a file inside the Task Hub container.

Line ranges are read through Python rather than sed/awk because the
ranges shift as the file is read, and quoting them inside an ssh command
is error-prone.
"""

import sys

path = sys.argv[1]
ranges = sys.argv[2:]

lines = open(path, encoding="utf-8").read().splitlines()
for spec in ranges:
    if "-" in spec:
        start, end = spec.split("-", 1)
    else:
        start = end = spec
    start, end = int(start), int(end)
    print(f"===== {path} lines {start}-{end} =====")
    for n in range(start, min(end, len(lines)) + 1):
        print(f"{n:5}  {lines[n - 1]}")
    print()
