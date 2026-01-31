#!/usr/bin/env python3
"""
Split ChatGPT export `conversations.json` into one file per conversation.

Outputs:
- JSON (compact, easy to re-ingest)
- Markdown (easy to read / archive)
- Or both

Usage:
  python migration.py /path/to/conversations.json --out out_dir --format both

Notes:
- We flatten each conversation's message graph by sorting messages by their
  `create_time` (fallback to traversal order), which is a robust way to
  reconstruct the main thread for typical exports.
- System / tool messages are included but can be filtered with --hide-system/--hide-tool.
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

# ---------------------- helpers ----------------------

SAFE_CHARS = re.compile(r"[^A-Za-z0-9._ -]+")

def safe_filename(s: str, max_len: int = 120) -> str:
    s = s.strip() or "Untitled"
    s = s.replace("/", "-").replace("\\", "-")
    s = SAFE_CHARS.sub("_", s)
    s = re.sub(r"\s+", " ", s)
    return s[:max_len].strip()

def ts_to_date(ts: Optional[float]) -> str:
    if not ts:
        return "0000-00-00"
    try:
        return datetime.utcfromtimestamp(float(ts)).strftime("%Y-%m-%d")
    except Exception:
        return "0000-00-00"

def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def read_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def write_text(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

def write_json(path: str, obj: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

def normalize_role(role: Optional[str]) -> str:
    if not role:
        return "unknown"
    return role.lower()

# ---------------------- core extraction ----------------------

def extract_messages_from_mapping(mapping: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    The export stores a DAG of nodes under `mapping`.
    We collect all nodes that have a `message`, then sort by message.create_time.
    This yields a stable main-thread sequence for typical ChatGPT conversations.
    """
    msgs = []
    for node in mapping.values():
        msg = node.get("message")
        if not msg:
            continue

        # Skip empty shells (some 'assistant' nodes may carry tool plumbing)
        content = msg.get("content", {})
        role = normalize_role(msg.get("author", {}).get("role"))

        # Standard content formats in exports:
        # - {"content_type": "text", "parts": ["..."]}  (classic)
        # - {"content_type": "code", "text": "..."}     (tool logs or code blocks)
        text_parts = []
        if isinstance(content, dict):
            if content.get("content_type") == "text" and isinstance(content.get("parts"), list):
                text_parts = [str(p) for p in content.get("parts") if p is not None]
            elif content.get("content_type") == "code":
                # keep tool/code text too
                code_text = content.get("text")
                if code_text:
                    text_parts = [str(code_text)]
        else:
            # very old exports might be plain strings
            text_parts = [str(content)]

        text = "\n".join(text_parts).strip()

        msgs.append({
            "id": msg.get("id"),
            "role": role,
            "create_time": msg.get("create_time") or 0,
            "text": text,
            "raw": msg,  # keep original for completeness
        })

    # Sort by timestamp, then by id for stability
    msgs.sort(key=lambda m: (m["create_time"] or 0, m["id"] or ""))
    return msgs

def conversation_to_markdown(title: str,
                             created: Optional[float],
                             updated: Optional[float],
                             messages: List[Dict[str, Any]],
                             show_system: bool,
                             show_tool: bool) -> str:
    lines = []
    lines.append(f"# {title or 'Untitled'}")
    lines.append("")
    lines.append(f"*Created:* {ts_to_date(created)}")
    lines.append(f"*Updated:* {ts_to_date(updated)}")
    lines.append("")
    for m in messages:
        role = m["role"]
        if role == "system" and not show_system:
            continue
        if role in ("tool", "web.run") and not show_tool:
            continue
        stamp = ts_to_date(m.get("create_time"))
        header = f"**{role.upper()}** · {stamp}"
        lines.append(header)
        lines.append("")
        body = m["text"] or ""
        # fence code-looking blobs automatically
        lines.append(body if body else "_(empty)_")
        lines.append("\n---\n")
    return "\n".join(lines).strip() + "\n"

def conversation_to_compact_json(title: str,
                                 created: Optional[float],
                                 updated: Optional[float],
                                 messages: List[Dict[str, Any]],
                                 show_system: bool,
                                 show_tool: bool) -> Dict[str, Any]:
    filtered = []
    for m in messages:
        role = m["role"]
        if role == "system" and not show_system:
            continue
        if role in ("tool", "web.run") and not show_tool:
            continue
        filtered.append({
            "role": role,
            "create_time": m.get("create_time"),
            "text": m.get("text", ""),
        })
    return {
        "title": title or "Untitled",
        "create_time": created,
        "update_time": updated,
        "messages": filtered,
    }

# ---------------------- main ----------------------

def main():
    ap = argparse.ArgumentParser(description="Split ChatGPT conversations.json into one file per conversation.")
    ap.add_argument("export_json", help="Path to conversations.json")
    ap.add_argument("--out", default="exported_conversations", help="Output directory (default: exported_conversations)")
    ap.add_argument("--format", choices=["json", "md", "both"], default="both", help="Output format(s)")
    ap.add_argument("--hide-system", action="store_true", help="Hide system messages")
    ap.add_argument("--hide-tool", action="store_true", help="Hide tool/runner messages")
    ap.add_argument("--prefix-date", action="store_true", help="Prefix filenames with conversation creation date")
    args = ap.parse_args()

    data = read_json(args.export_json)

    if not isinstance(data, list):
        print("ERROR: Expected conversations.json to contain a list of conversations.", file=sys.stderr)
        sys.exit(1)

    ensure_dir(args.out)

    count = 0
    for conv in data:
        title = (conv.get("title") or "Untitled").strip()
        created = conv.get("create_time")
        updated = conv.get("update_time")
        mapping = conv.get("mapping") or {}

        # Extract & normalize messages
        messages = extract_messages_from_mapping(mapping)

        # Skip empty conversations
        if not messages and not title.strip():
            continue

        # Build filename
        date_prefix = ts_to_date(created) if args.prefix_date else ""
        base = safe_filename(f"{date_prefix + '_' if date_prefix else ''}{title}")
        out_base = os.path.join(args.out, base)

        # Write JSON?
        if args.format in ("json", "both"):
            compact = conversation_to_compact_json(
                title, created, updated, messages,
                show_system=not args.hide_system,
                show_tool=not args.hide_tool
            )
            write_json(out_base + ".json", compact)

        # Write Markdown?
        if args.format in ("md", "both"):
            md = conversation_to_markdown(
                title, created, updated, messages,
                show_system=not args.hide_system,
                show_tool=not args.hide_tool
            )
            write_text(out_base + ".md", md)

        count += 1

    print(f"Done. Wrote {count} conversation(s) to: {os.path.abspath(args.out)}")

if __name__ == "__main__":
    main()
