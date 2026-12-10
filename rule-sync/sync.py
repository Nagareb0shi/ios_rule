#!/usr/bin/env python3
"""Validate, merge and compare MagicRule inputs before staging a release."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import subprocess
from tempfile import TemporaryDirectory

MAX = 2_000_000
NAME = re.compile(r"[A-Za-z0-9_]+")
SOURCE = re.compile(r"/data/_shared/artifacts/[A-Za-z0-9_-]+\.list")
RULE = re.compile(r"[A-Z][A-Z0-9-]*,[^,\s<>]+(?:,[^<>]*)?")


def parse(data):
    rules = []
    for i, line in enumerate(data.decode("utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith(("#", ";", "//")):
            continue
        if not RULE.fullmatch(line):
            raise ValueError(f"invalid rule syntax on line {i}")
        rules.append(line)
    if not rules:
        raise ValueError("empty rule list")
    return list(dict.fromkeys(rules))


def fetch(url):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc != "magicrule.pages.dev"
            or not SOURCE.fullmatch(parsed.path) or parsed.query or parsed.fragment):
        raise ValueError("source URL outside the configured MagicRule artifact endpoint")
    with TemporaryDirectory() as tmp:
        file = Path(tmp) / "download.list"
        result = subprocess.run(
            ["curl", "--fail", "--silent", "--show-error", "--max-time", "20",
             "--max-filesize", str(MAX), "--proto", "=https", "--output", str(file),
             "--write-out", "%{content_type}", url],
            capture_output=True, text=True,
        )
        if result.returncode:
            raise ValueError(result.stderr.strip() or f"curl exit {result.returncode}")
        if result.stdout.partition(";")[0].strip().lower() != "text/plain":
            raise ValueError("expected text/plain from source")
        data = file.read_bytes()
    if len(data) > MAX:
        raise ValueError("source exceeds maximum download size")
    return parse(data)


def snapshot(text):
    state = json.loads(text)
    for name, count in state.items():
        if not isinstance(count, int) or count < 1 or type(count) is bool:
            raise ValueError(f"invalid baseline: {name}")
    return state


def build(inventory, out, get=fetch):
    if not inventory or not isinstance(inventory, dict):
        raise ValueError("empty or invalid inventory")
    baseline = out / ".rule-source-counts.json"
    previous = snapshot(baseline.read_text(encoding="utf-8")) if baseline.exists() else {}
    current = dict(previous)
    changes, outputs = [], {}
    cache = {}
    for name, items in inventory.items():
        if not NAME.fullmatch(name) or not isinstance(items, list) or not items:
            raise ValueError(f"invalid output name or sources: {name}")
        merged = []
        for label, url in items:
            if not NAME.fullmatch(label):
                raise ValueError(f"invalid source label: {label}")
            if url not in cache:
                try:
                    cache[url] = get(url)
                except (OSError, ValueError) as exc:
                    raise ValueError(f"{name} / {label}: {exc}") from exc
            rows = cache[url]
            if not rows:
                raise ValueError(f"{name} / {label}: empty source")
            key = f"{name}/{label}"
            if key in previous and 2 * len(rows) <= previous[key]:
                raise ValueError(f"{key}: unusual shrink ({previous[key]} to {len(rows)})")
            current[key] = len(rows)
            merged.extend(rows)
        new = list(dict.fromkeys(merged))
        dest = out / f"{name}.list"
        old = parse(dest.read_bytes()) if dest.exists() else []
        if old == new:
            continue
        oldset, newset = set(old), set(new)
        added, removed = len(newset - oldset), len(oldset - newset)
        reordered = ([line for line in old if line in newset]
                     != [line for line in new if line in oldset])
        changes.append(f"- `{name}.list`: +{added} / -{removed}, total {len(new)}"
                       + ("; retained rules reordered" if reordered else ""))
        # Preserve provenance without treating metadata-only changes as rule changes.
        header = f"# NAME: {name}\n"
        header += "".join(f"# SOURCE ({label}): {url}\n" for label, url in items)
        outputs[dest] = header + "\n".join(new) + "\n"
    if not changes:
        return "No effective rule changes; no commit."
    out.mkdir(parents=True, exist_ok=True)
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    log = out / "CHANGELOG.md"
    prefix = log.read_text(encoding="utf-8") if log.exists() else "# Rule changes\n"
    report = "\n".join(changes)
    outputs[log] = f"{prefix.rstrip()}\n\n## {date}\n\n{report}\n"
    outputs[baseline] = json.dumps(current, sort_keys=True, indent=2) + "\n"
    for dest, content in outputs.items():
        dest.write_text(content, encoding="utf-8", newline="\n")
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--inventory", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    try:
        report = build(json.loads(args.inventory.read_text(encoding="utf-8")), args.output)
    except (OSError, ValueError) as error:
        cli.exit(2, f"Rules not published: {error}\n")
    print(report)


if __name__ == "__main__":
    main()
