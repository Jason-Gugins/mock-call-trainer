"""FileSessionStore: reads only what the CLI persisters write; never writes."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ui import store as store_mod


def _write_session(root, kind, sid, **over):
    """Minimal but real-shaped session dir, like llm_call._persist writes."""
    d = root / ("llm" if kind == "llm" else "generic_saas") / sid
    d.mkdir(parents=True)
    t = {"session": sid, "kind": kind, "brief": "A1", "difficulty": "normal",
         "model": "fake/model", "fallback": False,
         "criteria": {"riq_opener": "STRONG", "riq_hook": "PASS",
                      "riq_challenge": "PASS", "riq_cta": "PASS",
                      "riq_listen": "PASS"},
         "leaks": {"opener_latency": "1.6", "filler_rate": "2 (0.7/100)",
                   "banned_words": "0", "freezes": "0", "talk_time": "97"},
         "verdict": "YES -- RIQ executed.", "crash": "",
         "turns": [{"i": 1, "who": "buyer", "text": "Hello?",
                    "onset": None, "duration": 1.0},
                   {"i": 1, "who": "you", "text": "Hi Susie",
                    "onset": 1.6, "duration": 4.0}]}
    t.update(over)
    (d / "transcript.json").write_text(json.dumps(t), encoding="utf-8")
    (d / "report.md").write_text("# report\n", encoding="utf-8")
    return d


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = store_mod.FileSessionStore(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_list_sessions_newest_first(self):
        _write_session(self.root, "llm", "2026-11-30_115853")
        _write_session(self.root, "offline", "2026-11-29_101010")
        rows = self.store.list_sessions()
        self.assertEqual([r["session"] for r in rows],
                         ["2026-11-30_115853", "2026-11-29_101010"])
        self.assertEqual(rows[0]["criteria_passed"], 0)   # no CSV row yet

    def test_history_csv_overlays_criteria_count(self):
        _write_session(self.root, "llm", "2026-11-30_115853")
        (self.root / "llm_history.csv").write_text(
            "session,criteria_passed\n2026-11-30_115853,4\n", encoding="utf-8")
        self.assertEqual(self.store.list_sessions()[0]["criteria_passed"], 4)

    def test_get_transcript_report_audio(self):
        d = _write_session(self.root, "llm", "2026-11-30_115853")
        (d / "session.wav").write_bytes(b"RIFFxxxxWAVE")
        self.assertEqual(
            self.store.get_transcript("llm", "2026-11-30_115853")["brief"], "A1")
        self.assertIn("# report",
                      self.store.get_report("llm", "2026-11-30_115853"))
        self.assertTrue(
            self.store.audio_path("llm", "2026-11-30_115853").exists())
        self.assertIsNone(self.store.get_transcript("llm", "1999-01-01_000000"))

    def test_traversal_ids_are_rejected(self):
        _write_session(self.root, "llm", "2026-11-30_115853")
        for bad in ("..", "../../etc", "2026-11-30_115853/..", "x", ""):
            self.assertIsNone(self.store.get_transcript("llm", bad))
            self.assertIsNone(self.store.get_report("offline", bad))
            self.assertIsNone(self.store.audio_path("llm", bad))

    def test_unknown_history_source_raises(self):
        with self.assertRaises(ValueError):
            self.store.history_rows("secrets.csv")

    def test_missing_tree_is_empty_not_error(self):
        self.assertEqual(self.store.list_sessions(), [])
        self.assertEqual(self.store.history_rows("llm_history.csv"), [])

    def test_get_store_backend_selection(self):
        old = os.environ.get("MOCKCALL_STORE")
        try:
            os.environ["MOCKCALL_STORE"] = "files"
            self.assertIsInstance(store_mod.get_store(self.root),
                                  store_mod.FileSessionStore)
            os.environ["MOCKCALL_STORE"] = "postgres"
            with self.assertRaises(NotImplementedError):
                store_mod.get_store(self.root)
            os.environ["MOCKCALL_STORE"] = "bogus"
            with self.assertRaises(ValueError):
                store_mod.get_store(self.root)
        finally:
            if old is None:
                os.environ.pop("MOCKCALL_STORE", None)
            else:
                os.environ["MOCKCALL_STORE"] = old


if __name__ == "__main__":
    unittest.main()
