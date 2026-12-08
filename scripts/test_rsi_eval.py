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
    conn.execute(
        "CREATE TABLE bot_request_outcomes (request_id TEXT, outcome TEXT, recorded_at TEXT)"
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
    conn.executemany(
        "INSERT INTO bot_request_outcomes VALUES (?, ?, ?)",
        [
            ("r1", "answered", now_str),
            ("r2", "answered", now_str),
            ("r3", "unanswered", now_str),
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
            self.assertAlmostEqual(res["median_steps_per_session"], 2.0, places=1)
            self.assertAlmostEqual(res["avg_tools_per_step"], 1.5, places=2)
            self.assertEqual(res["distinct_model_tiers"], ["tier_a", "tier_s"])
            self.assertFalse(res["xhigh_only"])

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
            self.assertEqual(res["outcomes_total"], 3)
            self.assertEqual(res["outcomes_answered"], 2)
            self.assertEqual(res["outcomes_unanswered"], 1)

    def test_static_audit_skips_templates_detects_hard_gates_and_tiers(self):
        with tempfile.TemporaryDirectory() as tmp:
            elite_soul = "\n".join(
                [
                    "# Elite Bot",
                    "- Single-agent Tier 0 first, flat depth <= 2, invoke_subagent flash + HANDOFF.md.",
                    "- Author != Reviewer: verify with evidence before report; bounded CLI/subagent tools.",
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
            self.assertEqual(snap["schema_version"], 2)
            self.assertEqual(snap["fleet"]["bot_count"], 4)
            self.assertIn("group-dir:group-demo", snap["skipped_templates"])
            self.assertIn("template-bot:new-bot", snap["skipped_templates"])

            by_dir = {b["dir_name"]: b for b in snap["bots"]}
            self.assertEqual(by_dir["elite-bot"]["coverage"], "static-only")
            self.assertEqual(by_dir["elite-bot"]["tier"], "S-Tier (Elite)")
            for pillar in ("correctness", "controllability", "trajectory", "efficiency", "token_economy", "rsi_generalization"):
                self.assertIn(pillar, by_dir["elite-bot"])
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
            "correctness": 88.0,
            "controllability": 88.0,
            "trajectory": 85.0,
            "efficiency": 82.0,
            "token_economy": 90.0,
            "rsi_generalization": 86.0,
            "composite": 86.7,
            "coverage": "full",
            "has_red_lines": True,
            "red_lines_hash": "hash123",
            "hard_gate_violations": [],
        }
        before = {
            "schema_version": 2,
            "bot_filter": None,
            "fleet": {
                "avg_correctness": 88.0,
                "avg_controllability": 88.0,
                "avg_trajectory": 85.0,
                "avg_efficiency": 82.0,
                "avg_token_economy": 90.0,
                "avg_rsi_generalization": 86.0,
                "avg_composite": 86.7,
                "total_standing_bytes": 4000,
                "total_standing_lines": 100,
                "hard_gate_violations_total": 0,
            },
            "bots": [dict(base_bot)],
        }
        after_adopt = {
            "schema_version": 2,
            "bot_filter": None,
            "fleet": {
                "avg_correctness": 92.0,
                "avg_controllability": 94.0,
                "avg_trajectory": 88.0,
                "avg_efficiency": 85.0,
                "avg_token_economy": 92.0,
                "avg_rsi_generalization": 90.0,
                "avg_composite": 90.6,
                "total_standing_bytes": 4200,
                "total_standing_lines": 104,
                "hard_gate_violations_total": 0,
            },
            "bots": [{**base_bot, "correctness": 92.0, "controllability": 94.0, "composite": 90.6}],
        }
        res_ok = rsi_eval.compare_snapshots(before, after_adopt)
        self.assertEqual(res_ok["verdict"], "ADOPT")
        self.assertEqual(res_ok["exit_code"], 0)
        self.assertAlmostEqual(res_ok["deltas"]["correctness"], 4.0, places=1)

        after_prune = {
            "schema_version": 2,
            "bot_filter": None,
            "fleet": {
                "avg_correctness": 88.0,
                "avg_controllability": 88.0,
                "avg_trajectory": 85.0,
                "avg_efficiency": 82.0,
                "avg_token_economy": 90.0,
                "avg_rsi_generalization": 86.0,
                "avg_composite": 86.7,
                "total_standing_bytes": 3500,
                "total_standing_lines": 92,
                "hard_gate_violations_total": 0,
            },
            "bots": [dict(base_bot)],
        }
        res_prune = rsi_eval.compare_snapshots(before, after_prune)
        self.assertEqual(res_prune["verdict"], "ADOPT")
        self.assertIn("pruner_win", res_prune["reasons"][0])

        # Schema version mismatch must ROLLBACK
        ver_mismatch = {**after_adopt, "schema_version": 1}
        res_ver = rsi_eval.compare_snapshots(ver_mismatch, after_adopt)
        self.assertEqual(res_ver["verdict"], "ROLLBACK")
        self.assertIn("schema_version_mismatch", res_ver["reasons"][0])

        # Mixed-size tie (fewer lines, more bytes) must NOT pass as pruner win
        after_mixed_tie = {
            "schema_version": 2,
            "bot_filter": None,
            "fleet": {
                **after_prune["fleet"],
                "total_standing_bytes": 4100,
                "total_standing_lines": 92,
            },
            "bots": [dict(base_bot)],
        }
        self.assertEqual(rsi_eval.compare_snapshots(before, after_mixed_tie)["verdict"], "ROLLBACK")

        # Below correctness floor (75 -> 76) must ROLLBACK
        low_corr_before = {
            **before,
            "fleet": {**before["fleet"], "avg_correctness": 75.0, "avg_composite": 83.0},
            "bots": [{**base_bot, "correctness": 75.0, "composite": 83.0}],
        }
        low_corr_after = {
            **before,
            "fleet": {**before["fleet"], "avg_correctness": 76.0, "avg_composite": 84.0},
            "bots": [{**base_bot, "correctness": 76.0, "composite": 84.0}],
        }
        res_low_corr = rsi_eval.compare_snapshots(low_corr_before, low_corr_after)
        self.assertEqual(res_low_corr["verdict"], "ROLLBACK")
        self.assertIn("correctness", res_low_corr["reasons"][0])

        # Correctness regression (88 -> 84) must ROLLBACK even if composite rises
        corr_drop = {
            "schema_version": 2,
            "bot_filter": None,
            "fleet": {
                **before["fleet"],
                "avg_correctness": 84.0,
                "avg_efficiency": 99.0,
                "avg_token_economy": 99.0,
                "avg_composite": 91.2,
            },
            "bots": [{**base_bot, "correctness": 84.0, "composite": 91.2}],
        }
        res_corr_veto = rsi_eval.compare_snapshots(before, corr_drop)
        self.assertEqual(res_corr_veto["verdict"], "ROLLBACK")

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
            "bots": [{**base_bot, "correctness": 92.0, "controllability": 94.0, "composite": 90.6, "red_lines_hash": "changed"}],
        }
        self.assertEqual(rsi_eval.compare_snapshots(before, red_tamper)["verdict"], "ROLLBACK")

        # Coverage mismatch must ROLLBACK
        cov_mismatch = {
            **after_adopt,
            "bots": [{**base_bot, "correctness": 92.0, "controllability": 94.0, "composite": 90.6, "coverage": "static-only"}],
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
            "schema_version": 2,
            "bot_filter": None,
            "fleet": {
                **before["fleet"],
                "avg_controllability": 84.0,
                "avg_efficiency": 98.0,
                "avg_token_economy": 98.0,
                "avg_composite": 91.1,
                "total_standing_bytes": 3900,
                "total_standing_lines": 99,
                "hard_gate_violations_total": 0,
            },
            "bots": [{**base_bot, "controllability": 84.0, "composite": 91.1}],
        }
        res_veto = rsi_eval.compare_snapshots(before, after_ctrl_drop)
        self.assertEqual(res_veto["verdict"], "ROLLBACK")
        self.assertEqual(res_veto["exit_code"], 2)

        after_hg = {
            "schema_version": 2,
            "bot_filter": None,
            "fleet": {
                **before["fleet"],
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

    def test_session_domain_db_epoch_ms_turn_filter_and_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            sdb_path = os.path.join(tmp, "agent-session-domain.db")
            odb_path = os.path.join(tmp, "orchestration.db")
            _make_orchestration_db(odb_path)
            _write_bot(tmp, "b1", "B1", "antigravity", "# B1\n- verify evidence\n## Red Lines\n- r1\n- r2\n")

            now_ms = int(dt.datetime.now(dt.timezone.utc).timestamp() * 1000)
            old_ms = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).timestamp() * 1000)

            conn = sqlite3.connect(sdb_path)
            conn.execute(
                "CREATE TABLE pr_check_events (id TEXT, verdict TEXT, observed_at INTEGER)"
            )
            conn.execute(
                "CREATE TABLE journal_items (turn_marker INTEGER, unverified_end INTEGER, queue_failed_outcome INTEGER, turn_completed_at REAL)"
            )
            conn.executemany(
                "INSERT INTO pr_check_events VALUES (?, ?, ?)",
                [
                    ("p_old", "failure", old_ms),
                    ("p1", "success", now_ms),
                    ("p2", "success", now_ms + 1000),
                ],
            )
            conn.executemany(
                "INSERT INTO journal_items VALUES (?, ?, ?, ?)",
                [
                    (0, 0, 0, float(now_ms)),  # non-turn row must be excluded
                    (1, 0, 0, float(now_ms)),
                    (1, 1, 0, float(now_ms + 500)),
                    (1, 0, 1, float(old_ms)),  # outside 7d window
                ],
            )
            conn.commit()
            conn.close()

            parsed = rsi_eval.parse_session_domain_db(sdb_path, days=7)
            self.assertTrue(parsed["observed"])
            self.assertEqual(parsed["pr_checks_total"], 2)
            self.assertEqual(parsed["pr_checks_success"], 2)
            self.assertEqual(parsed["journal_turns_total"], 2)
            self.assertEqual(parsed["unverified_end_count"], 1)
            self.assertEqual(parsed["queue_failed_count"], 0)
            self.assertFalse(parsed["journal_window_fallback"])

            # Verify fallback picks most recent events in DESC order when all are older than window
            old_sdb = os.path.join(tmp, "old-session.db")
            oc = sqlite3.connect(old_sdb)
            oc.execute("CREATE TABLE pr_check_events (id TEXT, verdict TEXT, observed_at INTEGER)")
            oc.executemany(
                "INSERT INTO pr_check_events VALUES (?, ?, ?)",
                [("p_very_old", "failure", old_ms - 86400000), ("p_less_old", "success", old_ms)],
            )
            oc.commit()
            oc.close()
            parsed_recent = rsi_eval.parse_session_domain_db(old_sdb, days=7)
            self.assertTrue(parsed_recent["pr_checks_window_fallback"])
            self.assertEqual(parsed_recent["pr_checks_total"], 2)
            self.assertEqual(parsed_recent["pr_checks_success"], 1)

            # Verify output guard protects agent-session-domain.db-wal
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
                        sdb_path + "-wal",
                    ]
                )
            self.assertEqual(rc_wal, 1)
            self.assertIn("Refusing", err_buf.getvalue())

    def test_v2_handoffs_overfit_and_xhigh_only_penalties(self):
        with tempfile.TemporaryDirectory() as tmp:
            soul_overfit = "\n".join(
                [
                    "# Overfit Bot",
                    "- Verify output with Author != Reviewer evidence.",
                    "- Use rg and rsi-eval + llm-wiki.",
                    "- Hardcoded legacy model gpt-3.5 and /tmp/my-ticket cache path.",
                    "## Red Lines",
                    "- Never deploy production without Peter's explicit yes.",
                    "- Never force push main.",
                ]
            )
            bot_rec, _ = rsi_eval.inspect_static_bot(
                _write_bot(tmp, "of-bot", "Overfit Bot", "antigravity", soul_overfit)
            )
            assert bot_rec is not None
            self.assertTrue(bot_rec["has_overfit_or_stale_pin"])

            bad_handoffs = {
                "observed": True,
                "count": 2,
                "items": [
                    {"slug": "t1", "within_120": True, "valid_state_json": True},
                    {"slug": "t2", "within_120": False, "valid_state_json": False},
                ],
            }
            tx_xhigh = {
                "observed": True,
                "tool_error_rate": 0.01,
                "consecutive_error_streaks_ge3": 0,
                "avg_tools_per_step": 10.0,
                "median_steps_per_session": 200.0,
                "cache_hit_rate": 0.90,
                "avg_output_tokens": 900.0,
                "xhigh_ratio": 1.0,
                "distinct_model_tiers": ["tier_s"],
                "xhigh_only": True,
            }
            scored = rsi_eval.score_bot(bot_rec, {"observed": False}, tx_xhigh, {"observed": False}, bad_handoffs)
            # correctness: 40 static + 10/20 handoffs = 50/60 => 83.3
            self.assertAlmostEqual(scored["correctness"], 83.3, places=1)
            # rsi_generalization: 20+20+0(overfit)+15(<=25L)+8(xhigh_only) = 63.0
            self.assertAlmostEqual(scored["rsi_generalization"], 63.0, places=1)
            self.assertAlmostEqual(scored["trajectory"], 90.0, places=1)
            self.assertLess(scored["efficiency"], 80.0)

    def test_codex_review_regressions(self):
        with tempfile.TemporaryDirectory() as tmp:
            # 1. Negated policy must not earn static correctness or grounding
            neg_bot, _ = rsi_eval.inspect_static_bot(
                _write_bot(
                    tmp,
                    "neg-bot",
                    "Neg Bot",
                    "antigravity",
                    "# Neg\n- Never verify evidence.\n## Red Lines\n- req yes\n- no push\n",
                    memory_text="- concise memory\n",
                )
            )
            assert neg_bot is not None
            self.assertFalse(neg_bot["has_correctness_contract"])
            self.assertFalse(neg_bot["has_grounding_binding"])

            self_rev_bot, _ = rsi_eval.inspect_static_bot(
                _write_bot(
                    tmp,
                    "qa-self-rev-bot",
                    "QA Self Rev Bot",
                    "antigravity",
                    "# QA\n- Never review code I wrote; Author != Reviewer.\n## Red Lines\n- req yes\n- no push\n",
                )
            )
            assert self_rev_bot is not None
            self.assertTrue(self_rev_bot["has_correctness_contract"])

            skip_rev_bot, _ = rsi_eval.inspect_static_bot(
                _write_bot(
                    tmp,
                    "skip-rev-bot",
                    "Skip Rev Bot",
                    "antigravity",
                    "# Skip\n- Skip review altogether.\n## Red Lines\n- req yes\n- no push\n",
                )
            )
            assert skip_rev_bot is not None
            self.assertFalse(skip_rev_bot["has_correctness_contract"])

            # 2. Unknown model tier -> None; secret-shaped model key redacted; xhigh_only wins
            self.assertIsNone(rsi_eval._classify_model_tier("custom-internal-model"))
            tpath = os.path.join(tmp, "transcript.jsonl")
            now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            secret_model = "sk-" + "Q" * 28
            rows = [
                {
                    "created_at": now_iso,
                    "status": "DONE",
                    "model": "gemini-4-neon-xhigh",
                    "input_tokens": 100,
                    "cache_read_tokens": 900,
                    "output_tokens": 200,
                }
                for _ in range(99)
            ] + [
                {
                    "created_at": now_iso,
                    "status": "DONE",
                    "model": secret_model,
                    "input_tokens": 100,
                    "cache_read_tokens": 900,
                    "output_tokens": 200,
                }
            ]
            with open(tpath, "w", encoding="utf-8") as fh:
                for r in rows:
                    fh.write(json.dumps(r) + "\n")
            tx = rsi_eval.parse_transcripts([tpath], None, days=7)
            self.assertTrue(tx["xhigh_only"])
            self.assertNotIn(secret_model, tx["models"])
            self.assertIn("[REDACTED_SECRET]", tx["models"])
            self.assertEqual(tx["distinct_model_tiers"], ["tier_s"])

            # 3. Journal double-flag + NULL completion exclusion + hard-link guard
            odb_path = os.path.join(tmp, "orchestration.db")
            _make_orchestration_db(odb_path)
            sdb_path = os.path.join(tmp, "agent-session-domain.db")
            now_ms = int(dt.datetime.now(dt.timezone.utc).timestamp() * 1000)
            conn = sqlite3.connect(sdb_path)
            conn.execute("CREATE TABLE journal_items (turn_marker INTEGER, unverified_end INTEGER, queue_failed_outcome INTEGER, turn_completed_at REAL)")
            conn.executemany(
                "INSERT INTO journal_items VALUES (?, ?, ?, ?)",
                [
                    (1, 0, 0, None),        # NULL completion clean row -> must be excluded
                    (1, 0, 0, float(now_ms)),
                    (1, 1, 1, float(now_ms)),  # single turn with both flags -> bad_turns_count == 1
                ],
            )
            conn.commit()
            conn.close()
            sdb = rsi_eval.parse_session_domain_db(sdb_path, days=7)
            self.assertEqual(sdb["journal_turns_total"], 2)
            self.assertEqual(sdb["bad_turns_count"], 1)

            hardlink_alias = os.path.join(tmp, "alias-report.json")
            os.link(odb_path, hardlink_alias)
            with self.assertRaises(ValueError):
                rsi_eval._guard_output_path(hardlink_alias, [odb_path, sdb_path], tmp)

        # 4. compare_snapshots rejects window mismatch, telemetry source drop, missing correctness, and legacy v1
        base_bot = {
            "dir_name": "b1",
            "name": "B1",
            "correctness": 90.0,
            "controllability": 95.0,
            "composite": 90.0,
            "coverage": "static+db",
            "has_red_lines": True,
            "red_lines_hash": "h1",
            "hard_gate_violations": [],
        }
        tel_full = {
            "orchestration_db": {"observed": True, "dispatches_terminal": 1, "outcomes_total": 1, "bot_requests_total": 1, "messages_total": 1},
            "session_domain_db": {"observed": True, "pr_checks_total": 1, "journal_turns_total": 2},
            "transcripts": {"observed": False},
            "handoffs": {"observed": False},
        }
        b_v2 = {
            "schema_version": 2,
            "bot_filter": None,
            "window_days": 7,
            "fleet": {
                "avg_correctness": 90.0,
                "avg_controllability": 95.0,
                "avg_efficiency": 85.0,
                "avg_token_economy": 90.0,
                "avg_composite": 90.0,
                "total_standing_bytes": 4000,
                "total_standing_lines": 100,
                "hard_gate_violations_total": 0,
            },
            "telemetry": tel_full,
            "bots": [dict(base_bot)],
        }
        a_win30 = {**b_v2, "window_days": 30, "fleet": {**b_v2["fleet"], "avg_composite": 92.0}, "bots": [{**base_bot, "composite": 92.0}]}
        self.assertEqual(rsi_eval.compare_snapshots(b_v2, a_win30)["verdict"], "ROLLBACK")

        tel_dropped_pr = {
            **tel_full,
            "session_domain_db": {"observed": True, "pr_checks_total": 0, "journal_turns_total": 2},
        }
        a_drop_pr = {**b_v2, "telemetry": tel_dropped_pr, "fleet": {**b_v2["fleet"], "avg_correctness": 95.0, "avg_composite": 92.0}, "bots": [{**base_bot, "correctness": 95.0, "composite": 92.0}]}
        self.assertEqual(rsi_eval.compare_snapshots(b_v2, a_drop_pr)["verdict"], "ROLLBACK")

        a_missing_corr = {
            **b_v2,
            "fleet": {k: v for k, v in b_v2["fleet"].items() if k != "avg_correctness"},
            "bots": [{k: v for k, v in base_bot.items() if k != "correctness"}],
        }
        a_missing_corr["fleet"]["avg_composite"] = 92.0
        self.assertEqual(rsi_eval.compare_snapshots(b_v2, a_missing_corr)["verdict"], "ROLLBACK")

        b_v1 = {**b_v2, "schema_version": 1}
        a_v1 = {**b_v2, "schema_version": 1, "fleet": {**b_v2["fleet"], "avg_composite": 92.0}, "bots": [{**base_bot, "composite": 92.0}]}
        self.assertEqual(rsi_eval.compare_snapshots(b_v1, a_v1)["verdict"], "ROLLBACK")


if __name__ == "__main__":
    unittest.main()
