"""CallObserver seam: observer=None keeps the CLI byte-identical; an observer
mirrors the live call. Uses the same fake-transport/text-mode harness as
tests/test_llm_call.py — no mic, no network."""
from __future__ import annotations

import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import llm_call


def _args(**kw):
    base = dict(difficulty="normal", brief="A1", text=True, seed=7,
                max_turns=16, llm_model="fake/model", profile="generic_saas",
                model="base.en", fast=False, device=None, silence=3.0)
    base.update(kw)
    return types.SimpleNamespace(**base)


class _Scripted:
    def __init__(self, lines):
        self.lines = list(lines)

    def __call__(self, path, payload):
        if path == "/chat/completions":
            if not self.lines:
                return {"choices": [{"message": {"content": "[[HANGUP]]"}}]}
            return {"choices": [{"message": {"content": self.lines.pop(0)}}]}
        raise AssertionError(f"unexpected path {path}")


class _Recording(llm_call.CallObserver):
    def __init__(self):
        self.events = []

    def on_state(self, state): self.events.append(("state", state))
    def on_buyer(self, turn, text): self.events.append(("buyer", turn, text))
    def on_rep(self, turn, text, onset, duration, gaps):
        self.events.append(("rep", turn, text))
    def on_hud(self, turn, max_turns, questions, warmth):
        self.events.append(("hud", turn))
    def on_note(self, kind, text): self.events.append(("note", kind))
    def on_done(self, session_id, outdir, verdict):
        self.events.append(("done", session_id, verdict))


def _run(tmp, transport, lines, observer=None, **kw):
    old = llm_call.SESSIONS
    llm_call.SESSIONS = Path(tmp)
    it = iter(lines)

    def fake_input(prompt=""):
        try:
            return next(it)
        except StopIteration:
            raise EOFError

    try:
        with mock.patch("builtins.input", fake_input), \
             mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "***"}):
            llm_call.run_llm_call(_args(**kw), transport=transport,
                                  observer=observer)
    finally:
        llm_call.SESSIONS = old


class ObserverTests(unittest.TestCase):
    def test_observer_none_default_keeps_cli_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            _run(tmp, _Scripted(["Sure, quick.", "Alright, Thursday works.\n[[HANGUP]]"]),
                 ["Hi Susie, thirty seconds?", "Open to Thursday at 10?"])
            sessions = list(Path(tmp, "llm").iterdir())
            self.assertEqual(len(sessions), 1)
            self.assertTrue((sessions[0] / "report.md").exists())
            self.assertTrue((Path(tmp) / "llm_history.csv").exists())

    def test_observer_receives_live_events_and_done(self):
        obs = _Recording()
        with tempfile.TemporaryDirectory() as tmp:
            _run(tmp, _Scripted(["Sure, quick.", "Alright, Thursday works.\n[[HANGUP]]"]),
                 ["Hi Susie, thirty seconds?", "Open to Thursday at 10?"],
                 observer=obs)
            kinds = [e[0] for e in obs.events]
            for expected in ("state", "buyer", "rep", "hud", "done"):
                self.assertIn(expected, kinds)
            done = [e for e in obs.events if e[0] == "done"][-1]
            self.assertTrue((Path(tmp, "llm", done[1]) / "report.md").exists())
            states = [e[1] for e in obs.events if e[0] == "state"]
            self.assertIn("your_turn", states)      # text-mode turn state
            self.assertIn("thinking", states)


if __name__ == "__main__":
    unittest.main()
