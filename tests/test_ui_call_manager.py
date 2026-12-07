"""CallManager lifecycle with a fake transport: start, events, stop, busy.
Text mode only — no mic, no network, no writes outside a temp root."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import llm_call
from ui.call_manager import BusyError, CallManager


class _Scripted:
    def __init__(self, lines):
        self.lines = list(lines)

    def __call__(self, path, payload):
        if path == "/chat/completions":
            if not self.lines:
                return {"choices": [{"message": {"content": "[[HANGUP]]"}}]}
            return {"choices": [{"message": {"content": self.lines.pop(0)}}]}
        raise AssertionError(f"unexpected path {path}")


CONFIG = {"mode": "text", "brief": "A1", "difficulty": "normal",
          "profile": "generic_saas", "silence": 3.0, "max_turns": 8}


class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.old_sessions = llm_call.SESSIONS
        llm_call.SESSIONS = self.root
        # The buyer client validates the key even with an injected transport;
        # a dummy keeps the test hermetic (no .env / network dependency).
        self._env = mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "***"})
        self._env.start()
        self.mgr = CallManager()

    def tearDown(self):
        self.mgr.shutdown(timeout=5)
        llm_call.SESSIONS = self.old_sessions
        self._env.stop()
        self.tmp.cleanup()

    def _wait(self, run_id, pred, timeout=20.0):
        end = time.time() + timeout
        while time.time() < end:
            snap = self.mgr.events(run_id)
            if pred(snap):
                return snap
            time.sleep(0.05)
        self.fail("timed out; last snapshot: "
                  + json.dumps(self.mgr.events(run_id))[:600])

    def test_text_call_runs_to_done_and_saves(self):
        run = self.mgr.start(CONFIG, transport=_Scripted(
            ["Sure, but make it quick.", "By hand, every campaign.",
             "Alright, Thursday works.\n[[HANGUP]]"]))
        self._wait(run.id, lambda s: s["state"] == "your_turn")
        self.mgr.say(run.id, "Hi Susie, thirty seconds so I can tell you why I called?")
        self._wait(run.id, lambda s: s["state"] == "your_turn" and
                   any(e["kind"] == "buyer" and e["turn"] == 2 for e in s["events"]))
        self.mgr.say(run.id, "Open to fifteen minutes Thursday at 10 or Friday at 2?")
        snap = self._wait(run.id, lambda s: s["done"])
        self.assertTrue(snap["session_id"])
        d = self.root / "llm" / snap["session_id"]
        self.assertTrue((d / "report.md").exists())
        self.assertTrue((d / "transcript.json").exists())
        self.assertTrue((self.root / "llm_history.csv").exists())
        kinds = [e["kind"] for e in snap["events"]]
        for expected in ("state", "buyer", "rep", "hud", "done"):
            self.assertIn(expected, kinds)

    def test_stop_text_call_persists_partial(self):
        run = self.mgr.start(CONFIG, transport=_Scripted(["Sure, quick."]))
        self._wait(run.id, lambda s: s["state"] == "your_turn")
        self.mgr.stop(run.id)
        snap = self._wait(run.id, lambda s: s["done"])
        self.assertTrue(snap["session_id"])
        t = json.loads((self.root / "llm" / snap["session_id"] /
                        "transcript.json").read_text(encoding="utf-8"))
        self.assertIn("PARTIAL", t["verdict"])

    def test_busy_while_running(self):
        run = self.mgr.start(CONFIG, transport=_Scripted(["Sure, quick."]))
        self._wait(run.id, lambda s: s["state"] == "your_turn")
        with self.assertRaises(BusyError):
            self.mgr.start(CONFIG, transport=_Scripted([]))
        self.mgr.stop(run.id)
        self._wait(run.id, lambda s: s["done"])

    def test_unknown_run_raises_keyerror(self):
        for fn in (lambda: self.mgr.get("nope"),
                   lambda: self.mgr.dial("nope"),
                   lambda: self.mgr.talk("nope"),
                   lambda: self.mgr.stop("nope"),
                   lambda: self.mgr.say("nope", "hi"),
                   lambda: self.mgr.events("nope")):
            with self.assertRaises(KeyError):
                fn()

    def test_events_after_cursor_is_incremental(self):
        run = self.mgr.start(CONFIG, transport=_Scripted(["Sure, quick."]))
        self._wait(run.id, lambda s: s["state"] == "your_turn")
        full = self.mgr.events(run.id)
        tail = self.mgr.events(run.id, after=len(full["events"]))
        self.assertEqual(tail["events"], [])
        self.assertEqual(tail["state"], full["state"])
        self.mgr.stop(run.id)
        self._wait(run.id, lambda s: s["done"])

    def test_shutdown_saves_active_call(self):
        run = self.mgr.start(CONFIG, transport=_Scripted(["Sure, quick."]))
        self._wait(run.id, lambda s: s["state"] == "your_turn")
        self.mgr.shutdown(timeout=10)
        snap = self.mgr.events(run.id)
        self.assertTrue(snap["done"])
        self.assertTrue(snap["session_id"])


if __name__ == "__main__":
    unittest.main()
