#!/usr/bin/env python3
"""Mirror HANDOFF.md to transparent human views (Orca Item, pinned GitHub PR comment, Notion)."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple


def parse_pr_target(pr_arg: str, repo_arg: Optional[str] = None) -> Tuple[str, int]:
    """Parse GitHub PR URL, owner/repo#num, or bare PR number into (owner/repo, number)."""
    raw = (pr_arg or "").strip()
    url_m = re.match(
        r"^https?://[^/]+/([^/\s]+/[^/\s]+)/pull/(\d+)(?:[/?#].*)?$",
        raw,
    )
    if url_m:
        return url_m.group(1), int(url_m.group(2))

    ref_m = re.match(r"^([^/\s#]+/[^/\s#]+)#(\d+)$", raw)
    if ref_m:
        return ref_m.group(1), int(ref_m.group(2))

    num_m = re.match(r"^#?(\d+)$", raw)
    if num_m:
        num = int(num_m.group(1))
        if repo_arg:
            return repo_arg.strip(), num
        res = subprocess.run(
            ["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0 or not res.stdout.strip():
            raise RuntimeError(
                f"Cannot resolve repo for bare PR #{num}; pass --repo <owner/repo> or full PR URL. "
                f"gh stderr: {res.stderr.strip()}"
            )
        return res.stdout.strip(), num

    raise ValueError(f"Unrecognized PR reference: {pr_arg}")


def _decode_json_stream(raw: str) -> List[Dict[str, Any]]:
    """Parse single or gh-paginated concatenated JSON arrays."""
    decoder = json.JSONDecoder()
    idx = 0
    length = len(raw)
    items: List[Dict[str, Any]] = []
    while idx < length:
        while idx < length and raw[idx].isspace():
            idx += 1
        if idx >= length:
            break
        obj, end_idx = decoder.raw_decode(raw, idx)
        if isinstance(obj, list):
            items.extend(obj)
        elif isinstance(obj, dict):
            items.append(obj)
        idx = end_idx
    return items


def build_pr_comment_body(
    slug: str,
    handoff_text: str,
    state_data: Optional[Dict[str, Any]] = None,
) -> str:
    """Build pinned PR comment body prefixed with stable HTML marker."""
    marker = f"<!-- orca-handoff:{slug} -->"
    parts = [marker, handoff_text.rstrip()]
    if state_data:
        parts.append(
            "\n---\n"
            f"_State (`state.json`): stage=`{state_data.get('stage')}` | "
            f"verdict=`{state_data.get('verdict')}` | "
            f"head_sha=`{state_data.get('head_sha')}` | "
            f"review_round=`{state_data.get('review_round')}`_"
        )
    return "\n".join(parts) + "\n"


def _run_checked(cmd: List[str], label: str) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(
            f"{label} failed (exit {res.returncode}): {(res.stderr or res.stdout).strip()}"
        )
    return res


def mirror_to_orca_item(
    item_id: str,
    handoff_path: str,
    orca_env: Optional[str] = None,
    attach_state_path: Optional[str] = None,
    dry_run: bool = False,
) -> List[str]:
    orca_bin = os.environ.get("ORCA_CLI_COMMAND") or "orca"
    cmd = [orca_bin, "bot", "item", "comment", str(item_id), "--text-file", handoff_path]
    if orca_env:
        cmd.extend(["--environment", orca_env])
    if attach_state_path:
        cmd.extend(["--file", attach_state_path])

    if dry_run:
        print(f"[dry-run] Orca Item: {' '.join(cmd)}")
        return cmd

    _run_checked(cmd, f"Orca item #{item_id} comment")
    print(f"[ok] Mirrored to Orca item #{item_id}")
    return cmd


def mirror_to_pr(
    pr_arg: str,
    repo_arg: Optional[str],
    slug: str,
    handoff_text: str,
    state_data: Optional[Dict[str, Any]],
    dry_run: bool = False,
) -> str:
    repo, pr_num = parse_pr_target(pr_arg, repo_arg)
    marker = f"<!-- orca-handoff:{slug} -->"
    body = build_pr_comment_body(slug, handoff_text, state_data)

    if dry_run:
        print(
            f"[dry-run] GitHub PR {repo}#{pr_num}: find marker `{marker}` and PATCH or POST "
            f"({len(body)} bytes)"
        )
        return "DRY_RUN"

    list_cmd = ["gh", "api", f"repos/{repo}/issues/{pr_num}/comments", "--paginate"]
    res = _run_checked(list_cmd, f"List PR comments for {repo}#{pr_num}")
    comments = _decode_json_stream(res.stdout)

    existing_id: Optional[int] = None
    for c in comments:
        if marker in (c.get("body") or ""):
            existing_id = c.get("id")
            break

    tmp_path: Optional[str] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", encoding="utf-8", delete=False
        ) as tf:
            tf.write(body)
            tmp_path = tf.name

        if existing_id is not None:
            api_cmd = [
                "gh",
                "api",
                "-X",
                "PATCH",
                f"repos/{repo}/issues/comments/{existing_id}",
                "-F",
                f"body=@{tmp_path}",
            ]
            _run_checked(api_cmd, f"Update pinned comment {existing_id} on {repo}#{pr_num}")
            print(f"[ok] Updated pinned PR comment {existing_id} on {repo}#{pr_num}")
            return "PATCH"

        api_cmd = [
            "gh",
            "api",
            "-X",
            "POST",
            f"repos/{repo}/issues/{pr_num}/comments",
            "-F",
            f"body=@{tmp_path}",
        ]
        _run_checked(api_cmd, f"Create pinned comment on {repo}#{pr_num}")
        print(f"[ok] Created pinned PR comment on {repo}#{pr_num}")
        return "POST"
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


def mirror_to_notion(
    page_arg: str,
    slug: str,
    handoff_path: str,
    title: Optional[str] = None,
    dry_run: bool = False,
) -> List[str]:
    script_dir = os.path.dirname(os.path.realpath(__file__))
    notion_cli = os.path.join(script_dir, "notion-cli.py")
    cmd = [
        sys.executable,
        notion_cli,
        "sync-section",
        page_arg,
        "--marker",
        f"handoff-{slug}",
        "--title",
        title or f"Handoff: {slug}",
        "--file",
        handoff_path,
    ]
    if dry_run:
        print(f"[dry-run] Notion sync: {' '.join(cmd)}")
        return cmd

    res = _run_checked(cmd, f"Notion sync-section on {page_arg}")
    print(f"[ok] Mirrored to Notion page ({res.stdout.strip()})")
    return cmd


def _resolve_slug_and_state(
    handoff_path: str,
    slug_arg: Optional[str],
    state_arg: Optional[str],
) -> Tuple[str, Optional[str], Optional[Dict[str, Any]]]:
    abs_handoff = os.path.abspath(handoff_path)
    state_path: Optional[str] = None
    if state_arg:
        state_path = os.path.abspath(state_arg)
    else:
        sibling = os.path.join(os.path.dirname(abs_handoff), "state.json")
        if os.path.isfile(sibling):
            state_path = sibling

    state_data: Optional[Dict[str, Any]] = None
    if state_path:
        with open(state_path, "r", encoding="utf-8") as fh:
            state_data = json.load(fh)

    slug = slug_arg
    if not slug and state_data and state_data.get("slug"):
        slug = str(state_data["slug"])
    if not slug:
        slug = os.path.basename(os.path.dirname(abs_handoff)) or "handoff"
    return slug, state_path, state_data


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Mirror HANDOFF.md to Orca Item, pinned GitHub PR comment, and/or Notion."
    )
    parser.add_argument("--file", required=True, help="Path to HANDOFF.md")
    parser.add_argument("--state", help="Optional path to state.json (auto-detected if sibling)")
    parser.add_argument("--slug", help="Stable task slug (defaults to state.json slug or dir name)")
    parser.add_argument("--orca-item", help="Mirror to an Orca Item ID")
    parser.add_argument("--orca-env", help="Optional Orca --environment selector")
    parser.add_argument(
        "--attach-state",
        action="store_true",
        help="Attach state.json when commenting on the Orca Item",
    )
    parser.add_argument("--pr", help="Mirror to ONE pinned GitHub PR comment (URL, owner/repo#n, or n)")
    parser.add_argument("--repo", help="GitHub owner/repo when --pr is a bare number")
    parser.add_argument("--notion-page", help="Mirror to a marked toggle section on a Notion page")
    parser.add_argument("--notion-title", help="Custom Notion toggle heading")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate inputs and print planned mirror actions without executing writes",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not any([args.orca_item, args.pr, args.notion_page]):
        print(
            "Error: specify at least one mirror target (--orca-item, --pr, or --notion-page).",
            file=sys.stderr,
        )
        return 1

    handoff_path = os.path.abspath(args.file)
    if not os.path.isfile(handoff_path):
        print(f"Error: HANDOFF file not found: {handoff_path}", file=sys.stderr)
        return 1

    with open(handoff_path, "r", encoding="utf-8") as fh:
        handoff_text = fh.read()
    line_count = len(handoff_text.splitlines())
    if line_count > 120:
        print(
            f"Warning: {handoff_path} has {line_count} lines (protocol cap is <= 120 lines).",
            file=sys.stderr,
        )

    try:
        slug, state_path, state_data = _resolve_slug_and_state(
            handoff_path, args.slug, args.state
        )
        if args.orca_item:
            mirror_to_orca_item(
                args.orca_item,
                handoff_path,
                orca_env=args.orca_env,
                attach_state_path=state_path if args.attach_state else None,
                dry_run=args.dry_run,
            )
        if args.pr:
            mirror_to_pr(
                args.pr,
                args.repo,
                slug,
                handoff_text,
                state_data,
                dry_run=args.dry_run,
            )
        if args.notion_page:
            mirror_to_notion(
                args.notion_page,
                slug,
                handoff_path,
                title=args.notion_title,
                dry_run=args.dry_run,
            )
    except (ValueError, OSError, json.JSONDecodeError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
