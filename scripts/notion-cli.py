#!/usr/bin/env python3
"""Zero-dependency REST CLI replacing heavy Notion MCP schemas."""

import argparse
import json
import os
import re
import stat
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
RICH_TEXT_LIMIT = 1900
BATCH_LIMIT = 100
DEFAULT_TOKEN_PATH = os.path.expanduser("~/.config/notion/token")
KEYCHAIN_SERVICE = "notion-integration-token"

NOTION_CODE_LANG_ALIASES = {
    "sh": "shell",
    "zsh": "bash",
    "shell": "bash",
    "bash": "bash",
    "py": "python",
    "python": "python",
    "python3": "python",
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "yml": "yaml",
    "yaml": "yaml",
    "json": "json",
    "md": "markdown",
    "markdown": "markdown",
    "sql": "sql",
    "go": "go",
    "rust": "rust",
    "html": "html",
    "css": "css",
    "diff": "diff",
    "plain": "plain text",
    "text": "plain text",
    "txt": "plain text",
}
NOTION_SUPPORTED_CODE_LANGS = {
    "bash", "c", "c++", "css", "diff", "docker", "go", "graphql", "html",
    "java", "javascript", "json", "kotlin", "markdown", "mermaid",
    "plain text", "python", "ruby", "rust", "scala", "shell", "sql",
    "swift", "typescript", "xml", "yaml",
}


class NotionAPIError(RuntimeError):
    """Raised when Notion REST API returns an error status."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(f"Notion API HTTP {status}: {message}")
        self.status = status
        self.message = message


def print_setup_instructions() -> None:
    """Print safe 3-step Notion token setup instructions (never prints secrets)."""
    print(
        "Notion Integration Token not found or unauthorized.\n"
        "Setup steps:\n"
        "  1. Create an Internal Integration at https://www.notion.so/profile/integrations\n"
        "  2. Save token cleanly: mkdir -p ~/.config/notion && "
        "(umask 077 && cat > ~/.config/notion/token)\n"
        "  3. Open target Notion pages (`团队与规则` / parent dashboard) -> ••• -> Connections -> add integration",
        file=sys.stderr,
    )


def load_notion_token() -> Tuple[Optional[str], Optional[str]]:
    """Load Notion integration token from env, 0600 file, or macOS Keychain."""
    for env_key in ("NOTION_API_TOKEN", "NOTION_TOKEN", "NOTION_API_KEY"):
        val = os.environ.get(env_key, "").strip()
        if val:
            return val, f"env:{env_key}"

    token_path = os.path.expanduser(
        os.environ.get("NOTION_TOKEN_FILE", "").strip() or DEFAULT_TOKEN_PATH
    )
    if os.path.isfile(token_path):
        st = os.stat(token_path)
        if st.st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            print(
                f"Warning: {token_path} has group/other permissions; run `chmod 600 {token_path}`",
                file=sys.stderr,
            )
        with open(token_path, "r", encoding="utf-8") as fh:
            val = fh.read().strip()
        if val:
            return val, f"file:{token_path}"

    if sys.platform == "darwin":
        try:
            res = subprocess.run(
                ["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"],
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip(), f"keychain:{KEYCHAIN_SERVICE}"
        except OSError:
            pass

    return None, None


def normalize_notion_id(raw: str) -> str:
    """Normalize a Notion URL, 32-char hex string, or UUID to hyphenated UUID."""
    text = (raw or "").strip()
    if not text:
        raise ValueError("Empty Notion ID or URL")
    base = text.split("?", 1)[0].split("#", 1)[0]
    matches = re.findall(
        r"[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}",
        base,
    )
    if not matches:
        raise ValueError(f"Could not extract a 32-hex Notion ID from: {raw}")
    hex_id = matches[-1].replace("-", "").lower()
    if len(hex_id) != 32:
        raise ValueError(f"Invalid Notion UUID length in: {raw}")
    return f"{hex_id[:8]}-{hex_id[8:12]}-{hex_id[12:16]}-{hex_id[16:20]}-{hex_id[20:]}"


def rich_text_from_str(text: str) -> List[Dict[str, Any]]:
    """Split text into Notion rich_text chunks within 2000-char API limits."""
    if not text:
        return []
    return [
        {"type": "text", "text": {"content": text[i : i + RICH_TEXT_LIMIT]}}
        for i in range(0, len(text), RICH_TEXT_LIMIT)
    ]


def _make_text_block(block_type: str, text: str) -> Dict[str, Any]:
    return {
        "object": "block",
        "type": block_type,
        block_type: {"rich_text": rich_text_from_str(text)},
    }


def _normalize_code_lang(lang: str) -> str:
    cleaned = (lang or "").strip().lower()
    mapped = NOTION_CODE_LANG_ALIASES.get(cleaned, cleaned)
    return mapped if mapped in NOTION_SUPPORTED_CODE_LANGS else "plain text"


def markdown_to_blocks(md_text: str) -> List[Dict[str, Any]]:
    """Convert Markdown text into a flat list of Notion block objects."""
    lines = md_text.splitlines()
    blocks: List[Dict[str, Any]] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = _normalize_code_lang(stripped[3:])
            i += 1
            code_lines: List[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n and lines[i].strip().startswith("```"):
                i += 1
            blocks.append(
                {
                    "object": "block",
                    "type": "code",
                    "code": {
                        "rich_text": rich_text_from_str("\n".join(code_lines)),
                        "language": lang,
                    },
                }
            )
            continue

        # Horizontal divider
        if re.match(r"^(?:-{3,}|\*{3,}|_{3,})$", stripped):
            blocks.append({"object": "block", "type": "divider", "divider": {}})
            i += 1
            continue

        # Headings
        if stripped.startswith("### "):
            blocks.append(_make_text_block("heading_3", stripped[4:].strip()))
            i += 1
            continue
        if stripped.startswith("## "):
            blocks.append(_make_text_block("heading_2", stripped[3:].strip()))
            i += 1
            continue
        if stripped.startswith("# "):
            blocks.append(_make_text_block("heading_1", stripped[2:].strip()))
            i += 1
            continue

        # Blockquote (group consecutive quote lines)
        if stripped.startswith(">"):
            q_lines: List[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip()[1:].lstrip())
                i += 1
            blocks.append(_make_text_block("quote", "\n".join(q_lines)))
            continue

        # Bullet list
        bullet_m = re.match(r"^[-*]\s+(.*)$", stripped)
        if bullet_m:
            blocks.append(_make_text_block("bulleted_list_item", bullet_m.group(1).strip()))
            i += 1
            continue

        # Numbered list
        num_m = re.match(r"^\d+\.\s+(.*)$", stripped)
        if num_m:
            blocks.append(_make_text_block("numbered_list_item", num_m.group(1).strip()))
            i += 1
            continue

        # Markdown table block -> preserve alignment cleanly as code/markdown block
        if stripped.startswith("|") and "|" in stripped[1:]:
            tbl_lines: List[str] = []
            while i < n and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].rstrip())
                i += 1
            blocks.append(
                {
                    "object": "block",
                    "type": "code",
                    "code": {
                        "rich_text": rich_text_from_str("\n".join(tbl_lines)),
                        "language": "markdown",
                    },
                }
            )
            continue

        # Paragraph: join contiguous non-special lines
        para_lines: List[str] = []
        while i < n:
            cur = lines[i].strip()
            if (
                not cur
                or cur.startswith("```")
                or cur.startswith("#")
                or cur.startswith(">")
                or cur.startswith("|")
                or re.match(r"^(?:-{3,}|\*{3,}|_{3,})$", cur)
                or re.match(r"^[-*]\s+", cur)
                or re.match(r"^\d+\.\s+", cur)
            ):
                break
            para_lines.append(cur)
            i += 1
        blocks.append(_make_text_block("paragraph", " ".join(para_lines)))

    return blocks


def _extract_plain_text(rich_text: List[Dict[str, Any]]) -> str:
    return "".join(item.get("plain_text") or item.get("text", {}).get("content", "") for item in (rich_text or []))


def blocks_to_markdown(blocks: List[Dict[str, Any]], indent: int = 0) -> str:
    """Render Notion block objects cleanly as Markdown."""
    out: List[str] = []
    prefix = "  " * indent
    for blk in blocks:
        btype = blk.get("type", "")
        data = blk.get(btype) or {}
        text = _extract_plain_text(data.get("rich_text", []))

        if btype == "heading_1":
            out.append(f"{prefix}# {text}")
        elif btype == "heading_2":
            out.append(f"{prefix}## {text}")
        elif btype == "heading_3":
            out.append(f"{prefix}### {text}")
        elif btype == "bulleted_list_item":
            out.append(f"{prefix}- {text}")
        elif btype == "numbered_list_item":
            out.append(f"{prefix}1. {text}")
        elif btype == "to_do":
            mark = "x" if data.get("checked") else " "
            out.append(f"{prefix}- [{mark}] {text}")
        elif btype == "quote":
            out.append("\n".join(f"{prefix}> {qline}" for qline in (text.splitlines() or [""])))
        elif btype == "code":
            lang = data.get("language", "plain text")
            lang_tag = "" if lang == "plain text" else lang
            out.append(f"{prefix}```{lang_tag}\n{text}\n{prefix}```")
        elif btype == "divider":
            out.append(f"{prefix}---")
        elif btype == "callout":
            out.append(f"{prefix}> {text}")
        elif btype == "toggle":
            out.append(f"{prefix}▶ {text}")
        elif btype == "paragraph":
            if text:
                out.append(f"{prefix}{text}")

        children = blk.get("_children")
        if children:
            child_md = blocks_to_markdown(children, indent=indent + 1)
            if child_md:
                out.append(child_md)

    return "\n\n".join(out)


def notion_request(
    method: str,
    path: str,
    token: str,
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Send an authenticated Notion REST API request."""
    url = f"{NOTION_API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        msg = err_body
        try:
            parsed = json.loads(err_body)
            msg = parsed.get("message") or err_body
        except json.JSONDecodeError:
            pass
        raise NotionAPIError(exc.code, msg) from exc


def list_children(token: str, block_id: str) -> List[Dict[str, Any]]:
    """Paginate all direct children of a block or page."""
    results: List[Dict[str, Any]] = []
    cursor: Optional[str] = None
    while True:
        qs = f"?page_size=100" + (f"&start_cursor={cursor}" if cursor else "")
        res = notion_request("GET", f"/blocks/{block_id}/children{qs}", token)
        results.extend(res.get("results", []))
        if not res.get("has_more"):
            break
        cursor = res.get("next_cursor")
        if not cursor:
            break
    return results


def append_blocks_batched(
    token: str,
    block_id: str,
    blocks: List[Dict[str, Any]],
    after: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Append Notion blocks in <=100-block batches while preserving order."""
    created: List[Dict[str, Any]] = []
    cur_after = after
    for i in range(0, len(blocks), BATCH_LIMIT):
        chunk = blocks[i : i + BATCH_LIMIT]
        body: Dict[str, Any] = {"children": chunk}
        if cur_after:
            body["after"] = cur_after
        res = notion_request("PATCH", f"/blocks/{block_id}/children", token, body)
        batch_results = res.get("results", [])
        created.extend(batch_results)
        if cur_after and batch_results:
            cur_after = batch_results[-1].get("id")
    return created


def _page_title(page_obj: Dict[str, Any]) -> str:
    props = page_obj.get("properties") or {}
    for prop in props.values():
        if prop.get("type") == "title":
            return _extract_plain_text(prop.get("title", []))
    return ""


def _require_token() -> Tuple[str, str]:
    token, source = load_notion_token()
    if not token or not source:
        print_setup_instructions()
        sys.exit(1)
    return token, source


def cmd_doctor(_args: argparse.Namespace) -> int:
    token, source = _require_token()
    try:
        me = notion_request("GET", "/users/me", token)
    except NotionAPIError as exc:
        print(f"Token source ({source}) failed authentication: {exc}", file=sys.stderr)
        if exc.status in (401, 403):
            print_setup_instructions()
        return 1
    bot_info = me.get("bot") or {}
    ws_name = bot_info.get("workspace_name") or "(unknown workspace)"
    print(
        json.dumps(
            {
                "ok": True,
                "token_source": source,
                "bot_name": me.get("name"),
                "workspace": ws_name,
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_read(args: argparse.Namespace) -> int:
    token, _ = _require_token()
    page_id = normalize_notion_id(args.page)
    page = notion_request("GET", f"/pages/{page_id}", token)
    children = list_children(token, page_id)
    for blk in children:
        if blk.get("type") == "toggle" and blk.get("has_children"):
            blk["_children"] = list_children(token, blk["id"])
    title = _page_title(page)
    body = blocks_to_markdown(children)
    full_md = f"# {title}\n\n{body}".strip() if title else body
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(full_md + "\n")
        print(f"Wrote {len(children)} blocks to {args.out}")
    else:
        print(full_md)
    return 0


def cmd_append(args: argparse.Namespace) -> int:
    token, _ = _require_token()
    page_id = normalize_notion_id(args.page)
    with open(args.file, "r", encoding="utf-8") as fh:
        blocks = markdown_to_blocks(fh.read())
    if not blocks:
        print("No blocks parsed from input file; nothing appended.", file=sys.stderr)
        return 1
    created = append_blocks_batched(token, page_id, blocks)
    print(json.dumps({"ok": True, "page_id": page_id, "appended_blocks": len(created)}))
    return 0


def cmd_sync_section(args: argparse.Namespace) -> int:
    """Idempotent create-before-delete toggle section replacement."""
    token, _ = _require_token()
    page_id = normalize_notion_id(args.page)
    marker_tag = f"[orca-sync:{args.marker}]"
    with open(args.file, "r", encoding="utf-8") as fh:
        child_blocks = markdown_to_blocks(fh.read())
    if not child_blocks:
        print("Input Markdown produced 0 blocks; aborting sync.", file=sys.stderr)
        return 1

    existing = list_children(token, page_id)
    old_toggle_id: Optional[str] = None
    prev_block_id: Optional[str] = None
    for idx, blk in enumerate(existing):
        if blk.get("type") == "toggle":
            text = _extract_plain_text(blk.get("toggle", {}).get("rich_text", []))
            if marker_tag in text:
                old_toggle_id = blk["id"]
                prev_block_id = existing[idx - 1]["id"] if idx > 0 else None
                break

    first_batch = child_blocks[:95]
    remainder = child_blocks[95:]
    toggle_title = f"{args.title.strip()} {marker_tag}"
    toggle_block = {
        "object": "block",
        "type": "toggle",
        "toggle": {
            "rich_text": rich_text_from_str(toggle_title),
            "children": first_batch,
        },
    }
    created = append_blocks_batched(token, page_id, [toggle_block], after=prev_block_id)
    new_toggle_id = created[0]["id"]
    if remainder:
        append_blocks_batched(token, new_toggle_id, remainder)

    if old_toggle_id:
        notion_request("DELETE", f"/blocks/{old_toggle_id}", token)

    print(
        json.dumps(
            {
                "ok": True,
                "page_id": page_id,
                "toggle_id": new_toggle_id,
                "replaced_old_id": old_toggle_id,
                "block_count": len(child_blocks),
            }
        )
    )
    return 0


def cmd_create_page(args: argparse.Namespace) -> int:
    token, _ = _require_token()
    parent_id = normalize_notion_id(args.parent)
    with open(args.file, "r", encoding="utf-8") as fh:
        blocks = markdown_to_blocks(fh.read())

    if args.database:
        db = notion_request("GET", f"/databases/{parent_id}", token)
        title_prop = "Name"
        for name, schema in (db.get("properties") or {}).items():
            if schema.get("type") == "title":
                title_prop = name
                break
        parent_obj = {"type": "database_id", "database_id": parent_id}
        props_obj = {title_prop: {"title": rich_text_from_str(args.title)}}
    else:
        parent_obj = {"type": "page_id", "page_id": parent_id}
        props_obj = {"title": {"title": rich_text_from_str(args.title)}}

    initial = blocks[:BATCH_LIMIT]
    remainder = blocks[BATCH_LIMIT:]
    res = notion_request(
        "POST",
        "/pages",
        token,
        {"parent": parent_obj, "properties": props_obj, "children": initial},
    )
    new_page_id = res["id"]
    if remainder:
        append_blocks_batched(token, new_page_id, remainder)

    print(
        json.dumps(
            {
                "ok": True,
                "id": new_page_id,
                "url": res.get("url"),
                "block_count": len(blocks),
            }
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Lightweight Notion REST CLI (zero MCP schema overhead)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check token availability and Notion API auth")
    p_doc.set_defaults(func=cmd_doctor)

    p_read = sub.add_parser("read", help="Read a Notion page as Markdown")
    p_read.add_argument("page", help="Notion page ID or URL")
    p_read.add_argument("--out", help="Write Markdown output to path")
    p_read.set_defaults(func=cmd_read)

    p_app = sub.add_parser("append", help="Append Markdown blocks to a Notion page")
    p_app.add_argument("page", help="Notion page ID or URL")
    p_app.add_argument("--file", required=True, help="Input Markdown file")
    p_app.set_defaults(func=cmd_append)

    p_sync = sub.add_parser(
        "sync-section",
        help="Idempotently replace a marked toggle section (create-before-delete)",
    )
    p_sync.add_argument("page", help="Notion page ID or URL")
    p_sync.add_argument("--marker", required=True, help="Stable sync marker slug")
    p_sync.add_argument("--title", required=True, help="Heading text for the toggle")
    p_sync.add_argument("--file", required=True, help="Input Markdown file")
    p_sync.set_defaults(func=cmd_sync_section)

    p_cp = sub.add_parser("create-page", help="Create a child page or database row")
    p_cp.add_argument("--parent", required=True, help="Parent page or database ID/URL")
    p_cp.add_argument(
        "--database",
        action="store_true",
        help="Treat --parent as a Notion database ID",
    )
    p_cp.add_argument("--title", required=True, help="New page title")
    p_cp.add_argument("--file", required=True, help="Input Markdown file")
    p_cp.set_defaults(func=cmd_create_page)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, OSError, NotionAPIError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
