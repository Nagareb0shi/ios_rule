#!/usr/bin/env python3
"""Preview changes between two local Shadowrocket rule lists. Never publishes."""
import argparse
import difflib
import re
import sys
from pathlib import Path

RULE = re.compile(r"[A-Z][A-Z0-9-]*,[^,\s]+(?:,.*)?")
BEFORE = "# Synthetic data\nDOMAIN,alpha.example\nDOMAIN,old.example\n"
AFTER = "# Synthetic data\nDOMAIN,alpha.example\nDOMAIN-SUFFIX,new.example\n"


def parse(text):
    result = []
    seen = set()
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("#", "//", ";")):
            continue
        if not RULE.fullmatch(line):
            raise ValueError(f"line {number}: expected a rule (TYPE,value)")
        if line not in seen:
            result.append(line)
            seen.add(line)
    if not result:
        raise ValueError("no effective rules; refusing to compare an empty list")
    return result


def preview(before, after):
    old, new = parse(before), parse(after)
    if old == new:
        return "No effective rule changes.\n"
    old_set, new_set = set(old), set(new)
    added = [line for line in new if line not in old_set]
    removed = [line for line in old if line not in new_set]
    reordered = ([line for line in old if line in new_set]
                 != [line for line in new if line in old_set])
    diff = "\n".join(difflib.unified_diff(
        old, new, fromfile="previous.list", tofile="candidate.list", lineterm=""))
    return (
        "# Rule change preview\n\n"
        f"- Added: {len(added)}\n- Removed: {len(removed)}\n"
        f"- Relative order of retained rules changed: {'yes' if reordered else 'no'}\n\n"
        f"````diff\n{diff}\n````\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", metavar="LIST")
    args = parser.parse_args()
    if len(args.paths) not in (0, 2):
        parser.error("supply either no arguments (synthetic demo) or two local files")
    try:
        inputs = [Path(p).read_text(encoding="utf-8-sig") for p in args.paths]
        sys.stdout.write(preview(*(inputs or [BEFORE, AFTER])))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Preview aborted: {exc}\n")


if __name__ == "__main__":
    main()
