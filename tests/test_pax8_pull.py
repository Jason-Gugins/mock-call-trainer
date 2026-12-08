"""Pax8 Task 5: full-call wiring — by-pack addendum composition, two-sided
MEDDIC pull capture + reporting, objection-drill compatibility, Pax8
RIQ_CHALLENGE_RE extension, and Copilot pitch-marker narrowing.

All tests run offline with injected seams and temporary session directories.
"""
from __future__ import annotations

import contextlib
import csv
import io
import json
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import grader as G
import llm_call
import objection_llm
import qualify as Q
import riq_briefs as B
import riq_grade as RG
import riq_grid
import riq_prompts as P


def _args(**kw):
    base = dict(
        difficulty="normal",
        brief="P1",
        text=True,
        seed=7,
        max_turns=16,
        llm_model="fake/model",
        buyer_provider="openrouter",
        profile="generic_saas",
        model="base.en",
        fast=False,
        device=None,
        silence=3.0,
        voice="",
        no_ready_gate=True,
    )
    base.update(kw)
    return types.SimpleNamespace(**base)


class _Scripted:
    """Fake transport returning scripted buyer replies and recording payloads."""

    def __init__(self, lines):
        self.lines = list(lines)
        self.payloads = []

    def __call__(self, path, payload):
        if path != "/chat/completions":
            raise AssertionError(f"unexpected path {path}")
        self.payloads.append(payload)
        if not self.lines:
            return {"choices": [{"message": {"content": "[[HANGUP]]"}}]}
        return {"choices": [{"message": {"content": self.lines.pop(0)}}]}


def _run_llm(tmp: str, buyer_lines, candidate_lines, **kw):
    """Run llm_call.run_llm_call offline with injected transport + input_fn."""
    transport = _Scripted(buyer_lines)
    it = iter(candidate_lines)

    def read_line(_prompt=""):
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None

    old_sessions = llm_call.SESSIONS
    llm_call.SESSIONS = Path(tmp)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            llm_call.run_llm_call(
                _args(**kw), transport=transport, input_fn=read_line,
            )
    finally:
        llm_call.SESSIONS = old_sessions
    return buf.getvalue(), transport


class AddendumCompositionTests(unittest.TestCase):
    """By-pack extra_context composition: wl -> buyer_addendum, pax8 ->
    pax8_addendum, AV -> '' (byte-identical)."""

    def _system_prompt_for(self, brief_id: str, max_turns: int = 4) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            _out, transport = _run_llm(
                tmp, ["[[HANGUP]]"], [], brief=brief_id, max_turns=max_turns,
            )
        return transport.payloads[0]["messages"][0]["content"]

    def test_pax8_brief_composes_pax8_addendum_into_system_prompt(self):
        p1 = B.get_brief("P1")
        sys_prompt = self._system_prompt_for("P1", max_turns=6)
        expected = P.build_system_prompt(
            p1,
            difficulty="normal",
            caller_company="Pax8",
            max_turns=6,
            extra_context=Q.pax8_addendum(p1),
        )
        self.assertEqual(sys_prompt, expected)
        self.assertIn("## Ground truth for this call", sys_prompt)
        self.assertIn("with Pax8", sys_prompt)
        self.assertIn("Channel Development", sys_prompt)
        self.assertIn("one consolidated monthly invoice", sys_prompt)
        self.assertIn("Tier 1 CSP", sys_prompt)
        self.assertIn("Thirty or so", sys_prompt)

    def test_wl_brief_system_prompt_is_byte_identical_to_buyer_addendum(self):
        w3 = B.get_brief("W3")
        sys_prompt = self._system_prompt_for("W3", max_turns=6)
        expected = P.build_system_prompt(
            w3,
            difficulty="normal",
            caller_company="AudienceView",
            max_turns=6,
            extra_context=B.buyer_addendum(w3),
        )
        self.assertEqual(sys_prompt, expected)
        self.assertIn("$69", sys_prompt)
        self.assertNotIn("Pax8 MSP ground truth", sys_prompt)

    def test_av_brief_system_prompt_is_byte_identical_with_no_addendum(self):
        a1 = B.get_brief("A1")
        sys_prompt = self._system_prompt_for("A1", max_turns=6)
        expected = P.build_system_prompt(
            a1,
            difficulty="normal",
            caller_company="AudienceView",
            max_turns=6,
            extra_context="",
        )
        self.assertEqual(sys_prompt, expected)
        self.assertNotIn("## Ground truth for this call", sys_prompt)


class FullCallPullCaptureTests(unittest.TestCase):
    """Two-sided MEDDIC pull capture through llm_call.run_llm_call, including
    console line, additive transcript.json key, and final-turn capture via
    state.last_buyer_reply on hangup / dry-pipe EOF / turn cap."""

    def test_script1_full_call_reports_pull_in_console_and_transcript(self):
        candidate = [
            "Hi Dan, this is Jason with Pax8. I know I'm calling you out of "
            "the blue — do you have thirty seconds so I can tell you why I "
            "called, and then you can decide if we keep talking?",
            "Thanks. The reason I'm calling is margin squeeze. Microsoft "
            "keeps pushing Copilot and AI bundles straight at small "
            "businesses, and I saw you're a Microsoft partner doing 365 "
            "migrations around the GTA. When vendors start selling straight "
            "to your clients, what keeps your monthly recurring revenue safe?",
            "Fair enough, that's a real position. Can I ask how many clients "
            "you're managing today?",
            "Thirty clients, all on your own CSP setup. What happens when one "
            "of them needs something outside Microsoft, backup or endpoint "
            "security?",
            "TrueIT, a direct CSP like yours, moved off manual licensing for "
            "exactly that reason and came out with double digit margins. I'd "
            "rather show you than pitch you. Fifteen minutes with our Channel "
            "Development team, Tuesday morning or Wednesday afternoon?",
        ]
        buyer = [
            "Thirty seconds, go.",
            "Thirty seconds, go.",
            "We're actually our own CSP, we buy direct from Microsoft.",
            "Thirty or so, small ones.",
            "Honestly, we cobble it together with a couple of vendors. It's a "
            "lot of portals.",
            "Tuesday works.\n[[HANGUP]]",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out, _transport = _run_llm(tmp, buyer, candidate, brief="P1")
            tj = next(Path(tmp).glob("**/transcript.json"))
            data = json.loads(tj.read_text(encoding="utf-8"))
            with (Path(tmp) / "llm_history.csv").open(encoding="utf-8") as f:
                reader = csv.DictReader(f)
                fields = reader.fieldnames
                rows = list(reader)

        self.assertIn("Qualification pulled:", out)
        self.assertIn("Metrics — Thirty or so, small ones.", out)
        self.assertIn(
            "Decision Criteria — Honestly, we cobble it together with a "
            "couple of vendors. It's a lot of portals.",
            out,
        )
        self.assertIn("qualification", data)
        self.assertEqual(data["qualification"]["letters"], ["M", "DC"])
        self.assertIn("Metrics — Thirty or so, small ones.",
                      data["qualification"]["note"])
        self.assertIn("Decision Criteria — Honestly, we cobble it together",
                      data["qualification"]["note"])

        # RIQ criteria table and llm_history.csv schema stay untouched.
        self.assertEqual(fields, RG.LLM_HISTORY_FIELDS)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["brief"], "P1")
        self.assertEqual(rows[0]["riq_challenge"], "STRONG")
        self.assertEqual(rows[0]["criteria_passed"], "5")
        self.assertTrue(data["verdict"].startswith("YES"))

    def test_zero_letter_rep_prints_coach_line_and_records_empty_letters(self):
        candidate = [
            "Hi Dan, got thirty seconds?",
            "What's your favorite color?",
        ]
        buyer = [
            "Thirty seconds, go.",
            "Go ahead.",
            "Blue.\n[[HANGUP]]",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out, _transport = _run_llm(tmp, buyer, candidate, brief="P1")
            tj = next(Path(tmp).glob("**/transcript.json"))
            data = json.loads(tj.read_text(encoding="utf-8"))

        self.assertIn("no letters captured", out.lower())
        self.assertIn("M,DC", out)
        self.assertEqual(data["qualification"]["letters"], [])
        self.assertIn("no letters captured", data["qualification"]["note"].lower())

    def test_last_turn_pull_captured_via_last_buyer_reply_on_hangup(self):
        # Buyer answers the final pull question AND appends [[HANGUP]] — that
        # reply never lands in state.turns, so state.last_buyer_reply must
        # carry it into pull_captured.
        candidate = [
            "Fair enough. Can I ask how many clients you're managing today?",
        ]
        buyer = [
            "We're actually our own CSP, we buy direct from Microsoft.",
            "Thirty or so, small ones.\n[[HANGUP]]",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out, _transport = _run_llm(tmp, buyer, candidate, brief="P1")
            tj = next(Path(tmp).glob("**/transcript.json"))
            data = json.loads(tj.read_text(encoding="utf-8"))

        self.assertEqual(data["qualification"]["letters"], ["M"])
        self.assertIn("Thirty or so, small ones.",
                      data["qualification"]["note"])
        self.assertIn("Qualification pulled: Metrics — Thirty or so, small ones.",
                      out)
        # Only 1 candidate turn was recorded (hangup line was not turned into a Turn).
        self.assertEqual(len([e for e in data["turns"] if e["who"] == "you"]), 1)

    def test_last_turn_pull_captured_via_last_buyer_reply_on_dry_pipe_eof(self):
        # Candidate asks 1 pull question, buyer replies, then stdin hits EOF.
        candidate = [
            "Fair enough. Can I ask how many clients you're managing today?",
        ]
        buyer = [
            "Thirty seconds, go.",
            "Thirty or so, small ones.",
            "Still there?",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out, _transport = _run_llm(tmp, buyer, candidate, brief="P1")
            tj = next(Path(tmp).glob("**/transcript.json"))
            data = json.loads(tj.read_text(encoding="utf-8"))

        self.assertIn("PARTIAL", data["verdict"])
        self.assertEqual(data["qualification"]["letters"], ["M"])
        self.assertIn("Thirty or so, small ones.",
                      data["qualification"]["note"])
        self.assertIn("Qualification pulled: Metrics — Thirty or so, small ones.",
                      out)

    def test_last_turn_pull_captured_via_last_buyer_reply_on_turn_cap(self):
        # max_turns=2 -> pickup (1) + 1 candidate turn + buyer reply (2) -> cap.
        candidate = [
            "Fair enough. Can I ask how many clients you're managing today?",
        ]
        buyer = [
            "Thirty seconds, go.",
            "Thirty or so, small ones.",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            out, _transport = _run_llm(
                tmp, buyer, candidate, brief="P1", max_turns=2,
            )
            tj = next(Path(tmp).glob("**/transcript.json"))
            data = json.loads(tj.read_text(encoding="utf-8"))

        self.assertIn("turn cap reached", out)
        self.assertEqual(data["qualification"]["letters"], ["M"])
        self.assertIn("Thirty or so, small ones.",
                      data["qualification"]["note"])
        self.assertIn("Qualification pulled: Metrics — Thirty or so, small ones.",
                      out)

    def test_lone_hangup_resets_last_buyer_reply_and_does_not_leak_prior_turn(self):
        # Turn 1 gets a Metrics reply; Turn 2 asks DC and gets a lone [[HANGUP]].
        # DC must NOT capture Turn 1's reply.
        candidate = [
            "Fair enough. Can I ask how many clients you're managing today?",
            "What happens outside Microsoft, backup or endpoint security?",
        ]
        buyer = [
            "Thirty seconds, go.",
            "Thirty or so, small ones.",
            "[[HANGUP]]",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            _out, _transport = _run_llm(tmp, buyer, candidate, brief="P1")
            tj = next(Path(tmp).glob("**/transcript.json"))
            data = json.loads(tj.read_text(encoding="utf-8"))

        self.assertEqual(data["qualification"]["letters"], ["M"])

    def test_av_and_wl_calls_stay_unchanged_without_qualification_output(self):
        for bid in ("A1", "W1"):
            with self.subTest(brief=bid):
                with tempfile.TemporaryDirectory() as tmp:
                    out, _transport = _run_llm(
                        tmp,
                        ["Sure, quick.", "Okay.\n[[HANGUP]]"],
                        ["Hi, got thirty seconds?"],
                        brief=bid,
                    )
                    tj = next(Path(tmp).glob("**/transcript.json"))
                    data = json.loads(tj.read_text(encoding="utf-8"))
                self.assertNotIn("Qualification", out)
                self.assertNotIn("qualification", data)


class Pax8ObjectionCompatibilityTests(unittest.TestCase):
    """P1 (and P10) drive objection_llm.run_objection_llm_session with zero
    engine changes."""

    def test_p1_scenario_drives_objection_llm_session_unchanged(self):
        p1 = B.get_brief("P1")
        scen = p1.scenarios[0]
        reply = (
            "Fair enough, that's a real position. Can I ask how many clients "
            "you're managing today?"
        )
        spoken_cues = []
        react_calls = []

        def capture():
            return reply, 1.1, False

        def react(objection, rnd, setup="", position=""):
            react_calls.append((objection, rnd, setup, position))
            return "Thirty or so, small ones. Why?"

        react.provider = "zai"

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shots, summary = objection_llm.run_objection_llm_session(
                reps=1,
                seed=7,
                brief=p1,
                difficulty="normal",
                capture=capture,
                react=react,
                speak_cue=spoken_cues.append,
            )
        out = buf.getvalue()

        self.assertEqual(len(shots), 1)
        shot = shots[0]
        self.assertEqual(shot.brief, "P1")
        self.assertEqual(shot.scenario, "P1-S1")
        self.assertEqual(shot.objection, scen.objection)
        self.assertTrue(shot.ack)
        self.assertTrue(shot.question)
        self.assertTrue(shot.reflex)
        self.assertEqual(shot.verdict, "FAST")
        self.assertEqual(shot.brain, "zai")
        self.assertIn("1/1 reflexive", summary)

        # Position meta printed, objection + reaction spoken, evidence revealed.
        self.assertIn(f"CALL POSITION: {scen.setup}", out)
        self.assertIn(f"Armed: {scen.evidence}", out)
        self.assertEqual(spoken_cues[0], scen.objection)
        self.assertEqual(spoken_cues[1], "Thirty or so, small ones. Why?")
        self.assertEqual(
            react_calls, [(scen.objection, 1, scen.setup, scen.position)],
        )

        # History row writes with the existing 12-column schema.
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "objection_llm_history.csv"
            objection_llm.append_objection_llm_history(
                csv_path, "sess-p1", shots, difficulty="normal",
            )
            with csv_path.open(encoding="utf-8") as f:
                reader = csv.DictReader(f)
                self.assertEqual(
                    reader.fieldnames,
                    objection_llm.OBJECTION_LLM_HISTORY_FIELDS,
                )
                rows = list(reader)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["brief"], "P1")
        self.assertEqual(rows[0]["scenario"], "P1-S1")
        self.assertEqual(rows[0]["objection"], scen.objection)
        self.assertEqual(rows[0]["verdict"], "FAST")
        self.assertEqual(rows[0]["brain"], "zai")

    def test_p10_gauntlet_five_scenarios_fire_in_order_without_armed_proof(self):
        p10 = B.get_brief("P10")
        answers = iter([
            "Fair enough, it is a cold call. Can I ask how many clients you're managing today?",
            "That makes sense. What happens when a client needs backup outside Microsoft?",
            "I hear you. What's the biggest time sink on the admin side right now?",
            "Fair enough, I caught you mid-week. What time works to call you back?",
            "Happy to send one page. What's the one thing worth covering?",
        ])

        def capture():
            return next(answers), None, False

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shots, _summary = objection_llm.run_objection_llm_session(
                reps=5, seed=1, brief=p10, difficulty="normal", capture=capture,
            )
        out = buf.getvalue()
        self.assertEqual(
            [s.scenario for s in shots],
            ["P10-G1", "P10-G2", "P10-G3", "P10-G4", "P10-G5"],
        )
        self.assertEqual(
            [s.objection for s in shots],
            [sc.objection for sc in p10.scenarios],
        )
        self.assertEqual(out.count("Armed:"), 0)


class RiqChallengePax8ExtensionTests(unittest.TestCase):
    """Additive RIQ_CHALLENGE_RE extension matches all Pax8 hook shapes."""

    def test_pax8_verbatim_hooks_match_riq_challenge_re(self):
        hooks = {
            "P1": (
                "When vendors start selling straight to your clients, "
                "what keeps your monthly recurring revenue safe?"
            ),
            "P3": (
                "What would a marketplace have to save you a month to be "
                "worth the switch?"
            ),
            "P4/P7": (
                "Who is helping your clients turn AI into results, you, or "
                "the internet?"
            ),
            "P8": (
                "When a client needs to move off an old platform, how does "
                "your team handle the risk question?"
            ),
        }
        for label, line in hooks.items():
            with self.subTest(hook=label):
                self.assertIsNotNone(
                    re.search(RG.RIQ_CHALLENGE_RE, line.lower()),
                    f"{label} hook missed RIQ_CHALLENGE_RE: {line!r}",
                )

    def test_p3_grid_and_full_call_pass_challenge_criterion(self):
        p3 = B.get_brief("P3")
        p3_delivery = (
            "Distributors take their cut and portals eat team time, and as a "
            "lean six-person shop watching every dollar where Saturdays go to "
            "switching admin, what would a marketplace have to save you a "
            "month to be worth the switch?"
        )
        passes, el = riq_grid.grid_score(p3_delivery, p3)
        self.assertTrue(el["challenge"])
        self.assertTrue(el["no_pitch"])
        self.assertGreaterEqual(passes, 5)

        turns = [
            G.Turn(1, "llm", "", "Make it fast.",
                   "Hi Priya, this is Jason with Pax8. I know you weren't "
                   "expecting my call — do you have thirty seconds so I can "
                   "tell you why I called, and then you can tell me to go away?"),
            G.Turn(2, "llm", "", "Go.", p3_delivery),
            G.Turn(3, "llm", "", "Five hundred dollars and my Saturdays back.",
                   "Fair enough. How many hours a week is that eating today?"),
            G.Turn(4, "llm", "", "Most of Saturday.",
                   "Fifteen minutes with our Channel Development team, "
                   "Tuesday morning or Wednesday afternoon?"),
        ]
        rep = RG.grade_riq(turns, p3)
        by = {c.key: c.level for c in rep.criteria}
        self.assertEqual(by["riq_challenge"], "STRONG")
        self.assertTrue(rep.verdict.startswith("YES"))

    def test_negative_controls_still_do_not_match_riq_challenge_re(self):
        for line in (
            "we're fine, honestly.",
            "when that email grind piles up mid-week, what does that cost you "
            "during on-sale season?",
        ):
            self.assertIsNone(re.search(RG.RIQ_CHALLENGE_RE, line))


class CopilotPitchMarkerNarrowingTests(unittest.TestCase):
    """Surgical grader.py:114 narrowing: Microsoft Copilot in Pax8 calls is
    not a capability pitch; Procore Copilot still is."""

    def test_microsoft_copilot_in_p1_hook_and_p7_reply_not_flagged(self):
        p1_hook = (
            "Microsoft keeps pushing Copilot and AI bundles directly at small "
            "businesses, and every seat a client buys direct is margin you "
            "never see. When vendors start selling straight to your clients, "
            "what keeps your monthly recurring revenue safe?"
        )
        p7_reply = (
            "Fair enough, still figuring out Copilot yourselves. Can I ask "
            "how many of your clients have asked about it so far?"
        )
        self.assertFalse(G.mentions_capability(p1_hook))
        self.assertFalse(G.mentions_capability(p7_reply))

        hit, verdict = G.score_objection_shot(p7_reply, 1.2)
        self.assertTrue(hit)
        self.assertEqual(verdict, "FAST")

        _passes, el = riq_grid.grid_score(p1_hook, B.get_brief("P1"))
        self.assertTrue(el["no_pitch"])

    def test_procore_copilot_still_flagged_as_capability_pitch(self):
        for line in (
            "Procore Copilot pulls your RFIs for you.",
            "Procore's Copilot writes your submittals.",
        ):
            with self.subTest(line=line):
                self.assertTrue(G.mentions_capability(line))

        hit, verdict = G.score_objection_shot(
            "Fair enough, Procore Copilot handles that. How are you tracking it?",
            1.2,
        )
        self.assertFalse(hit)
        self.assertEqual(verdict, "MISS")


if __name__ == "__main__":
    unittest.main()
