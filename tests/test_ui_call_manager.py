"""CallManager lifecycle with a fake transport: start, events, stop, busy.
Text mode plus one hermetic voice double-stop regression (faked mic/TTS/
whisper) — no mic, no network, no writes outside a temp root."""
from __future__ import annotations

import csv
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import llm_call
import mock_call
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

VOICE_CONFIG = {"mode": "voice", "brief": "A1", "difficulty": "normal",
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

    def test_modeless_config_does_not_wedge(self):
        # Regression: start() validated config.get("mode", "voice") but the
        # worker indexed config["mode"] outside its try-net -> KeyError killed
        # the thread silently and the manager stayed wedged in BusyError.
        captured = []

        def stub(args, transport=None, observer=None, dial_fn=None,
                 input_fn=None, gate=None):
            captured.append(args)
            observer.on_done("sid", "outdir", "YES")

        modeless = {"brief": "A1", "difficulty": "normal",
                    "profile": "generic_saas"}
        with mock.patch.object(llm_call, "run_llm_call", new=stub):
            run = self.mgr.start(modeless)
            snap = self._wait(run.id, lambda s: s["done"], timeout=5)
            self.assertTrue(snap["done"])
            self.assertEqual(snap["session_id"], "sid")
            self.assertIs(captured[0].text, False)   # voice default honored
            # Not wedged: a second start (text config) runs to done too.
            run2 = self.mgr.start(CONFIG, transport=_Scripted(["Sure, quick."]))
            snap2 = self._wait(run2.id, lambda s: s["done"], timeout=5)
            self.assertTrue(snap2["done"])
            self.assertIs(captured[1].text, True)

    def test_double_stop_preserves_partial(self):
        # Regression: a second stop() while the crash net was persisting
        # re-injected KeyboardInterrupt INTO _persist (state stays 'recording'
        # until on_done), aborting the PARTIAL save. Hermetic voice seams per
        # the reviewer's probe; the slow _persist widens the window so stop #2
        # deterministically lands inside persistence.
        released = threading.Event()
        self.addCleanup(released.set)    # unblock any recorder still waiting

        class FakeVoice:
            def __init__(self, *a, **k): pass
            def say(self, text): return np.zeros(1600, dtype=np.float32)

        class FakeRecorder:
            def __init__(self, *a, **k): pass
            def calibrate(self): pass
            def record_turn(self):
                while not released.is_set():   # mimics the 32 ms block loop
                    time.sleep(0.02)
                return mock_call.Recording(np.zeros(1600, dtype=np.float32),
                                           0.1, 0.1, [], froze=False)

        class FakeTranscriber:
            def __init__(self, *a, **k): pass
            def _load(self): pass
            def transcribe(self, audio): return "hello"

        real_persist = llm_call._persist
        entered = threading.Event()
        entry_state = {}

        def slow_persist(outdir, session_id, state, brief, args, text_mode,
                         observer=None):
            entry_state["state"] = observer.run.state if observer else "?"
            entered.set()
            time.sleep(0.4)                  # second stop lands here
            return real_persist(outdir, session_id, state, brief, args,
                                text_mode, observer=observer)

        with mock.patch.object(mock_call, "Voice", FakeVoice), \
             mock.patch.object(mock_call, "Recorder", FakeRecorder), \
             mock.patch.object(mock_call, "Transcriber", FakeTranscriber), \
             mock.patch.object(llm_call, "_persist", slow_persist):
            run = self.mgr.start(VOICE_CONFIG,
                                 transport=_Scripted(["Sure, quick."]))
            self.mgr.dial(run.id)
            self.mgr.talk(run.id)
            self._wait(run.id, lambda s: s["state"] == "recording",
                       timeout=10)
            self.mgr.stop(run.id)            # first stop -> KI -> crash net
            self.assertTrue(entered.wait(5), "never reached _persist")
            self.assertEqual(entry_state["state"], "recording")
            self.mgr.stop(run.id)            # second stop DURING persistence
            snap = self._wait(run.id, lambda s: s["done"], timeout=10)
            self.assertTrue(snap["session_id"])
            dirs = list((self.root / "llm").glob("*"))
            self.assertEqual(len(dirs), 1)
            with (self.root / "llm_history.csv").open(
                    encoding="utf-8", newline="") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(len(rows) - 1, 1)   # header + exactly one row


if __name__ == "__main__":
    unittest.main()
