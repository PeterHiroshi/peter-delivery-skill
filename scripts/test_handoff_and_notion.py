#!/usr/bin/env python3
"""Unit tests for notion-cli.py and mirror-handoff.py."""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))


def load_module(filename: str, mod_name: str):
    path = os.path.join(SCRIPTS_DIR, filename)
    spec = importlib.util.spec_from_file_location(mod_name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


notion_cli = load_module("notion-cli.py", "notion_cli")
mirror_handoff = load_module("mirror-handoff.py", "mirror_handoff")


class NotionCliTests(unittest.TestCase):
    def test_normalize_notion_id_formats(self):
        expected = "41284fec-0de0-8140-a1a8-de6326fc4eda"
        self.assertEqual(
            notion_cli.normalize_notion_id("https://app.notion.com/p/41284fec0de08140a1a8de6326fc4eda"),
            expected,
        )
        self.assertEqual(
            notion_cli.normalize_notion_id("https://www.notion.so/my-ws/Team-Rules-41284fec0de08140a1a8de6326fc4eda?v=123"),
            expected,
        )
        self.assertEqual(
            notion_cli.normalize_notion_id("41284FEC0DE08140A1A8DE6326FC4EDA"),
            expected,
        )
        self.assertEqual(notion_cli.normalize_notion_id(expected), expected)
        with self.assertRaises(ValueError):
            notion_cli.normalize_notion_id("not-a-notion-id")

    def test_markdown_blocks_roundtrip_and_chunking(self):
        long_text = "x" * 4000
        md = (
            "# Title\n\n"
            "## Subhead\n\n"
            "### Minor\n\n"
            "- Bullet item\n"
            "1. Numbered item\n\n"
            "> Quote line 1\n"
            "> Quote line 2\n\n"
            "---\n\n"
            "```python\nprint('ok')\n```\n\n"
            f"{long_text}\n"
        )
        blocks = notion_cli.markdown_to_blocks(md)
        types = [b["type"] for b in blocks]
        self.assertEqual(
            types,
            [
                "heading_1",
                "heading_2",
                "heading_3",
                "bulleted_list_item",
                "numbered_list_item",
                "quote",
                "divider",
                "code",
                "paragraph",
            ],
        )
        para_chunks = blocks[-1]["paragraph"]["rich_text"]
        self.assertEqual(len(para_chunks), 3)
        self.assertTrue(all(len(c["text"]["content"]) <= 1900 for c in para_chunks))

        rendered = notion_cli.blocks_to_markdown(blocks)
        self.assertIn("# Title", rendered)
        self.assertIn("## Subhead", rendered)
        self.assertIn("### Minor", rendered)
        self.assertIn("- Bullet item", rendered)
        self.assertIn("1. Numbered item", rendered)
        self.assertIn("> Quote line 1\n> Quote line 2", rendered)
        self.assertIn("---", rendered)
        self.assertIn("```python\nprint('ok')\n```", rendered)
        self.assertIn(long_text, rendered)

    def test_sync_section_create_before_delete_and_after_placement(self):
        calls = []

        def fake_request(method, path, token, payload=None):
            calls.append((method, path, payload))
            if method == "GET" and path.startswith("/blocks/") and path.endswith("/children?page_size=100"):
                return {
                    "results": [
                        {"id": "blk-prev", "type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "Intro"}]}},
                        {
                            "id": "blk-old-toggle",
                            "type": "toggle",
                            "toggle": {"rich_text": [{"plain_text": "Old [orca-sync:test-sec]"}]},
                        },
                    ],
                    "has_more": False,
                }
            if method == "PATCH":
                return {"results": [{"id": "blk-new-toggle"}]}
            if method == "DELETE":
                return {"id": "blk-old-toggle", "archived": True}
            raise AssertionError(f"Unexpected call: {method} {path}")

        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as tf:
            for idx in range(100):
                tf.write(f"- Line {idx}\n")
            md_path = tf.name

        try:
            with (
                mock.patch.object(notion_cli, "load_notion_token", return_value=("secret_dummy", "env:NOTION_TOKEN")),
                mock.patch.object(notion_cli, "notion_request", side_effect=fake_request),
                contextlib.redirect_stdout(io.StringIO()) as out,
            ):
                rc = notion_cli.main(
                    [
                        "sync-section",
                        "41284fec0de08140a1a8de6326fc4eda",
                        "--marker",
                        "test-sec",
                        "--title",
                        "Updated Section",
                        "--file",
                        md_path,
                    ]
                )
            self.assertEqual(rc, 0)
            res = json.loads(out.getvalue())
            self.assertEqual(res["toggle_id"], "blk-new-toggle")
            self.assertEqual(res["replaced_old_id"], "blk-old-toggle")
            self.assertEqual(res["block_count"], 100)

            methods = [c[0] for c in calls]
            # GET children -> PATCH page (95 children, after=blk-prev) -> PATCH new_toggle (5 remaining) -> DELETE old
            self.assertEqual(methods, ["GET", "PATCH", "PATCH", "DELETE"])
            self.assertEqual(calls[1][2]["after"], "blk-prev")
            self.assertEqual(len(calls[1][2]["children"][0]["toggle"]["children"]), 95)
            self.assertEqual(calls[2][1], "/blocks/blk-new-toggle/children")
            self.assertEqual(len(calls[2][2]["children"]), 5)
            self.assertEqual(calls[3][1], "/blocks/blk-old-toggle")
        finally:
            os.unlink(md_path)

    def test_doctor_missing_token_exits_nonzero_with_guidance(self):
        with (
            mock.patch.object(notion_cli, "load_notion_token", return_value=(None, None)),
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            with self.assertRaises(SystemExit) as cm:
                notion_cli.main(["doctor"])
            self.assertEqual(cm.exception.code, 1)
        self.assertIn("Internal Integration", err.getvalue())
        self.assertIn("~/.config/notion/token", err.getvalue())
        self.assertNotIn("secret_", err.getvalue())

    def test_load_notion_api_token_env_priority(self):
        with mock.patch.dict(
            os.environ,
            {
                "NOTION_API_TOKEN": "ntn_primary",
                "NOTION_TOKEN": "secret_secondary",
                "NOTION_API_KEY": "secret_tertiary",
            },
            clear=False,
        ):
            tok, src = notion_cli.load_notion_token()
        self.assertEqual(tok, "ntn_primary")
        self.assertEqual(src, "env:NOTION_API_TOKEN")


class MirrorHandoffTests(unittest.TestCase):
    def test_parse_pr_target_variants(self):
        self.assertEqual(
            mirror_handoff.parse_pr_target("https://github.com/org/repo/pull/42"),
            ("org/repo", 42),
        )
        self.assertEqual(
            mirror_handoff.parse_pr_target("org/repo#99"),
            ("org/repo", 99),
        )
        self.assertEqual(
            mirror_handoff.parse_pr_target("15", repo_arg="org/repo"),
            ("org/repo", 15),
        )
        with mock.patch.object(
            subprocess,
            "run",
            return_value=subprocess.CompletedProcess(["gh"], 0, stdout="auto/repo\n", stderr=""),
        ):
            self.assertEqual(mirror_handoff.parse_pr_target("#7"), ("auto/repo", 7))

    def test_mirror_to_pr_post_vs_patch_and_paginated_json(self):
        state = {
            "stage": "REVIEW",
            "verdict": "READY_FOR_REVIEW",
            "progress_pct": 80,
            "head_sha": "abc1234",
            "review_round": 1,
        }
        rendered_body = mirror_handoff.build_pr_comment_body("slug-a", "# Handoff", state)
        self.assertIn("progress=`80%`", rendered_body)

        for raw_pct, expected in [
            (0, "progress=`0%`"),
            (100, "progress=`100%`"),
            (80.0, "progress=`80%`"),
            (33.5, "progress=`33.5%`"),
            ("80%", "progress=`80%`"),
            ("~80%", "progress=`~80%`"),
        ]:
            body = mirror_handoff.build_pr_comment_body(
                "slug-a", "# Handoff", {"stage": "DEV", "verdict": "IN_PROGRESS", "progress_pct": raw_pct}
            )
            self.assertIn(expected, body)

        for invalid_pct in [None, "", "   ", True, False, -1, 101, float("nan"), "abc"]:
            body = mirror_handoff.build_pr_comment_body(
                "slug-a", "# Handoff", {"stage": "DEV", "verdict": "IN_PROGRESS", "progress_pct": invalid_pct}
            )
            self.assertNotIn("progress=", body)

        # Case 1: marker absent across 2 paginated arrays -> POST
        calls_post = []

        def fake_run_post(cmd, capture_output=True, text=True, check=False):
            calls_post.append(cmd)
            if "GET" not in cmd and "-X" not in cmd:
                return subprocess.CompletedProcess(
                    cmd,
                    0,
                    stdout='[{"id": 1, "body": "unrelated"}][{"id": 2, "body": "other"}]',
                    stderr="",
                )
            return subprocess.CompletedProcess(cmd, 0, stdout='{"id": 3}', stderr="")

        with mock.patch.object(subprocess, "run", side_effect=fake_run_post):
            action = mirror_handoff.mirror_to_pr(
                "https://github.com/org/repo/pull/10", None, "slug-a", "# Handoff", state
            )
        self.assertEqual(action, "POST")
        self.assertIn("POST", calls_post[1])
        self.assertIn("repos/org/repo/issues/10/comments", calls_post[1])

        # Case 2: marker present -> PATCH
        calls_patch = []

        def fake_run_patch(cmd, capture_output=True, text=True, check=False):
            calls_patch.append(cmd)
            if "-X" not in cmd:
                return subprocess.CompletedProcess(
                    cmd,
                    0,
                    stdout='[{"id": 777, "body": "<!-- orca-handoff:slug-a -->\\nold"}]',
                    stderr="",
                )
            return subprocess.CompletedProcess(cmd, 0, stdout='{"id": 777}', stderr="")

        with mock.patch.object(subprocess, "run", side_effect=fake_run_patch):
            action2 = mirror_handoff.mirror_to_pr(
                "org/repo#10", None, "slug-a", "# Updated Handoff", state
            )
        self.assertEqual(action2, "PATCH")
        self.assertIn("PATCH", calls_patch[1])
        self.assertIn("repos/org/repo/issues/comments/777", calls_patch[1])

    def test_dry_run_orca_item_and_line_cap_warning(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            slug_dir = os.path.join(tmpdir, "my-task")
            os.makedirs(slug_dir)
            handoff_path = os.path.join(slug_dir, "HANDOFF.md")
            state_path = os.path.join(slug_dir, "state.json")
            with open(handoff_path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(f"line {i}" for i in range(125)) + "\n")
            with open(state_path, "w", encoding="utf-8") as fh:
                json.dump({"slug": "custom-slug", "stage": "DEV"}, fh)

            with (
                mock.patch.dict(os.environ, {"ORCA_CLI_COMMAND": "orca-test"}),
                contextlib.redirect_stdout(io.StringIO()) as out,
                contextlib.redirect_stderr(io.StringIO()) as err,
            ):
                rc = mirror_handoff.main(
                    ["--file", handoff_path, "--orca-item", "33", "--attach-state", "--pr", "org/repo#5", "--dry-run"]
                )
            self.assertEqual(rc, 0)
            self.assertIn("125 lines", err.getvalue())
            self.assertIn("Progress:", err.getvalue())
            self.assertIn("progress_pct", err.getvalue())
            stdout_text = out.getvalue()
            self.assertIn("orca-test bot item comment 33 --text-file", stdout_text)
            self.assertIn(f"--file {state_path}", stdout_text)
            self.assertIn("<!-- orca-handoff:custom-slug -->", stdout_text)

    def test_mirror_to_notion_prefers_ntn_then_falls_back_to_rest(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            handoff_path = os.path.join(tmpdir, "HANDOFF.md")
            with open(handoff_path, "w", encoding="utf-8") as fh:
                fh.write("# Handoff\n\n- Verified item\n")

            # Auto selects ntn when present
            with (
                mock.patch.object(mirror_handoff, "find_ntn_binary", return_value="/usr/local/bin/ntn"),
                contextlib.redirect_stdout(io.StringIO()) as out_ntn,
            ):
                backend = mirror_handoff.mirror_to_notion(
                    "https://app.notion.com/p/41284fec0de08140a1a8de6326fc4eda",
                    "slug-ntn",
                    handoff_path,
                    dry_run=True,
                )
            self.assertEqual(backend, "ntn")
            self.assertIn("Notion sync (ntn): /usr/local/bin/ntn api", out_ntn.getvalue())

            # Auto falls back to notion-cli.py when ntn is absent
            with (
                mock.patch.object(mirror_handoff, "find_ntn_binary", return_value=None),
                contextlib.redirect_stdout(io.StringIO()) as out_rest,
            ):
                backend2 = mirror_handoff.mirror_to_notion(
                    "https://app.notion.com/p/41284fec0de08140a1a8de6326fc4eda",
                    "slug-rest",
                    handoff_path,
                    dry_run=True,
                )
            self.assertEqual(backend2, "rest")
            self.assertIn("Notion sync (rest fallback):", out_rest.getvalue())


if __name__ == "__main__":
    unittest.main()
