#!/usr/bin/env python3
"""Unit tests for scripts/llm-wiki.py."""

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


def _load_llm_wiki():
    path = os.path.join(SCRIPTS_DIR, "llm-wiki.py")
    spec = importlib.util.spec_from_file_location("llm_wiki", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


llm_wiki = _load_llm_wiki()


class LlmWikiTests(unittest.TestCase):
    def test_secret_leak_guard_blocks_and_redacts(self):
        fake_ntn = "ntn_" + "A" * 24
        fake_sk = "sk-" + "B" * 24
        fake_gh = "ghp_" + "C" * 24
        fake_aws = "AKIA1234567890ABCDEF"
        fake_bearer = "Bearer " + "D" * 24
        for val, label in (
            (fake_ntn, "notion_token"),
            (fake_sk, "api_sk_key"),
            (fake_gh, "github_token"),
            (fake_aws, "aws_access_key"),
            (fake_bearer, "bearer_token"),
        ):
            with self.assertRaises(ValueError) as cm:
                llm_wiki.check_no_secrets(f"token={val}")
            msg = str(cm.exception)
            self.assertIn(label, msg)
            self.assertNotIn(val, msg)

        llm_wiki.check_no_secrets("Normal note referencing `ntn doctor` and Bearer [REDACTED].")

    def test_init_space_create_and_idempotent_reuse(self):
        hub_id = "40f84fec-0de0-816b-8677-fe31fb535e75"
        space_id = "11111111-1111-1111-1111-111111111111"
        log_id = "22222222-2222-2222-2222-222222222222"

        calls_create = []

        def fake_api_create(method, path, query_params=None, payload=None, ntn_bin=None):
            calls_create.append((method, path, payload))
            if method == "GET" and path.startswith(f"/v1/blocks/{hub_id}/children"):
                return {"results": [], "has_more": False}
            if method == "POST" and path == "/v1/pages" and payload["parent"]["page_id"] == hub_id:
                return {"id": space_id, "url": f"https://app.notion.com/p/{space_id}"}
            if method == "GET" and path.startswith(f"/v1/blocks/{space_id}/children"):
                return {"results": [], "has_more": False}
            if method == "POST" and path == "/v1/pages" and payload["parent"]["page_id"] == space_id:
                return {"id": log_id, "url": f"https://app.notion.com/p/{log_id}"}
            raise AssertionError(f"Unexpected API call: {method} {path}")

        with (
            mock.patch.object(llm_wiki, "ntn_api", side_effect=fake_api_create),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            rc = llm_wiki.main(
                [
                    "init-space",
                    "--parent",
                    hub_id,
                    "--title",
                    "Wiki · Test",
                    "--owner",
                    "Test Bot",
                    "--scope",
                    "Test scope",
                ]
            )
        self.assertEqual(rc, 0)
        res = json.loads(out.getvalue())
        self.assertTrue(res["created_space"])
        self.assertTrue(res["created_log"])
        self.assertEqual(res["space_id"], space_id)
        self.assertEqual(res["log_id"], log_id)

        def fake_api_reuse(method, path, query_params=None, payload=None, ntn_bin=None):
            if method == "GET" and path.startswith(f"/v1/blocks/{hub_id}/children"):
                return {
                    "results": [{"id": space_id, "type": "child_page", "child_page": {"title": "Wiki · Test"}}],
                    "has_more": False,
                }
            if method == "GET" and path == f"/v1/pages/{space_id}":
                return {"id": space_id, "url": f"https://app.notion.com/p/{space_id}"}
            if method == "GET" and path.startswith(f"/v1/blocks/{space_id}/children"):
                return {
                    "results": [{"id": log_id, "type": "child_page", "child_page": {"title": "Log"}}],
                    "has_more": False,
                }
            if method == "GET" and path == f"/v1/pages/{log_id}":
                return {"id": log_id, "url": f"https://app.notion.com/p/{log_id}"}
            raise AssertionError(f"Unexpected API call on reuse: {method} {path}")

        with (
            mock.patch.object(llm_wiki, "ntn_api", side_effect=fake_api_reuse),
            contextlib.redirect_stdout(io.StringIO()) as out2,
        ):
            rc2 = llm_wiki.main(["init-space", "--parent", hub_id, "--title", "Wiki · Test"])
        self.assertEqual(rc2, 0)
        res2 = json.loads(out2.getvalue())
        self.assertFalse(res2["created_space"])
        self.assertFalse(res2["created_log"])

    def test_upsert_create_and_surgical_index_preserves_subpage_tags(self):
        space_id = "11111111-1111-1111-1111-111111111111"
        page_id = "33333333-3333-3333-3333-333333333333"
        log_id = "22222222-2222-2222-2222-222222222222"

        space_md = (
            "**Owner:** Test | **Scope:** Demo\n\n"
            "## Index\n\n"
            "- (no pages yet — run `llm-wiki upsert` to add compiled pages)\n\n"
            "## Cross-Links\n\n"
            "- Global Hub: `Bot LLM Wiki` (`40f84fec-0de0-816b-8677-fe31fb535e75`)\n\n"
            "## Subpages\n"
            '<page url="https://app.notion.com/p/22222222222222222222222222222222">Log</page>'
        )

        calls = []

        def fake_api(method, path, query_params=None, payload=None, ntn_bin=None):
            calls.append((method, path, payload))
            if method == "GET" and path.startswith(f"/v1/blocks/{space_id}/children"):
                return {"results": [], "has_more": False}
            if method == "POST" and path == "/v1/pages":
                return {"id": page_id, "url": f"https://app.notion.com/p/{page_id}"}
            if method == "GET" and path == f"/v1/pages/{space_id}/markdown":
                return {"id": space_id, "markdown": space_md}
            if method == "PATCH" and path == f"/v1/pages/{space_id}/markdown":
                return {"id": space_id, "warnings": []}
            if method == "PATCH" and path == f"/v1/blocks/{log_id}/children":
                return {"results": [{"id": "blk-log-1"}]}
            raise AssertionError(f"Unexpected call: {method} {path}")

        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as tf:
            tf.write("**Category:** architecture\n\n# Fleet Topology\n\nDetails here.\n")
            md_path = tf.name

        try:
            with (
                mock.patch.object(llm_wiki, "ntn_api", side_effect=fake_api),
                contextlib.redirect_stdout(io.StringIO()) as out,
            ):
                rc = llm_wiki.main(
                    [
                        "upsert",
                        "--parent",
                        space_id,
                        "--title",
                        "Fleet Topology",
                        "--file",
                        md_path,
                        "--category",
                        "architecture",
                        "--summary",
                        "5-host topology",
                        "--index-page",
                        space_id,
                        "--log-page",
                        log_id,
                        "--actor",
                        "MacPro copilot",
                    ]
                )
            self.assertEqual(rc, 0)
            res = json.loads(out.getvalue())
            self.assertEqual(res["action"], "created")
            self.assertTrue(res["index_updated"])
            self.assertTrue(res["log_updated"])

            patch_index_call = [c for c in calls if c[1] == f"/v1/pages/{space_id}/markdown" and c[0] == "PATCH"][0]
            body = patch_index_call[2]
            self.assertEqual(body["type"], "update_content")
            self.assertFalse(body["update_content"]["allow_deleting_content"])
            update_op = body["update_content"]["content_updates"][0]
            self.assertNotIn("<page url=", update_op["old_str"])
            self.assertNotIn("(no pages yet", update_op["new_str"])
            self.assertIn(f"**Fleet Topology** (`{page_id}`) | architecture | 5-host topology", update_op["new_str"])
        finally:
            os.unlink(md_path)

    def test_upsert_existing_uses_replace_content_safe_and_patch_cmd(self):
        space_id = "11111111-1111-1111-1111-111111111111"
        page_id = "33333333-3333-3333-3333-333333333333"
        calls = []

        def fake_api(method, path, query_params=None, payload=None, ntn_bin=None):
            calls.append((method, path, payload))
            if method == "GET" and path.startswith(f"/v1/blocks/{space_id}/children"):
                return {
                    "results": [{"id": page_id, "type": "child_page", "child_page": {"title": "Existing Page"}}],
                    "has_more": False,
                }
            if method == "PATCH" and path == f"/v1/pages/{page_id}/markdown":
                return {"id": page_id, "warnings": []}
            if method == "GET" and path == f"/v1/pages/{page_id}":
                return {"id": page_id, "url": f"https://app.notion.com/p/{page_id}"}
            raise AssertionError(f"Unexpected call: {method} {path}")

        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as tf:
            tf.write("# Existing Page\n\nUpdated body.\n")
            md_path = tf.name

        try:
            with (
                mock.patch.object(llm_wiki, "ntn_api", side_effect=fake_api),
                contextlib.redirect_stdout(io.StringIO()) as out,
            ):
                rc = llm_wiki.main(
                    ["upsert", "--parent", space_id, "--title", "Existing Page", "--file", md_path]
                )
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out.getvalue())["action"], "updated")
            patch_call = [c for c in calls if c[0] == "PATCH"][0]
            self.assertEqual(patch_call[2]["type"], "replace_content")
            self.assertFalse(patch_call[2]["replace_content"]["allow_deleting_content"])

            with (
                mock.patch.object(llm_wiki, "ntn_api", side_effect=fake_api),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                rc_patch = llm_wiki.main(["patch", page_id, "--old", "A", "--new", "B"])
            self.assertEqual(rc_patch, 0)
            self.assertFalse(calls[-1][2]["update_content"]["allow_deleting_content"])
        finally:
            os.unlink(md_path)

    def test_lint_clean_orphan_and_broken_index(self):
        space_id = "11111111-1111-1111-1111-111111111111"
        log_id = "22222222-2222-2222-2222-222222222222"
        p1_id = "33333333-3333-3333-3333-333333333333"
        p2_id = "44444444-4444-4444-4444-444444444444"
        ghost_id = "99999999-9999-9999-9999-999999999999"

        children = [
            {"id": log_id, "type": "child_page", "child_page": {"title": "Log"}},
            {"id": p1_id, "type": "child_page", "child_page": {"title": "Page 1"}},
            {"id": p2_id, "type": "child_page", "child_page": {"title": "Page 2"}},
        ]

        # Clean case: both p1 and p2 indexed, Cross-Links hub ID ignored by Index-only scan
        clean_md = (
            "## Index\n\n"
            f"- **Page 1** (`{p1_id}`) | arch | ok | updated: 2026-12-07\n"
            f"- **Page 2** (`{p2_id}`) | arch | ok | updated: 2026-12-07\n\n"
            "## Cross-Links\n\n"
            "- Hub (`40f84fec-0de0-816b-8677-fe31fb535e75`)\n"
        )
        # Dirty case: p2 is orphan (even though <page url> tag exists below!), ghost_id in Index
        dirty_md = (
            "## Index\n\n"
            f"- **Page 1** (`{p1_id}`) | arch | ok | updated: 2026-12-07\n"
            f"- **Ghost** (`{ghost_id}`) | arch | gone | updated: 2026-12-07\n\n"
            "## Subpages\n"
            f'<page url="https://app.notion.com/p/{p2_id.replace("-", "")}">Page 2</page>\n'
        )

        def make_fake(md_val):
            def _api(method, path, query_params=None, payload=None, ntn_bin=None):
                if method == "GET" and path.startswith(f"/v1/blocks/{space_id}/children"):
                    return {"results": children, "has_more": False}
                if method == "GET" and path == f"/v1/pages/{space_id}/markdown":
                    return {"id": space_id, "markdown": md_val}
                raise AssertionError(f"Unexpected {method} {path}")

            return _api

        with (
            mock.patch.object(llm_wiki, "ntn_api", side_effect=make_fake(clean_md)),
            contextlib.redirect_stdout(io.StringIO()) as out_clean,
        ):
            rc_clean = llm_wiki.main(["lint", space_id, "--json"])
        self.assertEqual(rc_clean, 0)
        self.assertTrue(json.loads(out_clean.getvalue())["ok"])

        with (
            mock.patch.object(llm_wiki, "ntn_api", side_effect=make_fake(dirty_md)),
            contextlib.redirect_stdout(io.StringIO()) as out_dirty,
        ):
            rc_dirty = llm_wiki.main(["lint", space_id, "--json"])
        self.assertEqual(rc_dirty, 2)
        report = json.loads(out_dirty.getvalue())
        self.assertFalse(report["ok"])
        self.assertEqual([o["id"] for o in report["orphan_pages"]], [p2_id])
        self.assertEqual(report["broken_index_ids"], [ghost_id])

    def test_search_tree_and_dry_run(self):
        hub_id = "40f84fec-0de0-816b-8677-fe31fb535e75"

        def fake_api(method, path, query_params=None, payload=None, ntn_bin=None):
            if method == "POST" and path == "/v1/search":
                return {
                    "results": [
                        {
                            "id": hub_id,
                            "parent": {"type": "workspace", "workspace": True},
                            "properties": {"title": {"type": "title", "title": [{"plain_text": "Hub"}]}},
                            "url": "https://app.notion.com/p/hub",
                        }
                    ]
                }
            if method == "GET" and path.startswith(f"/v1/blocks/{hub_id}/children"):
                return {
                    "results": [{"id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "type": "child_page", "child_page": {"title": "Child"}}],
                    "has_more": False,
                }
            raise AssertionError(f"Unexpected {method} {path}")

        with (
            mock.patch.object(llm_wiki, "ntn_api", side_effect=fake_api),
            contextlib.redirect_stdout(io.StringIO()) as out_s,
        ):
            self.assertEqual(llm_wiki.main(["search", "Hub"]), 0)
        self.assertIn(f"{hub_id} | Hub", out_s.getvalue())

        with (
            mock.patch.object(llm_wiki, "ntn_api", side_effect=fake_api),
            contextlib.redirect_stdout(io.StringIO()) as out_t,
        ):
            self.assertEqual(llm_wiki.main(["tree", hub_id]), 0)
        self.assertIn("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa | Child", out_t.getvalue())

        with contextlib.redirect_stdout(io.StringIO()) as out_dry:
            rc_dry = llm_wiki.main(["log", hub_id, "--op", "query", "--title", "Check", "--dry-run"])
        self.assertEqual(rc_dry, 0)
        self.assertTrue(json.loads(out_dry.getvalue())["dry_run"])

    def test_ntn_api_timeout_retries_idempotent_only(self):
        get_calls = {"n": 0}

        def fake_get_run(cmd, **kwargs):
            get_calls["n"] += 1
            if get_calls["n"] == 1:
                raise subprocess.TimeoutExpired(cmd, timeout=kwargs.get("timeout", 45))
            return subprocess.CompletedProcess(cmd, 0, stdout='{"id": "ok-get"}', stderr="")

        with (
            mock.patch.object(llm_wiki, "_build_ntn_env", return_value={}),
            mock.patch.object(llm_wiki.subprocess, "run", side_effect=fake_get_run),
            mock.patch.object(llm_wiki.time, "sleep") as mock_sleep,
        ):
            res_get = llm_wiki.ntn_api("GET", "/v1/pages/abc", ntn_bin="/usr/bin/ntn")
        self.assertEqual(res_get["id"], "ok-get")
        self.assertEqual(get_calls["n"], 2)
        mock_sleep.assert_called_once_with(1)

        search_calls = {"n": 0}

        def fake_search_run(cmd, **kwargs):
            search_calls["n"] += 1
            if search_calls["n"] == 1:
                raise subprocess.TimeoutExpired(cmd, timeout=kwargs.get("timeout", 45))
            return subprocess.CompletedProcess(cmd, 0, stdout='{"results": []}', stderr="")

        with (
            mock.patch.object(llm_wiki, "_build_ntn_env", return_value={}),
            mock.patch.object(llm_wiki.subprocess, "run", side_effect=fake_search_run),
            mock.patch.object(llm_wiki.time, "sleep"),
        ):
            res_search = llm_wiki.ntn_api(
                "POST", "/v1/search", payload={"query": "x"}, ntn_bin="/usr/bin/ntn"
            )
        self.assertEqual(res_search, {"results": []})
        self.assertEqual(search_calls["n"], 2)

        post_calls = {"n": 0}

        def fake_post_run(cmd, **kwargs):
            post_calls["n"] += 1
            raise subprocess.TimeoutExpired(cmd, timeout=kwargs.get("timeout", 45))

        with (
            mock.patch.object(llm_wiki, "_build_ntn_env", return_value={}),
            mock.patch.object(llm_wiki.subprocess, "run", side_effect=fake_post_run),
            mock.patch.object(llm_wiki.time, "sleep") as mock_post_sleep,
        ):
            with self.assertRaises(RuntimeError) as cm:
                llm_wiki.ntn_api(
                    "POST", "/v1/pages", payload={"parent": {}}, ntn_bin="/usr/bin/ntn"
                )
        self.assertIn("timed out", str(cm.exception))
        self.assertEqual(post_calls["n"], 1)
        mock_post_sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
