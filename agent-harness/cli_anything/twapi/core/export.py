"""Export/rendering utilities for twapi CLI.

Handles exporting tweet data, user data, and search results
to various formats (JSON, CSV, plain text).
"""
import csv
import io
import json
from typing import Any

EXPORT_PRESETS = {
    "json": {"format": "json", "indent": 2},
    "jsonl": {"format": "jsonl"},
    "csv": {"format": "csv"},
    "text": {"format": "text"},
}


def render(data: Any, format: str = "json", indent: int = 2) -> str:
    """Render data to the specified format.

    Args:
        data: The data to render (dict, list, etc.)
        format: Output format - json, jsonl, csv, or text
        indent: JSON indent level (only for json format)

    Returns:
        Formatted string
    """
    if format == "json":
        return json.dumps(data, indent=indent, ensure_ascii=False)
    elif format == "jsonl":
        if isinstance(data, list):
            return "\n".join(json.dumps(item, ensure_ascii=False) for item in data)
        return json.dumps(data, ensure_ascii=False)
    elif format == "csv":
        return _render_csv(data)
    elif format == "text":
        return _render_text(data)
    else:
        raise ValueError(f"Unknown format: {format}")


def _render_csv(data: Any) -> str:
    """Render data as CSV."""
    if isinstance(data, dict):
        items = data.get("tweets", data.get("users", data.get("followers", [data])))
    elif isinstance(data, list):
        items = data
    else:
        items = [data]

    if not items:
        return ""

    output = io.StringIO()
    if isinstance(items[0], dict):
        writer = csv.DictWriter(output, fieldnames=items[0].keys())
        writer.writeheader()
        for item in items:
            flat = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v)
                    for k, v in item.items()}
            writer.writerow(flat)
    return output.getvalue()


def _render_text(data: Any) -> str:
    """Render data as human-readable text."""
    if isinstance(data, dict):
        lines = []
        for k, v in data.items():
            if isinstance(v, (dict, list)):
                lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
            else:
                lines.append(f"{k}: {v}")
        return "\n".join(lines)
    elif isinstance(data, list):
        return "\n---\n".join(_render_text(item) for item in data)
    return str(data)


def export_to_file(data: Any, path: str, format: str = "json", **kwargs) -> str:
    """Export data to a file.

    Args:
        data: Data to export
        path: Output file path
        format: Output format
        **kwargs: Additional format options

    Returns:
        The output file path
    """
    content = render(data, format=format, **kwargs)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path
