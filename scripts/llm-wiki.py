#!/usr/bin/env python3
"""Zero-dependency Notion LLM Wiki CLI wrapping official `ntn`."""

from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple

UUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}"
)
INDEX_HEADING_RE = re.compile(r"(?m)^##\s+Index\s*$")
NEXT_BOUNDARY_RE = re.compile(r"(?m)^(?:##\s+|<page\b)")

SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("notion_token", re.compile(r"\bntn_[A-Za-z0-9]{20,}\b")),
    ("notion_secret", re.compile(r"\bsecret_[A-Za-z0-9]{20,}\b")),
    ("api_sk_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("github_token", re.compile(r"\bgh[po]_[A-Za-z0-9]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("bearer_token", re.compile(r"\bBearer\s+[A-Za-z0-9._-]{20,}", re.IGNORECASE)),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----")),
]

SYSTEM_LOG_TITLES = {"Log", "Log Archive"}
DEFAULT_API_TIMEOUT = int(os.environ.get("LLM_WIKI_TIMEOUT", "45"))


def _load_notion_cli():
    script_dir = os.path.dirname(os.path.realpath(__file__))
    path = os.path.join(script_dir, "notion-cli.py")
    spec = importlib.util.spec_from_file_location("notion_cli_helper", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


_NCLI = _load_notion_cli()
normalize_notion_id = _NCLI.normalize_notion_id
load_notion_token = _NCLI.load_notion_token
rich_text_from_str = _NCLI.rich_text_from_str


def find_ntn_binary() -> Optional[str]:
    """Locate official Notion CLI (`ntn`) binary if installed."""
    found = shutil.which("ntn")
    if found:
        return found
    for candidate in (
        os.path.expanduser("~/.local/bin/ntn"),
        os.path.expanduser("~/.ntn/bin/ntn"),
    ):
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def _require_ntn_binary() -> str:
    ntn_bin = find_ntn_binary()
    if not ntn_bin:
        raise RuntimeError(
            "Official Notion CLI `ntn` not found in PATH or ~/.local/bin/ntn. "
            "Install via: NTN_INSTALL_DIR=\"$HOME/.local/bin\" curl -fsSL https://ntn.dev | bash"
        )
    return ntn_bin


def _build_ntn_env() -> Dict[str, str]:
    env = os.environ.copy()
    if not env.get("NOTION_API_TOKEN"):
        tok, _ = load_notion_token()
        if tok:
            env["NOTION_API_TOKEN"] = tok
    return env


def check_no_secrets(text: str) -> None:
    """Reject accidental secret material before any Notion write (never logs secret value)."""
    if not text:
        return
    for rule_name, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            raise ValueError(
                f"Secret-leak guard aborted write: matched `{rule_name}` (secret omitted)"
            )


def ntn_api(
    method: str,
    path: str,
    query_params: Optional[List[str]] = None,
    payload: Optional[Dict[str, Any]] = None,
    ntn_bin: Optional[str] = None,
) -> Dict[str, Any]:
    """Invoke `ntn api` with JSON payload file and check HTTP/API error responses."""
    bin_path = ntn_bin or _require_ntn_binary()
    upper_method = method.upper()
    cmd = [bin_path, "api", "-X", upper_method, path]
    if query_params:
        cmd.extend(query_params)

    env = _build_ntn_env()
    is_idempotent = upper_method == "GET" or (
        upper_method == "POST" and path.rstrip("/") == "/v1/search"
    )
    max_attempts = 2 if is_idempotent else 1
    tmp_json: Optional[str] = None
    try:
        if payload is not None:
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", encoding="utf-8", delete=False
            ) as tf:
                json.dump(payload, tf, ensure_ascii=False)
                tmp_json = tf.name
            cmd.extend(["-d", f"@{tmp_json}"])

        res: Optional[subprocess.CompletedProcess[str]] = None
        for attempt in range(max_attempts):
            try:
                res = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    check=False,
                    env=env,
                    timeout=DEFAULT_API_TIMEOUT,
                )
                break
            except subprocess.TimeoutExpired as exc:
                if attempt + 1 < max_attempts:
                    time.sleep(1)
                    continue
                raise RuntimeError(
                    f"ntn api {upper_method} {path} timed out after {DEFAULT_API_TIMEOUT}s"
                ) from exc

        assert res is not None
        stdout = (res.stdout or "").strip()
        stderr = (res.stderr or "").strip()
        if res.returncode != 0:
            raise RuntimeError(
                f"ntn api {upper_method} {path} failed (exit {res.returncode}): {stderr or stdout}"
            )
        if not stdout:
            return {}
        try:
            data = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"ntn api {upper_method} {path} returned non-JSON output: {stdout[:200]}"
            ) from exc
        if isinstance(data, dict) and data.get("object") == "error":
            raise RuntimeError(
                f"Notion API error ({data.get('status', '?')} {data.get('code', 'error')}): "
                f"{data.get('message', 'unknown error')}"
            )
        return data
    finally:
        if tmp_json and os.path.exists(tmp_json):
            os.unlink(tmp_json)


def _today_str() -> str:
    return dt.date.today().isoformat()


def _extract_title(page_obj: Dict[str, Any]) -> str:
    props = page_obj.get("properties") or {}
    for prop in props.values():
        if prop.get("type") == "title":
            return "".join(
                t.get("plain_text") or t.get("text", {}).get("content", "")
                for t in (prop.get("title") or [])
            )
    return ""


def _extract_parent_ref(page_obj: Dict[str, Any]) -> str:
    parent = page_obj.get("parent") or {}
    ptype = parent.get("type", "")
    pval = parent.get(ptype, "")
    return f"{ptype}:{pval}" if ptype else ""


def fetch_page_markdown(page_id: str, ntn_bin: Optional[str] = None) -> str:
    """Retrieve page markdown via `/v1/pages/{page_id}/markdown`."""
    res = ntn_api("GET", f"/v1/pages/{page_id}/markdown", ntn_bin=ntn_bin)
    return res.get("markdown") or ""


def list_child_pages(parent_id: str, ntn_bin: Optional[str] = None) -> List[Dict[str, str]]:
    """List direct child pages of a Notion page or block."""
    children: List[Dict[str, str]] = []
    cursor: Optional[str] = None
    while True:
        qp = ["page_size==100"] + ([f"start_cursor=={cursor}"] if cursor else [])
        res = ntn_api(
            "GET", f"/v1/blocks/{parent_id}/children", query_params=qp, ntn_bin=ntn_bin
        )
        for blk in res.get("results", []):
            if blk.get("type") == "child_page":
                children.append(
                    {
                        "id": normalize_notion_id(blk["id"]),
                        "title": (blk.get("child_page") or {}).get("title", ""),
                    }
                )
        if not res.get("has_more") or not res.get("next_cursor"):
            break
        cursor = res["next_cursor"]
    return children


def extract_index_section(markdown_text: str) -> Optional[Tuple[int, int, str]]:
    """Return (start_offset, end_offset, text) of the `## Index` section."""
    m = INDEX_HEADING_RE.search(markdown_text)
    if not m:
        return None
    start = m.start()
    rest_start = m.end()
    next_m = NEXT_BOUNDARY_RE.search(markdown_text, pos=rest_start)
    raw_end = next_m.start() if next_m else len(markdown_text)
    section = markdown_text[start:raw_end].rstrip("\n")
    return start, start + len(section), section


def build_updated_index_section(
    old_section: str,
    title: str,
    page_id: str,
    category: str,
    summary: str,
    date_str: str,
) -> str:
    """Update or append a bullet entry in `## Index` without disturbing other sections."""
    norm_id = normalize_notion_id(page_id)
    compact_summary = re.sub(r"\s+", " ", summary.strip()) or "compiled page"
    new_bullet = f"- **{title}** (`{norm_id}`) | {category} | {compact_summary} | updated: {date_str}"

    lines = old_section.splitlines()
    heading = lines[0] if lines else "## Index"
    kept: List[str] = []
    replaced = False

    for line in lines[1:]:
        s = line.strip()
        if not s:
            continue
        if "(no pages yet" in s:
            continue
        line_uuids = {normalize_notion_id(u) for u in UUID_RE.findall(line)}
        is_same_entry = norm_id in line_uuids or f"**{title}**" in line
        if is_same_entry:
            if not replaced:
                kept.append(new_bullet)
                replaced = True
            continue
        kept.append(line.rstrip())

    if not replaced:
        kept.append(new_bullet)

    return "\n".join([heading, "", *kept])


def _infer_metadata(md_text: str, category: Optional[str], summary: Optional[str]) -> Tuple[str, str]:
    inferred_cat = (category or "").strip()
    inferred_sum = (summary or "").strip()

    if not inferred_cat:
        m = re.search(r"(?im)^(?:\*\*)?Category(?:\*\*)?:\s*(.+?)\s*(?:\||$)", md_text)
        inferred_cat = m.group(1).strip(" `*") if m else "notes"

    if not inferred_sum:
        m = re.search(r"(?im)^(?:\*\*)?Summary(?:\*\*)?:\s*(.+)$", md_text)
        if m:
            inferred_sum = m.group(1).strip()
        else:
            for raw in md_text.splitlines():
                s = raw.strip()
                if (
                    not s
                    or s.startswith("#")
                    or s.startswith("**Category")
                    or s.startswith("Category:")
                    or s.startswith("**Updated")
                    or s.startswith("**Provenance")
                    or s == "---"
                ):
                    continue
                clean = re.sub(r"[`*_>#-]+", " ", s).strip()
                if clean:
                    inferred_sum = clean[:90]
                    break
    return inferred_cat or "notes", inferred_sum or "compiled page"


def _make_page_payload(
    parent_id: str,
    title: str,
    markdown_body: str,
    icon_emoji: Optional[str] = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "parent": {"type": "page_id", "page_id": parent_id},
        "properties": {"title": {"title": rich_text_from_str(title)}},
        "markdown": markdown_body,
    }
    if icon_emoji:
        payload["icon"] = {"type": "emoji", "emoji": icon_emoji}
    return payload


def _append_log_entry(
    log_page_id: str,
    op: str,
    title: str,
    actor: str = "",
    note: str = "",
    dry_run: bool = False,
    ntn_bin: Optional[str] = None,
) -> Dict[str, Any]:
    log_id = normalize_notion_id(log_page_id)
    parts = [f"[{_today_str()}] {op}", title.strip()]
    if actor.strip():
        parts.append(f"by {actor.strip()}")
    line = " | ".join(parts)
    if note.strip():
        line = f"{line} — {note.strip()}"

    check_no_secrets(line)
    if dry_run:
        return {"ok": True, "dry_run": True, "log_page_id": log_id, "line": line}

    ntn_api(
        "PATCH",
        f"/v1/blocks/{log_id}/children",
        payload={
            "children": [
                {
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {"rich_text": rich_text_from_str(line)},
                }
            ]
        },
        ntn_bin=ntn_bin,
    )
    return {"ok": True, "log_page_id": log_id, "line": line}


def cmd_doctor(_args: argparse.Namespace) -> int:
    ntn_bin = find_ntn_binary()
    if not ntn_bin:
        print(json.dumps({"ok": False, "error": "ntn binary not found"}))
        return 1

    env = _build_ntn_env()
    try:
        ver_res = subprocess.run(
            [ntn_bin, "--version"],
            capture_output=True,
            text=True,
            check=False,
            env=env,
            timeout=DEFAULT_API_TIMEOUT,
        )
        doc_res = subprocess.run(
            [ntn_bin, "doctor"],
            capture_output=True,
            text=True,
            check=False,
            env=env,
            timeout=DEFAULT_API_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        print(
            json.dumps(
                {
                    "ok": False,
                    "ntn_bin": ntn_bin,
                    "doctor_ok": False,
                    "error": f"ntn doctor timed out after {DEFAULT_API_TIMEOUT}s",
                },
                ensure_ascii=False,
            )
        )
        return 1
    version = (ver_res.stdout or ver_res.stderr).strip()
    doc_out = (doc_res.stdout or "") + "\n" + (doc_res.stderr or "")
    doctor_ok = doc_res.returncode == 0 and (
        "passed" in doc_out.lower() or "authenticated" in doc_out.lower()
    )
    out = {
        "ok": bool(ntn_bin and doctor_ok),
        "ntn_bin": ntn_bin,
        "version": version,
        "doctor_ok": doctor_ok,
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["ok"] else 1


def cmd_read(args: argparse.Namespace) -> int:
    page_id = normalize_notion_id(args.page)
    md = fetch_page_markdown(page_id)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(md.rstrip() + "\n")
        print(f"Wrote markdown ({len(md)} chars) to {args.out}")
    else:
        print(md)
    return 0


def cmd_tree(args: argparse.Namespace) -> int:
    space_id = normalize_notion_id(args.space)
    children = list_child_pages(space_id)
    if args.json:
        print(json.dumps(children, ensure_ascii=False, indent=2))
    else:
        for item in children:
            print(f"{item['id']} | {item['title']}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    res = ntn_api(
        "POST",
        "/v1/search",
        payload={
            "query": args.query,
            "page_size": args.limit,
            "filter": {"value": "page", "property": "object"},
        },
    )
    rows: List[Dict[str, str]] = []
    for item in res.get("results", []):
        rows.append(
            {
                "id": normalize_notion_id(item["id"]),
                "title": _extract_title(item),
                "parent": _extract_parent_ref(item),
                "url": item.get("url", ""),
            }
        )
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for r in rows:
            print(f"{r['id']} | {r['title']} | {r['parent']} | {r['url']}")
    return 0


def cmd_init_space(args: argparse.Namespace) -> int:
    hub_id = normalize_notion_id(args.parent)
    title = args.title.strip()
    owner = (args.owner or "Shared").strip()
    scope = (args.scope or "Compiled operational & domain wiki").strip()

    skeleton = (
        f"**Owner:** {owner} | **Scope:** {scope}\n\n"
        "## Index\n\n"
        "- (no pages yet — run `llm-wiki upsert` to add compiled pages)\n\n"
        "## Cross-Links\n\n"
        f"- Global Hub: `Bot LLM Wiki` (`{hub_id}`)\n\n"
        "## Subpages"
    )
    log_skeleton = (
        "# Chronological Wiki Log\n\n"
        "Append-only record of `ingest`, `query`, and `lint` operations."
    )
    check_no_secrets(title + "\n" + skeleton)

    if args.dry_run:
        print(
            json.dumps(
                {
                    "ok": True,
                    "dry_run": True,
                    "hub_id": hub_id,
                    "title": title,
                    "owner": owner,
                    "scope": scope,
                },
                ensure_ascii=False,
            )
        )
        return 0

    existing_spaces = list_child_pages(hub_id)
    found_space = next((c for c in existing_spaces if c["title"] == title), None)
    created_space = False
    if found_space:
        space_id = found_space["id"]
        space_obj = ntn_api("GET", f"/v1/pages/{space_id}")
        space_url = space_obj.get("url", "")
    else:
        created = ntn_api(
            "POST",
            "/v1/pages",
            payload=_make_page_payload(hub_id, title, skeleton, icon_emoji=args.icon),
        )
        space_id = normalize_notion_id(created["id"])
        space_url = created.get("url", "")
        created_space = True

    space_children = list_child_pages(space_id)
    found_log = next((c for c in space_children if c["title"] == "Log"), None)
    created_log = False
    if found_log:
        log_id = found_log["id"]
        log_obj = ntn_api("GET", f"/v1/pages/{log_id}")
        log_url = log_obj.get("url", "")
    else:
        created_log_obj = ntn_api(
            "POST",
            "/v1/pages",
            payload=_make_page_payload(space_id, "Log", log_skeleton, icon_emoji="📜"),
        )
        log_id = normalize_notion_id(created_log_obj["id"])
        log_url = created_log_obj.get("url", "")
        created_log = True

    print(
        json.dumps(
            {
                "ok": True,
                "space_id": space_id,
                "space_url": space_url,
                "log_id": log_id,
                "log_url": log_url,
                "created_space": created_space,
                "created_log": created_log,
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_upsert(args: argparse.Namespace) -> int:
    parent_id = normalize_notion_id(args.parent)
    title = args.title.strip()
    with open(args.file, "r", encoding="utf-8") as fh:
        md_content = fh.read()

    check_no_secrets(title + "\n" + md_content)
    category, summary = _infer_metadata(md_content, args.category, args.summary)

    if args.dry_run:
        print(
            json.dumps(
                {
                    "ok": True,
                    "dry_run": True,
                    "parent_id": parent_id,
                    "title": title,
                    "category": category,
                    "summary": summary,
                    "bytes": len(md_content.encode("utf-8")),
                },
                ensure_ascii=False,
            )
        )
        return 0

    siblings = list_child_pages(parent_id)
    existing = next((c for c in siblings if c["title"] == title), None)
    if existing:
        page_id = existing["id"]
        ntn_api(
            "PATCH",
            f"/v1/pages/{page_id}/markdown",
            payload={
                "type": "replace_content",
                "replace_content": {
                    "new_str": md_content,
                    "allow_deleting_content": False,
                },
            },
        )
        page_obj = ntn_api("GET", f"/v1/pages/{page_id}")
        page_url = page_obj.get("url", "")
        action = "updated"
    else:
        created = ntn_api(
            "POST",
            "/v1/pages",
            payload=_make_page_payload(parent_id, title, md_content, icon_emoji=args.icon),
        )
        page_id = normalize_notion_id(created["id"])
        page_url = created.get("url", "")
        action = "created"

    index_updated = False
    if args.index_page:
        index_id = normalize_notion_id(args.index_page)
        index_md = fetch_page_markdown(index_id)
        sec = extract_index_section(index_md)
        if sec is None:
            raise RuntimeError(f"Target index page {index_id} has no `## Index` section.")
        _, _, old_section = sec
        new_section = build_updated_index_section(
            old_section, title, page_id, category, summary, _today_str()
        )
        if new_section != old_section:
            ntn_api(
                "PATCH",
                f"/v1/pages/{index_id}/markdown",
                payload={
                    "type": "update_content",
                    "update_content": {
                        "allow_deleting_content": False,
                        "content_updates": [{"old_str": old_section, "new_str": new_section}],
                    },
                },
            )
            index_updated = True

    log_updated = False
    if args.log_page:
        _append_log_entry(
            args.log_page,
            "ingest",
            title,
            actor=args.actor or "",
            note=f"{action} ({page_id})",
            dry_run=False,
        )
        log_updated = True

    print(
        json.dumps(
            {
                "ok": True,
                "action": action,
                "page_id": page_id,
                "url": page_url,
                "index_updated": index_updated,
                "log_updated": log_updated,
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_patch(args: argparse.Namespace) -> int:
    page_id = normalize_notion_id(args.page)
    if args.old_file:
        with open(args.old_file, "r", encoding="utf-8") as fh:
            old_str = fh.read()
    elif args.old is not None:
        old_str = args.old
    else:
        raise ValueError("Provide --old or --old-file")

    if args.new_file:
        with open(args.new_file, "r", encoding="utf-8") as fh:
            new_str = fh.read()
    elif args.new is not None:
        new_str = args.new
    else:
        raise ValueError("Provide --new or --new-file")

    check_no_secrets(new_str)
    payload = {
        "type": "update_content",
        "update_content": {
            "allow_deleting_content": False,
            "content_updates": [
                {
                    "old_str": old_str,
                    "new_str": new_str,
                    "replace_all_matches": bool(args.replace_all),
                }
            ],
        },
    }
    if args.dry_run:
        print(json.dumps({"ok": True, "dry_run": True, "page_id": page_id, "payload": payload}))
        return 0

    res = ntn_api("PATCH", f"/v1/pages/{page_id}/markdown", payload=payload)
    print(
        json.dumps(
            {
                "ok": True,
                "page_id": page_id,
                "warnings": res.get("warnings", []),
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    res = _append_log_entry(
        args.log_page,
        args.op,
        args.title,
        actor=args.actor or "",
        note=args.note or "",
        dry_run=args.dry_run,
    )
    print(json.dumps(res, ensure_ascii=False))
    return 0


def cmd_lint(args: argparse.Namespace) -> int:
    space_id = normalize_notion_id(args.space)
    children = list_child_pages(space_id)
    md = fetch_page_markdown(space_id)
    sec = extract_index_section(md)
    index_text = sec[2] if sec else ""

    child_by_id = {c["id"]: c["title"] for c in children}
    title_counts = Counter(c["title"] for c in children)
    duplicate_titles = sorted(t for t, cnt in title_counts.items() if cnt > 1)
    has_log_page = any(c["title"] == "Log" for c in children)

    indexed_ids = {normalize_notion_id(u) for u in UUID_RE.findall(index_text)}
    orphan_pages = [
        c
        for c in children
        if c["title"] not in SYSTEM_LOG_TITLES and c["id"] not in indexed_ids
    ]
    broken_index_ids = sorted(uid for uid in indexed_ids if uid not in child_by_id)

    clean = bool(
        has_log_page
        and not orphan_pages
        and not broken_index_ids
        and not duplicate_titles
        and sec is not None
    )
    report = {
        "ok": clean,
        "space_id": space_id,
        "has_index_section": sec is not None,
        "has_log_page": has_log_page,
        "child_page_count": len(children),
        "indexed_count": len(indexed_ids),
        "orphan_pages": orphan_pages,
        "broken_index_ids": broken_index_ids,
        "duplicate_titles": duplicate_titles,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if clean else "FAIL"
        print(
            f"[{status}] space={space_id} children={len(children)} indexed={len(indexed_ids)} "
            f"log={has_log_page} orphans={len(orphan_pages)} broken={len(broken_index_ids)} "
            f"dups={len(duplicate_titles)}"
        )
        for o in orphan_pages:
            print(f"  orphan: {o['id']} | {o['title']}")
        for b in broken_index_ids:
            print(f"  broken_index_id: {b}")
        for d in duplicate_titles:
            print(f"  duplicate_title: {d}")
    return 0 if clean else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Notion-backed LLM Wiki CLI powered by official `ntn`."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check ntn CLI and Notion authentication")
    p_doc.set_defaults(func=cmd_doctor)

    p_read = sub.add_parser("read", help="Read a Notion page as Markdown")
    p_read.add_argument("page", help="Notion page ID or URL")
    p_read.add_argument("--out", help="Write Markdown output to path")
    p_read.set_defaults(func=cmd_read)

    p_tree = sub.add_parser("tree", help="List direct child pages of a Space or Hub")
    p_tree.add_argument("space", help="Notion Space/Hub page ID or URL")
    p_tree.add_argument("--json", action="store_true", help="Emit JSON output")
    p_tree.set_defaults(func=cmd_tree)

    p_search = sub.add_parser("search", help="Search Notion pages by title")
    p_search.add_argument("query", help="Title query string")
    p_search.add_argument("--limit", type=int, default=20, help="Max results")
    p_search.add_argument("--json", action="store_true", help="Emit JSON output")
    p_search.set_defaults(func=cmd_search)

    p_init = sub.add_parser("init-space", help="Idempotently create a Wiki Space + Log page")
    p_init.add_argument("--parent", required=True, help="Global Hub Notion page ID or URL")
    p_init.add_argument("--title", required=True, help="Space page title")
    p_init.add_argument("--owner", help="Owning bot or group")
    p_init.add_argument("--scope", help="Concise scope description")
    p_init.add_argument("--icon", default="📚", help="Emoji icon for the Space page")
    p_init.add_argument("--dry-run", action="store_true", help="Validate without writing")
    p_init.set_defaults(func=cmd_init_space)

    p_up = sub.add_parser(
        "upsert", help="Create or update a compiled Wiki page and optionally sync Index/Log"
    )
    p_up.add_argument("--parent", required=True, help="Space Notion page ID or URL")
    p_up.add_argument("--title", required=True, help="Compiled page title")
    p_up.add_argument("--file", required=True, help="Path to Markdown content file")
    p_up.add_argument("--category", help="Wiki page category (architecture, decisions, pitfalls, ...)")
    p_up.add_argument("--summary", help="One-line summary for Index")
    p_up.add_argument("--index-page", help="Space Root page ID containing `## Index`")
    p_up.add_argument("--log-page", help="Space `Log` page ID to append an ingest entry")
    p_up.add_argument("--actor", help="Bot or author name for the Log entry")
    p_up.add_argument("--icon", default="📄", help="Emoji icon when creating a new page")
    p_up.add_argument("--dry-run", action="store_true", help="Validate without writing")
    p_up.set_defaults(func=cmd_upsert)

    p_patch = sub.add_parser("patch", help="Surgical markdown search-and-replace on a page")
    p_patch.add_argument("page", help="Notion page ID or URL")
    p_patch.add_argument("--old", help="Exact text to replace")
    p_patch.add_argument("--new", help="Replacement text")
    p_patch.add_argument("--old-file", help="File containing exact text to replace")
    p_patch.add_argument("--new-file", help="File containing replacement text")
    p_patch.add_argument("--replace-all", action="store_true", help="Replace all occurrences")
    p_patch.add_argument("--dry-run", action="store_true", help="Validate without writing")
    p_patch.set_defaults(func=cmd_patch)

    p_log = sub.add_parser("log", help="Append one chronological entry to a Space Log page")
    p_log.add_argument("log_page", help="Notion Log page ID or URL")
    p_log.add_argument("--op", choices=("ingest", "query", "lint", "rsi"), required=True)
    p_log.add_argument("--title", required=True, help="Target page or check title")
    p_log.add_argument("--actor", help="Bot or author name")
    p_log.add_argument("--note", help="Short context note")
    p_log.add_argument("--dry-run", action="store_true", help="Validate without writing")
    p_log.set_defaults(func=cmd_log)

    p_lint = sub.add_parser("lint", help="Check a Wiki Space for orphans, broken IDs, and Log health")
    p_lint.add_argument("space", help="Space Root Notion page ID or URL")
    p_lint.add_argument("--json", action="store_true", help="Emit JSON output")
    p_lint.set_defaults(func=cmd_lint)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
