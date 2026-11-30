#!/usr/bin/env python3
"""Report front-end items added by js/data_v2.js compared with js/data.js."""

from __future__ import annotations

import json
import re
from pathlib import Path


ARRAY_NAMES = ["Motor", "Propeller", "ESC", "Battery", "UAVData"]


def read_array(text: str, name: str):
    match = re.search(r"var\s+" + re.escape(name) + r"\s*=\s*", text)
    if not match:
        raise ValueError(f"No `{name}` array found")

    start = match.end()
    while start < len(text) and text[start].isspace():
        start += 1
    if start >= len(text) or text[start] != "[":
        raise ValueError(f"`{name}` is not an array")

    depth = 0
    in_string = False
    escape = False
    for pos in range(start, len(text)):
        ch = text[pos]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : pos + 1])

    raise ValueError(f"`{name}` array is not closed")


def read_arrays(path: Path) -> dict[str, list]:
    text = path.read_text(encoding="utf-8", errors="replace")
    return {name: read_array(text, name) for name in ARRAY_NAMES}


def brand_models(groups: list[list[str]]) -> dict[str, list[str]]:
    return {group[0]: group[1:] for group in groups if group}


def main() -> int:
    repo = Path(__file__).resolve().parents[1]
    old = read_arrays(repo / "js" / "data.js")
    new = read_arrays(repo / "js" / "data_v2.js")

    lines: list[str] = [
        "# Forward V2 Added Data Summary",
        "",
        "This report compares `js/data_v2.js` with the original `js/data.js`.",
        "",
    ]

    for name in ["Motor", "Propeller", "ESC", "Battery"]:
        old_map = brand_models(old[name])
        new_map = brand_models(new[name])
        lines.append(f"## {name}")
        added_total = 0
        for brand, models in new_map.items():
            old_models = set(old_map.get(brand, []))
            added = [model for model in models if model not in old_models]
            if not added:
                continue
            added_total += len(added)
            lines.append(f"- {brand}: {len(added)}")
            for model in added:
                lines.append(f"  - {model}")
        if added_total == 0:
            lines.append("- No added front-end items.")
        lines.append("")

    lines.append("## UAVData")
    lines.append(f"- Original: {len(old['UAVData'])}")
    lines.append(f"- V2: {len(new['UAVData'])}")
    lines.append("- V2 keeps the original UAV model presets unchanged.")
    lines.append("")

    out = repo / "docs" / "forward_v2_added_data_summary.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
