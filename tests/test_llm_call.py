"""LLM call loop: full flow with fake transport + text mode; fallback path."""
from __future__ import annotations

import contextlib
import csv
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import llm_call
import mock_call


def _args(**kw):
    base = dict(difficulty="normal", brief="A1", text=True, seed=7,
                max_turns=16, llm_model="fake/model", profile="generic_saas",
                model="base.en", fast=False, device=None, silence=3.0)
    base.update(kw)
    return types.SimpleNamespace(**base)


class _Scripted:
    """Fake transport: every chat call returns the next scripted buyer line."""
    def __init__(self, lines):
        self.lines = list(lines)
        self.chat_calls = 0

    def __call__(self, path, payload):
        if path == "/chat/completions":
            self.chat_calls += 1
            if not self.lines:
                return {"choices": [{"message": {"content": "[[HANGUP]]"}}]}
            return {"choices": [{"message": {"content": self.lines.pop(0)}}]}
        raise AssertionError(f"unexpected path {path}")


class LlmCallTests(unittest.TestCase):
    def _run(self, tmp, transport, lines, **kw):
        old = llm_call.SESSIONS
        llm_call.SESSIONS = Path(tmp)
        it = iter(lines)

        def fake_input(prompt=""):
            try:
                return next(it)
            except StopIteration:
                raise EOFError          # dry pipe: graceful partial, like run_call

        args = _args(**kw)
        try:
            with mock.patch("builtins.input", fake_input):
                llm_call.run_llm_call(args, transport=transport)
        finally:
            llm_call.SESSIONS = old

    def test_full_call_persists_report_and_history(self):
        lines = [
            "Hi Susie, this is Jason with AudienceView. I know I'm calling you "
            "out of the blue: do you have thirty seconds so I can tell you why I "
            "called, and then you can decide if we keep talking?",
            "So the reason I'm calling: season subscriptions are turning into "
            "memberships and flex passes, and I saw you've got shows most "
            "weekends with a team of two. How are you getting show emails out "
            "without spending half your week cleaning lists — what does that "
            "cost you?",
            "By hand, every campaign. Who eats that when it piles up?",
            "That's exactly why I'm calling. Open to fifteen minutes Thursday "
            "at 10 or Friday at 2?",
        ]
        t = _Scripted([
            "Sure, but make it quick, on-sale week.",
            "Honestly? Ticketing in one place, email in another. I export and "
            "clean lists by hand, every single campaign.",
            "The better part of a day, some weeks.",
            "Alright, Thursday works. Send the invite.\n[[HANGUP]]",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp, t, lines)
            md = list(Path(tmp).glob("**/report.md"))[0].read_text(encoding="utf-8")
            self.assertIn("Susie", md)                 # brief card in report
            self.assertIn("RIQ", md)                   # renderer contract token
            self.assertNotIn("FALLBACK", md)
            rows = list(csv.DictReader(
                (Path(tmp) / "llm_history.csv").open(encoding="utf-8")))
            self.assertEqual(rows[0]["brief"], "A1")
            self.assertEqual(rows[0]["fallback"], "N")

    def test_hangup_line_is_not_spoken_or_graded(self):
        # The buyer's LAST reply carries [[HANGUP]]: it ends the call before
        # reaching any speak/display path, after all four candidate turns.
        t = _Scripted(["Sure, make it quick, on-sale week.",
                       "We manage, honestly.",
                       "Send me something in writing first.",
                       "Maybe. What would it show me?",
                       "Alright, Thursday works. Send the invite.\n[[HANGUP]]"])
        lines = ["Hi, got a minute?", "Are you handling this by hand?",
                 "What does that cost you?", "Thursday at 10 or Friday at 2?"]
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp, t, lines)
            rows = list(csv.DictReader(
                (Path(tmp) / "llm_history.csv").open(encoding="utf-8")))
            self.assertEqual(int(rows[0]["turns"]), len(lines))
            # pickup + 3 spoken replies; the hangup reply never gets a 5th call
            self.assertEqual(t.chat_calls, 5)

    def test_instant_hangup_at_pickup_writes_empty_report(self):
        t = _Scripted(["[[HANGUP]]"])
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp, t, ["Hello?"])     # EOF after 1 line; loop never runs
            rows = list(csv.DictReader(
                (Path(tmp) / "llm_history.csv").open(encoding="utf-8")))
            self.assertEqual(int(rows[0]["turns"]), 0)

    def test_api_death_falls_back_to_scripted_buyer(self):
        class _Dies:
            calls = 0

            def __call__(self, path, payload):
                if _Dies.calls >= 1:               # pickup OK, then the API dies
                    raise llm_call.OpenRouterError("boom")
                _Dies.calls += 1
                return {"choices": [{"message": {"content": "Go ahead."}}]}

        lines = (["Hi Susie.", "Do you handle this by hand today?",
                  "What does that cost you?", "Thursday at 10 or Friday at 2?"]
                 * 4)                              # longer than the scripted stages
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp, _Dies(), lines)
            md = list(Path(tmp).glob("**/report.md"))[0].read_text(encoding="utf-8")
            self.assertIn("FALLBACK", md)
            rows = list(csv.DictReader(
                (Path(tmp) / "llm_history.csv").open(encoding="utf-8")))
            self.assertEqual(rows[0]["fallback"], "Y")

    def test_dry_pipe_saves_partial_gracefully(self):
        # Enough buyer lines that the BUYER never hangs up: the piped input
        # running dry (EOF) is what ends this call -> graceful PARTIAL save.
        t = _Scripted(["Sure, go ahead.", "We manage, honestly.",
                       "Send me something in writing first.",
                       "Alright.", "Okay."])
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp, t, ["Hi Susie."])       # input runs dry after 1 turn
            md = list(Path(tmp).glob("**/report.md"))[0].read_text(encoding="utf-8")
            self.assertIn("PARTIAL", md)

    def test_missing_brief_errors_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(KeyError):
                self._run(tmp, _Scripted([]), ["x"], brief="Z9")

    def test_zai_provider_runs_the_same_flow(self):
        # --buyer-provider zai: the buyer brain runs on the Z.ai Coding Plan;
        # the flow, fallback net, and history row are identical, and the model
        # column records the Z.ai model name.
        t = _Scripted(["Sure, make it quick, on-sale week.",
                       "We manage, honestly.",
                       "Send me something in writing first.",
                       "Alright, Thursday works. Send the invite.\n[[HANGUP]]"])
        lines = ["Hi, got a minute?", "Are you handling this by hand?",
                 "What does that cost you?", "Thursday at 10 or Friday at 2?"]
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp, t, lines, buyer_provider="zai", llm_model=None)
            rows = list(csv.DictReader(
                (Path(tmp) / "llm_history.csv").open(encoding="utf-8")))
            self.assertEqual(rows[0]["model"], "glm-5.3-flash")
            self.assertEqual(rows[0]["fallback"], "N")
            self.assertNotIn("FALLBACK",
                             list(Path(tmp).glob("**/report.md"))[0]
                             .read_text(encoding="utf-8"))

    def test_null_content_midcall_falls_back_not_crashes(self):
        class _NullAfterPickup:
            def __init__(self):
                self.calls = 0

            def __call__(self, path, payload):
                self.calls += 1
                if self.calls == 1:
                    return {"choices": [{"message": {"content": "Sure, go ahead."}}]}
                return {"choices": [{"message": {"content": None}}]}

        lines = ["Hi Susie.", "Do you handle this by hand today?",
                 "What does that cost you?", "Thursday at 10 or Friday at 2?"] * 4
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp, _NullAfterPickup(), lines)
            md = list(Path(tmp).glob("**/report.md"))[0].read_text(encoding="utf-8")
            self.assertIn("FALLBACK", md)
            self.assertNotIn("PARTIAL", md)
            rows = list(csv.DictReader(
                (Path(tmp) / "llm_history.csv").open(encoding="utf-8")))
            self.assertEqual(rows[0]["fallback"], "Y")

    def test_transient_blip_recovers_to_the_live_buyer(self):
        # One dead turn -> scripted line for THAT turn only; the next turn
        # goes back to the brief's character and says so out loud.
        class _Blip:
            def __init__(self):
                self.calls = 0

            def __call__(self, path, payload):
                self.calls += 1
                if self.calls == 1:
                    return {"choices": [{"message": {"content": "Sure, go ahead."}}]}
                if self.calls == 2:
                    raise llm_call.OpenRouterError("network blip")
                if self.calls == 3:
                    return {"choices": [{"message": {
                        "content": "We do it by hand, mostly."}}]}
                return {"choices": [{"message": {
                    "content": "Alright, Thursday works.\n[[HANGUP]]"}}]}

        t = _Blip()
        lines = ["Hi Susie.", "Do you handle this by hand today?",
                 "What does that cost you?"]
        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(buf):
                self._run(tmp, t, lines, max_turns=4)
            md = list(Path(tmp).glob("**/report.md"))[0].read_text(encoding="utf-8")
            rows = list(csv.DictReader(
                (Path(tmp) / "llm_history.csv").open(encoding="utf-8")))
        out = buf.getvalue()
        self.assertIn("API back", out)
        self.assertIn("FALLBACK", md)          # a blip still stamps the report
        self.assertEqual(rows[0]["fallback"], "Y")
        self.assertEqual(t.calls, 4)           # the API was tried again

    def test_fallback_line_is_appended_to_history(self):
        # The scripted stand-in line must enter the conversation history, or
        # the next live call sends two consecutive user turns.
        class _Blip:
            def __init__(self):
                self.calls = 0
                self.roles = []

            def __call__(self, path, payload):
                self.calls += 1
                self.roles.append([m["role"] for m in payload["messages"]])
                if self.calls == 1:
                    return {"choices": [{"message": {"content": "Sure, go ahead."}}]}
                if self.calls == 2:
                    raise llm_call.OpenRouterError("network blip")
                if self.calls == 3:
                    return {"choices": [{"message": {
                        "content": "We do it by hand, mostly."}}]}
                return {"choices": [{"message": {
                    "content": "Alright, Thursday works.\n[[HANGUP]]"}}]}

        t = _Blip()
        lines = ["Hi Susie.", "Do you handle this by hand today?",
                 "What does that cost you?"]
        with tempfile.TemporaryDirectory() as tmp:
            self._run(tmp, t, lines, max_turns=4)
        self.assertEqual(t.roles[2],
                         ["system", "user", "assistant", "user", "assistant", "user"])
        for roles in t.roles:
            self.assertTrue(all(a != b for a, b in zip(roles, roles[1:])),
                            f"consecutive same-role turns: {roles}")

    def test_three_dead_turns_latch_the_offline_persona(self):
        # Retrying forever would stall every turn: after 3 consecutive dead
        # turns the call stays offline for the rest of the call.
        class _DeadAfterPickup:
            def __init__(self):
                self.calls = 0

            def __call__(self, path, payload):
                self.calls += 1
                if self.calls == 1:
                    return {"choices": [{"message": {"content": "Sure, go ahead."}}]}
                raise llm_call.OpenRouterError("offline")

        t = _DeadAfterPickup()
        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(buf):
                self._run(tmp, t, ["Hi Susie."] * 16)
            md = list(Path(tmp).glob("**/report.md"))[0].read_text(encoding="utf-8")
        self.assertIn("staying offline", buf.getvalue())
        self.assertIn("FALLBACK", md)
        self.assertEqual(t.calls, 4)           # pickup + 3 dead turns, then latch

    def test_crash_reason_lands_in_verdict_and_transcript(self):
        calls = {"n": 0}

        def fake_chat(*a, **k):
            calls["n"] += 1
            if calls["n"] == 1:
                return "Go ahead."
            raise AttributeError("'NoneType' object has no attribute 'strip'")

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(llm_call, "chat", fake_chat):
                with self.assertRaises(AttributeError):
                    self._run(tmp, lambda p, y: {}, ["Hi Susie."])
            tj = next(Path(tmp).glob("**/transcript.json"))
            data = json.loads(tj.read_text(encoding="utf-8"))
            self.assertIn("AttributeError", data["verdict"])
            self.assertIn("NoneType", data["crash"])

    def test_multiline_crash_message_is_collapsed_to_one_line(self):
        # regrade scans report.md with whole-text regexes (PM:/TURN: lines);
        # a multi-line exception message must not inject phantom parse lines.
        def fake_chat(messages, **kw):
            if len(messages) <= 2:
                return "Sure, go ahead."
            raise ValueError("bad shape\nPM: fake line\nmore detail")

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(llm_call, "chat", fake_chat):
                with self.assertRaises(ValueError):
                    self._run(tmp, lambda p, y: {}, ["Hi Susie."])
            tj = next(Path(tmp).glob("**/transcript.json"))
            data = json.loads(tj.read_text(encoding="utf-8"))
            self.assertNotIn("\n", data["crash"])
            self.assertIn("ValueError: bad shape PM: fake line more detail",
                          data["crash"])
            self.assertNotIn("\n", data["verdict"])

    def _capture_primer(self, brief_id):
        captured = {}

        class _FakeTranscriber:
            def __init__(self, model_name, beam=5, initial_prompt=None):
                captured["prompt"] = initial_prompt

            def _load(self):
                pass

        with tempfile.TemporaryDirectory() as tmp:
            old = llm_call.SESSIONS
            llm_call.SESSIONS = Path(tmp)
            try:
                with mock.patch.object(mock_call, "Voice"), \
                        mock.patch.object(mock_call, "Recorder"), \
                        mock.patch.object(mock_call, "Transcriber",
                                          _FakeTranscriber), \
                        mock.patch("builtins.input", side_effect=EOFError):
                    with self.assertRaises(SystemExit):
                        llm_call.run_llm_call(
                            _args(brief=brief_id, text=False),
                            transport=lambda p, y: {})
            finally:
                llm_call.SESSIONS = old
        return captured.get("prompt")

    def test_wl_brief_arms_whisper_with_gym_vocabulary(self):
        prompt = self._capture_primer("W1")
        self.assertIn("WellnessLiving", prompt)
        self.assertIn("no-shows", prompt)

    def test_av_brief_keeps_the_profile_primer(self):
        prompt = self._capture_primer("A1")
        self.assertIn("pipeline", prompt)
        self.assertNotIn("WellnessLiving", prompt)


if __name__ == "__main__":
    unittest.main()
