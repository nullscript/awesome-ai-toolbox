#!/usr/bin/env python3
"""Run lightweight structural checks against the curated catalog."""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
MARKDOWN_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
TABLE_TOOL = re.compile(r"^\|\s*(?:⭐\s*)?\[([^\]]+)\]\((https?://[^)]+)\)\s*\|")


def main() -> int:
    text = README.read_text(encoding="utf-8")
    errors: list[str] = []

    tools: list[tuple[str, str]] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        match = TABLE_TOOL.match(line)
        if not match:
            continue
        name, url = match.groups()
        tools.append((name, url))
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc:
            errors.append(f"line {line_number}: tool URL must be a valid HTTPS URL: {url}")
        if any(term in url.lower() for term in ("utm_", "ref=", "affiliate")):
            errors.append(f"line {line_number}: tracking or affiliate parameter found: {url}")

    if not tools:
        errors.append("no catalog entries found")

    duplicate_names = [name for name, count in Counter(name.casefold() for name, _ in tools).items() if count > 1]
    duplicate_urls = [url for url, count in Counter(url.rstrip("/").casefold() for _, url in tools).items() if count > 1]
    if duplicate_names:
        errors.append(f"duplicate tool names: {', '.join(duplicate_names)}")
    if duplicate_urls:
        errors.append(f"duplicate tool URLs: {', '.join(duplicate_urls)}")

    for label, target in MARKDOWN_LINK.findall(text):
        if target.startswith(("http://", "https://", "#", "../../")):
            continue
        path = (ROOT / target.split("#", 1)[0]).resolve()
        if not path.exists():
            errors.append(f"missing local link target for {label!r}: {target}")

    if errors:
        print("Catalog checks failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"Catalog checks passed: {len(tools)} unique tools.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
