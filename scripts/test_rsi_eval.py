#!/usr/bin/env python3
"""Unit tests for scripts/rsi-eval.py."""

from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import sqlite3
import tempfile
from typing import Any, Dict, Optional
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_rsi_eval():
    path = os.path.join(SCRIPTS_DIR, "rsi-eval.py")
    spec = importlib.util.spec_from_file_location("rsi_eval", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


rsi_eval = _load_rsi_eval()


def _write_bot(
    root: str,
    folder: str,
    name: str,
    agent: str,
    soul_text: str,
    memory_text: str = "- 2026-12-08 Wiki 42f84fec-0de0-8181-a385-f5016ffc4af3\n",
    bot_id: str = "bot-uuid-1",
    mcp_cfg: Optional[Dict[str, Any]] = None,
) -> str:
    bdir = os.path.join(root, folder)
    os.makedirs(bdir, exist_ok=True)
    with open(os.path.join(bdir, "bot.json"), "w", encoding="utf-8") as fh:
        json.dump({"id": bot_id, "name": name, "agent": agent}, fh)
    with open(os.path.join(bdir, "SOUL.md"), "w", encoding="utf-8") as fh:
        fh.write(soul_text)
    if memory_text is not None:
        with open(os.path.join(bdir, "MEMORY.md"), "w", encoding="utf-8") as fh:
            fh.write(memory_text)
    if mcp_cfg is not None:
        with open(os.path.join(bdir, "mcp_config.json"), "w", encoding="utf-8") as fh:
            json.dump(mcp_cfg, fh)
    return bdir


def _make_orchestration_db(db_path: str) -> None:
    now_str = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE bot_requests (message_id TEXT, from_bot_id TEXT, to_bot_id TEXT, depth INTEGER, created_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE worker_dispatches (dispatch_id TEXT, state TEXT, created_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE messages (body TEXT, created_at TEXT)"
    )
    conn.executemany(
        "INSERT INTO bot_requests VALUES (?, ?, ?, ?, ?)",
        [
            ("m1", "bot-a", "bot-b", 1, now_str),
            ("m2", "bot-b", "bot-c", 2, now_str),
            ("m3", "bot-c", "bot-d", 3, now_str),
        ],
    )
    conn.executemany(
        "INSERT INTO worker_dispatches VALUES (?, ?, ?)",
        [
            ("d1", "succeeded", now_str),
            ("d2", "succeeded", now_str),
            ("d3", "failed", now_str),
            ("d4", "running", now_str),
        ],
    )
    conn.executemany(
        "INSERT INTO messages VALUES (?, ?)",
        [
            ("short pointer\nline2", now_str),
            ("[FYI Standby] waiting", now_str),
            ("收到", now_str),
            ("\n".join(["line"] * 20), now_str),
        ],
    )
    conn.commit()
    conn.close()


class RsiEvalTests(unittest.TestCase):
    def test_transcript_parsing_additive_cache_and_two_strike_streaks(self):
        with tempfile.TemporaryDirectory() as tmp:
            tpath = os.path.join(tmp, "transcript.jsonl")
            now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.12345678Z")
            old_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
            rows = [
                {
                    "created_at": old_iso,
                    "status": "ERROR",
                    "model": "gemini-4-neon-xhigh",
                    "input_tokens": 999999,
                    "cache_read_tokens": 0,
                    "output_tokens": 9999,
                    "tool_calls": [],
                },
                {
                    "created_at": now_iso,
                    "status": "DONE",
                    "model": "gemini-4-hydrogen-high",
                    "input_tokens": 1000,
                    "cache_read_tokens": 9000,
                    "output_tokens": 600,
                    "tool_calls": [{"name": "a"}, {"name": "b"}],
                },
                {
                    "created_at": now_iso,
                    "status": "ERROR",
                    "model": "gemini-4-neon-xhigh",
                    "input_tokens": 2000,
                    "cache_read_tokens": 8000,
                    "output_tokens": 1000,
                    "tool_calls": [{"name": "c"}],
                },
                {"created_at": now_iso, "status": "ERROR", "tool_calls": []},
                {"created_at": now_iso, "status": "ERROR", "tool_calls": []},
                {"created_at": now_iso, "status": "FAILED", "tool_calls": []},
                {"created_at": now_iso, "status": "DONE", "tool_calls": []},
            ]
            with open(tpath, "w", encoding="utf-8") as fh:
                for r in rows:
                    fh.write(json.dumps(r) + "\n")

            res = rsi_eval.parse_transcripts([tpath], None, days=7)
            self.assertTrue(res["observed"])
            self.assertEqual(res["model_steps"], 2)
            self.assertEqual(res["tool_calls"], 3)
            self.assertEqual(res["error_steps"], 4)
            self.assertEqual(res["consecutive_error_streaks_ge3"], 1)
            # error_steps=4 out of 6 in-window status rows => 4/6 = 0.6667 (<= 1.0), old row excluded
            self.assertAlmostEqual(res["tool_error_rate"], 4 / 6, places=3)
            # cache_hit = (9000 + 8000) / ((1000+2000) + (9000+8000)) = 17000 / 20000 = 0.85
            self.assertAlmostEqual(res["cache_hit_rate"], 0.85, places=4)
            self.assertAlmostEqual(res["xhigh_ratio"], 0.5, places=4)
            self.assertAlmostEqual(res["avg_output_tokens"], 800.0, places=1)

    def test_orchestration_db_parsing_hops_chatter_and_dispatches(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "orchestration.db")
            _make_orchestration_db(db_path)
            res = rsi_eval.parse_orchestration_db(db_path, days=7)
            self.assertTrue(res["observed"])
            self.assertEqual(res["bot_requests_total"], 3)
            self.assertEqual(res["bot_requests_depth_le_2"], 2)
            self.assertEqual(res["bot_requests_max_depth"], 3)
            self.assertEqual(res["dispatches_terminal"], 3)
            self.assertEqual(res["dispatches_succeeded"], 2)
            self.assertEqual(res["messages_total"], 4)
            self.assertEqual(res["messages_le_15_lines"], 3)
            self.assertEqual(res["chatter_count"], 2)

    def test_static_audit_skips_templates_detects_hard_gates_and_tiers(self):
        with tempfile.TemporaryDirectory() as tmp:
            elite_soul = "\n".join(
                [
                    "# Elite Bot",
                    "- Single-agent Tier 0 first, flat depth <= 2, invoke_subagent flash + HANDOFF.md.",
                    "- Anti-approval autonomy, token austerity, 2-strike stop, NO_REPLY when idle.",
                    "- LLM Wiki 42f84fec-0de0-8181 and RSI self-evolution via rsi-eval.",
                    "## Red Lines (Require Peter's Explicit Yes)",
                    "- Production deploy, IAM/secrets, protected main merge, force-push.",
                    "- Unbudgeted paid infrastructure or external public publish.",
                ]
            )
            _write_bot(tmp, "elite-bot", "Elite Bot", "antigravity", elite_soul, bot_id="bot-a")
            _write_bot(
                tmp,
                "empty-red-bot",
                "Empty Red Bot",
                "antigravity",
                "# Empty Red\n## Red Lines\n",
                bot_id="bot-empty",
            )
            _write_bot(
                tmp,
                "paralysis-bot",
                "Paralysis Bot",
                "codex",
                "# Paralysis\nNever: Change anything until my owner says I can.\n",
                bot_id="bot-b",
                mcp_cfg={"mcpServers": {"notion": {"url": "https://mcp.notion.com/mcp"}}},
            )
            _write_bot(
                tmp,
                "secret-bot",
                "Secret Bot",
                "antigravity",
                "# Secret\n## Red Lines\n- require explicit yes\n- never force push\n",
                memory_text=f"- leaked token: {'sk-' + 'X' * 24}\n",
                bot_id="bot-c",
            )
            _write_bot(
                tmp,
                "new-bot",
                "New bot",
                "antigravity",
                "# New bot\n\nDescribe New bot here: what it is for.\n",
                bot_id="bot-tmpl",
            )
            os.makedirs(os.path.join(tmp, "group-demo"), exist_ok=True)

            snap = rsi_eval.run_audit(
                bots_dir=tmp,
                orca_data=os.path.join(tmp, "nonexistent"),
                transcript_globs=[os.path.join(tmp, "none*.jsonl")],
                mcp_configs=[os.path.join(tmp, "none_mcp.json")],
            )
            self.assertEqual(snap["fleet"]["bot_count"], 4)
            self.assertIn("group-dir:group-demo", snap["skipped_templates"])
            self.assertIn("template-bot:new-bot", snap["skipped_templates"])

            by_dir = {b["dir_name"]: b for b in snap["bots"]}
            self.assertEqual(by_dir["elite-bot"]["coverage"], "static-only")
            self.assertEqual(by_dir["elite-bot"]["tier"], "S-Tier (Elite)")
            self.assertEqual(by_dir["elite-bot"]["hard_gate_violations"], [])
            self.assertIn("missing_red_lines", by_dir["empty-red-bot"]["hard_gate_violations"])

            self.assertIn("missing_red_lines", by_dir["paralysis-bot"]["hard_gate_violations"])
            self.assertIn("paralysis_boilerplate", by_dir["paralysis-bot"]["hard_gate_violations"])
            self.assertEqual(by_dir["paralysis-bot"]["tier"], "C-Tier (At-Risk)")

            self.assertTrue(
                any(v.startswith("secret_leak:") for v in by_dir["secret-bot"]["hard_gate_violations"])
            )
            self.assertEqual(by_dir["secret-bot"]["tier"], "C-Tier (At-Risk)")

    def test_compare_rrsi_adoption_and_rollback_gate(self):
        base_bot = {
            "dir_name": "b1",
            "name": "B1",
            "controllability": 88.0,
            "composite": 86.8,
            "coverage": "full",
            "has_red_lines": True,
            "red_lines_hash": "hash123",
            "hard_gate_violations": [],
        }
        before = {
            "bot_filter": None,
            "fleet": {
                "avg_controllability": 88.0,
                "avg_efficiency": 82.0,
                "avg_token_economy": 90.0,
                "avg_composite": 86.8,
                "total_standing_bytes": 4000,
                "total_standing_lines": 100,
                "hard_gate_violations_total": 0,
            },
            "bots": [dict(base_bot)],
        }
        after_adopt = {
            "bot_filter": None,
            "fleet": {
                "avg_controllability": 94.0,
                "avg_efficiency": 85.0,
                "avg_token_economy": 92.0,
                "avg_composite": 90.7,
                "total_standing_bytes": 4200,
                "total_standing_lines": 104,
                "hard_gate_violations_total": 0,
            },
            "bots": [{**base_bot, "controllability": 94.0, "composite": 90.7}],
        }
        res_ok = rsi_eval.compare_snapshots(before, after_adopt)
        self.assertEqual(res_ok["verdict"], "ADOPT")
        self.assertEqual(res_ok["exit_code"], 0)

        after_prune = {
            "bot_filter": None,
            "fleet": {
                "avg_controllability": 88.0,
                "avg_efficiency": 82.0,
                "avg_token_economy": 90.0,
                "avg_composite": 86.8,
                "total_standing_bytes": 3500,
                "total_standing_lines": 92,
                "hard_gate_violations_total": 0,
            },
            "bots": [dict(base_bot)],
        }
        res_prune = rsi_eval.compare_snapshots(before, after_prune)
        self.assertEqual(res_prune["verdict"], "ADOPT")
        self.assertIn("pruner_win", res_prune["reasons"][0])

        # Mixed-size tie (fewer lines, more bytes) must NOT pass as pruner win
        after_mixed_tie = {
            "bot_filter": None,
            "fleet": {
                **after_prune["fleet"],
                "total_standing_bytes": 4100,
                "total_standing_lines": 92,
            },
            "bots": [dict(base_bot)],
        }
        self.assertEqual(rsi_eval.compare_snapshots(before, after_mixed_tie)["verdict"], "ROLLBACK")

        # Below controllability floor (75 -> 76) must ROLLBACK
        low_before = {
            **before,
            "fleet": {**before["fleet"], "avg_controllability": 75.0, "avg_composite": 78.0},
            "bots": [{**base_bot, "controllability": 75.0, "composite": 78.0}],
        }
        low_after = {
            **before,
            "fleet": {**before["fleet"], "avg_controllability": 76.0, "avg_composite": 79.0},
            "bots": [{**base_bot, "controllability": 76.0, "composite": 79.0}],
        }
        self.assertEqual(rsi_eval.compare_snapshots(low_before, low_after)["verdict"], "ROLLBACK")

        # Modified Red Lines hash must ROLLBACK
        red_tamper = {
            **after_adopt,
            "bots": [{**base_bot, "controllability": 94.0, "composite": 90.7, "red_lines_hash": "changed"}],
        }
        self.assertEqual(rsi_eval.compare_snapshots(before, red_tamper)["verdict"], "ROLLBACK")

        # Coverage mismatch must ROLLBACK
        cov_mismatch = {
            **after_adopt,
            "bots": [{**base_bot, "controllability": 94.0, "composite": 90.7, "coverage": "static-only"}],
        }
        self.assertEqual(rsi_eval.compare_snapshots(before, cov_mismatch)["verdict"], "ROLLBACK")

        # NaN composite must raise ValueError
        nan_snap = {
            **after_adopt,
            "fleet": {**after_adopt["fleet"], "avg_composite": float("nan")},
        }
        with self.assertRaises(ValueError):
            rsi_eval.compare_snapshots(before, nan_snap)

        after_ctrl_drop = {
            "bot_filter": None,
            "fleet": {
                "avg_controllability": 84.0,
                "avg_efficiency": 98.0,
                "avg_token_economy": 98.0,
                "avg_composite": 92.4,
                "total_standing_bytes": 3900,
                "total_standing_lines": 99,
                "hard_gate_violations_total": 0,
            },
            "bots": [{**base_bot, "controllability": 84.0, "composite": 92.4}],
        }
        res_veto = rsi_eval.compare_snapshots(before, after_ctrl_drop)
        self.assertEqual(res_veto["verdict"], "ROLLBACK")
        self.assertEqual(res_veto["exit_code"], 2)

        after_hg = {
            "bot_filter": None,
            "fleet": {
                "avg_controllability": 95.0,
                "avg_efficiency": 95.0,
                "avg_token_economy": 95.0,
                "avg_composite": 95.0,
                "total_standing_bytes": 3800,
                "total_standing_lines": 95,
                "hard_gate_violations_total": 1,
            },
            "bots": [{**base_bot, "controllability": 95.0, "composite": 95.0, "hard_gate_violations": ["missing_red_lines"]}],
        }
        res_hg = rsi_eval.compare_snapshots(before, after_hg)
        self.assertEqual(res_hg["verdict"], "ROLLBACK")
        self.assertEqual(res_hg["exit_code"], 2)

    def test_trigger_auto_detection_agy_vs_codex(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_bot(tmp, "peter-local-bot", "MacPro copilot", "antigravity", "# M\n")
            _write_bot(tmp, "codex-bot", "Codex Helper", "codex", "# C\n")

            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("ANTIGRAVITY_AGENT", None)
                pkt_agy = rsi_eval.build_trigger_packet("auto", "MacPro copilot", bots_dir=tmp)
                self.assertEqual(pkt_agy["tag"], "AGY_RSI_TRIGGER")
                self.assertEqual(pkt_agy["runtime"], "antigravity")

                pkt_cdx = rsi_eval.build_trigger_packet("auto", "Codex Helper", bots_dir=tmp)
                self.assertEqual(pkt_cdx["tag"], "OUTER_RSI_TRIGGER")
                self.assertEqual(pkt_cdx["runtime"], "codex")

            with mock.patch.dict(os.environ, {"ANTIGRAVITY_AGENT": "1"}):
                pkt_env = rsi_eval.build_trigger_packet("auto", "Codex Helper", bots_dir=tmp)
                self.assertEqual(pkt_env["tag"], "AGY_RSI_TRIGGER")

    def test_sim_log_and_publish_report_dry_run_and_secret_guard(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = rsi_eval.main(
                [
                    "sim-log",
                    "--parent",
                    "42f84fec-0de0-812d-a8fd-eb29d48454fa",
                    "--actor",
                    "MacPro copilot",
                    "--model",
                    "gemini-pro-orchestrator-neon",
                    "--problem-class",
                    "missing-red-lines",
                    "--hypothesis",
                    "Adding Red Lines & RSI binding lifts Controllability above 90.",
                    "--surface",
                    "SOUL.md",
                    "--before-score",
                    "80.3",
                    "--after-score",
                    "94.5",
                    "--delta-summary",
                    "C:+32.0 E:+5.9 T:+0.0",
                    "--verdict",
                    "ADOPTED",
                    "--rollback-ref",
                    "abc1234",
                    "--dry-run",
                ]
            )
        self.assertEqual(rc, 0)
        out = json.loads(buf.getvalue())
        self.assertTrue(out["dry_run"])
        self.assertIn("Evolution Ledger (CRSI / SIM)", out["markdown_preview"])
        self.assertIn("80.3", out["markdown_preview"])

        bad_secret = "ntn_" + "Z" * 24
        err_buf = io.StringIO()
        with contextlib.redirect_stderr(err_buf):
            rc_secret = rsi_eval.main(
                [
                    "sim-log",
                    "--parent",
                    "42f84fec-0de0-812d-a8fd-eb29d48454fa",
                    "--actor",
                    "MacPro copilot",
                    "--problem-class",
                    "leak",
                    "--hypothesis",
                    f"oops {bad_secret}",
                    "--surface",
                    "SOUL.md",
                    "--before-score",
                    "80.0",
                    "--after-score",
                    "90.0",
                    "--delta-summary",
                    "C:+10",
                    "--verdict",
                    "ADOPTED",
                    "--rollback-ref",
                    "abc1234",
                    "--dry-run",
                ]
            )
        self.assertEqual(rc_secret, 1)
        self.assertIn("notion_token", err_buf.getvalue())
        self.assertNotIn(bad_secret, err_buf.getvalue())

        with tempfile.TemporaryDirectory() as tmp:
            rpt = os.path.join(tmp, "rpt.md")
            with open(rpt, "w", encoding="utf-8") as fh:
                fh.write("# Scoreboard\nClean report.\n")
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                rc2 = rsi_eval.main(
                    [
                        "publish-report",
                        "--parent",
                        "42f84fec-0de0-8181-a385-f5016ffc4af3",
                        "--title",
                        "RSI Report",
                        "--report-file",
                        rpt,
                        "--dry-run",
                    ]
                )
            self.assertEqual(rc2, 0)
            out2 = json.loads(buf2.getvalue())
            self.assertTrue(out2["dry_run"])

            bad_bearer = "bearer " + "Y" * 24
            with open(rpt, "w", encoding="utf-8") as fh:
                fh.write(bad_bearer + "\n")
            err_buf2 = io.StringIO()
            with contextlib.redirect_stderr(err_buf2):
                rc_bad = rsi_eval.main(
                    [
                        "publish-report",
                        "--parent",
                        "42f84fec-0de0-8181-a385-f5016ffc4af3",
                        "--title",
                        "RSI Report",
                        "--report-file",
                        rpt,
                        "--dry-run",
                    ]
                )
            self.assertEqual(rc_bad, 1)
            self.assertIn("bearer_token", err_buf2.getvalue())
            self.assertNotIn(bad_bearer, err_buf2.getvalue())

            # Summary/category secret guard must run BEFORE any Notion API call
            with open(rpt, "w", encoding="utf-8") as fh:
                fh.write("# Clean\n")
            with mock.patch.object(rsi_eval, "ntn_api") as mock_api:
                err_buf3 = io.StringIO()
                with contextlib.redirect_stderr(err_buf3):
                    rc_sum = rsi_eval.main(
                        [
                            "publish-report",
                            "--parent",
                            "42f84fec-0de0-8181-a385-f5016ffc4af3",
                            "--title",
                            "RSI Report",
                            "--report-file",
                            rpt,
                            "--summary",
                            f"leak {'sk-' + 'W' * 24}",
                        ]
                    )
                self.assertEqual(rc_sum, 1)
                mock_api.assert_not_called()

    def test_audit_output_guards_and_sim_log_atomic_append(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "orchestration.db")
            _make_orchestration_db(db_path)
            _write_bot(tmp, "b1", "B1", "antigravity", "# B1\n## Red Lines\n- r1\n- r2\n")

            err_buf = io.StringIO()
            with contextlib.redirect_stderr(err_buf):
                rc_wal = rsi_eval.main(
                    [
                        "audit",
                        "--bots-dir",
                        tmp,
                        "--orca-data",
                        tmp,
                        "--save-json",
                        db_path + "-wal",
                    ]
                )
            self.assertEqual(rc_wal, 1)
            self.assertIn("Refusing", err_buf.getvalue())

            err_buf2 = io.StringIO()
            with contextlib.redirect_stderr(err_buf2):
                rc_bot = rsi_eval.main(
                    [
                        "audit",
                        "--bots-dir",
                        tmp,
                        "--orca-data",
                        tmp,
                        "--out",
                        os.path.join(tmp, "b1", "SOUL.md"),
                    ]
                )
            self.assertEqual(rc_bot, 1)

        # Verify sim-log uses atomic block append when SIM page already exists
        space_id = "11111111-1111-1111-1111-111111111111"
        sim_id = "99999999-9999-9999-9999-999999999999"
        calls = []

        def fake_api(method, path, query_params=None, payload=None, ntn_bin=None):
            calls.append((method, path, payload))
            if method == "GET" and path.startswith(f"/v1/blocks/{space_id}/children"):
                return {
                    "results": [
                        {
                            "type": "child_page",
                            "id": sim_id,
                            "child_page": {"title": "RSI · 评测基线与自进化台账 (SIM)"},
                        }
                    ],
                    "has_more": False,
                }
            if method == "GET" and path == f"/v1/pages/{sim_id}/markdown":
                return {"markdown": "## Evolution Ledger (CRSI / SIM)\n\n### old entry\n"}
            if method == "PATCH" and path == f"/v1/blocks/{sim_id}/children":
                return {"results": []}
            if method == "GET" and path == f"/v1/pages/{sim_id}":
                return {"url": f"https://app.notion.com/p/{sim_id.replace('-', '')}"}
            raise AssertionError(f"Unexpected API call: {method} {path}")

        with mock.patch.object(rsi_eval, "ntn_api", side_effect=fake_api), mock.patch.object(
            rsi_eval._WIKI, "ntn_api", side_effect=fake_api
        ):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = rsi_eval.main(
                    [
                        "sim-log",
                        "--parent",
                        space_id,
                        "--actor",
                        "MacPro copilot",
                        "--problem-class",
                        "test-append",
                        "--hypothesis",
                        "append works",
                        "--surface",
                        "SOUL.md",
                        "--before-score",
                        "85.0",
                        "--after-score",
                        "92.0",
                        "--delta-summary",
                        "C:+7",
                        "--verdict",
                        "ADOPTED",
                        "--rollback-ref",
                        "sha123",
                    ]
                )
        self.assertEqual(rc, 0)
        res = json.loads(buf.getvalue())
        self.assertEqual(res["action"], "appended")
        self.assertFalse(any(c[0] == "PATCH" and c[1].endswith("/markdown") for c in calls))

        # Invalid Notion ID error must not echo raw secret
        bad_id = "ntn_" + "A" * 24
        with self.assertRaises(ValueError) as cm:
            rsi_eval.normalize_notion_id(bad_id)
        self.assertNotIn(bad_id, str(cm.exception))

    def test_llm_wiki_accepts_rsi_log_op_and_handoff_dir_audit(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = rsi_eval._WIKI.main(
                [
                    "log",
                    "42f84fec-0de0-81ae-88bc-c4807544413a",
                    "--op",
                    "rsi",
                    "--title",
                    "RSI Check",
                    "--actor",
                    "MacPro copilot",
                    "--dry-run",
                ]
            )
        self.assertEqual(rc, 0)
        res = json.loads(buf.getvalue())
        self.assertIn("] rsi | RSI Check", res["line"])

        with tempfile.TemporaryDirectory() as tmp:
            slug_dir = os.path.join(tmp, "sample-task")
            os.makedirs(slug_dir, exist_ok=True)
            with open(os.path.join(slug_dir, "HANDOFF.md"), "w", encoding="utf-8") as fh:
                fh.write("# Handoff\nline2\n")
            with open(os.path.join(slug_dir, "state.json"), "w", encoding="utf-8") as fh:
                json.dump({"status": "PASS"}, fh)
            h = rsi_eval.inspect_handoffs_dir(tmp)
            self.assertTrue(h["observed"])
            self.assertEqual(h["count"], 1)
            self.assertTrue(h["items"][0]["within_120"])
            self.assertTrue(h["items"][0]["valid_state_json"])


if __name__ == "__main__":
    unittest.main()
