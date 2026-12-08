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


class Pax8GoldenFixtureTests(unittest.TestCase):
    """Golden acceptance over tests/data/pax8_scripts.txt: ten pulls through
    the real qualify banks + per-close-type assertions (two-time offers ONLY
    on the seven meeting-close briefs; email-with-next-step on P5/P10;
    callback with NO hook line on P6)."""

    GOLDEN = Path(__file__).resolve().parent / "data" / "pax8_scripts.txt"

    MEETING_CLOSE_BRIEFS = ("P1", "P2", "P3", "P4", "P7", "P8", "P9")
    EMAIL_CLOSE_BRIEFS = ("P5", "P10")
    CALLBACK_CLOSE_BRIEFS = ("P6",)

    # Primary MEDDIC letter expected from each brief's golden fixture line
    # paired with that brief's real MeddicFacts buyer reply.
    EXPECTED_PRIMARY_LETTER = {
        "P1": "M",
        "P2": "DC",
        "P3": "M",
        "P4": "M",
        "P5": "DC",
        "P6": "DP",
        "P7": "M",
        "P8": "DP",
        "P9": "M",
        "P10": "M",
    }

    BUYER_REPLY_FIELD = {
        "P1": "metrics",
        "P2": "decision_criteria",
        "P3": "metrics",
        "P4": "metrics",
        "P5": "decision_criteria",
        "P6": "decision_process",
        "P7": "metrics",
        "P8": "decision_process",
        "P9": "metrics",
        "P10": "metrics",
    }

    EMAIL_CLOSES = {
        "P5": (
            "I'll send you a one-page breakdown on billing right after this "
            "call — how partners your size got seven to ten hours a month "
            "back — and if it resonates we can put fifteen minutes on the "
            "calendar."
        ),
        "P10": (
            "I'll send you a one-page overview on cutting out the admin — "
            "how partners your size got seven to ten hours a month back — "
            "and if it resonates we can pick it up next Tuesday."
        ),
    }

    CALLBACK_CLOSE = (
        "Great, I'll call you back at four thirty for five minutes."
    )

    def load_golden(self):
        entries = []
        for raw in self.GOLDEN.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            tag, sep, text = line.partition(":")
            self.assertTrue(sep, f"fixture line missing script prefix: {raw!r}")
            entries.append((tag.strip(), text.strip()))
        return entries

    def test_fixture_has_all_ten_briefs_verbatim_hooks_and_no_pitch(self):
        entries = self.load_golden()
        self.assertEqual(
            [tag for tag, _ in entries],
            [f"P{i}" for i in range(1, 11)],
        )
        for tag, text in entries:
            with self.subTest(brief=tag):
                brief = B.get_brief(tag)
                self.assertFalse(
                    G.mentions_capability(text),
                    f"{tag} fixture line triggered capability pitch: {text!r}",
                )
                if tag == "P6":
                    # P6 has NO hook — callback play answering Ray's objection.
                    self.assertEqual(
                        brief.challenge_hint,
                        "None yet, the win is the callback",
                    )
                    self.assertIsNone(
                        re.search(RG.RIQ_CHALLENGE_RE, text.lower()),
                        f"P6 should have no hook line: {text!r}",
                    )
                    self.assertTrue(G.is_acknowledged(text))
                    self.assertTrue(G.has_question(text))
                elif tag == "P10":
                    # P10 starts with the short AI lead-in, then full hook.
                    self.assertIn(
                        "what the ai wave is doing to msps your size",
                        text.lower(),
                    )
                else:
                    self.assertTrue(
                        text.startswith(brief.challenge_hint),
                        f"{tag} fixture line should open with verbatim hook "
                        f"{brief.challenge_hint!r}, got {text!r}",
                    )

    def test_all_ten_briefs_capture_at_least_one_pull_letter(self):
        for tag, text in self.load_golden():
            with self.subTest(brief=tag):
                brief = B.get_brief(tag)
                pm_line = brief.scenarios[0].objection
                buyer_reply = getattr(
                    brief.meddic, self.BUYER_REPLY_FIELD[tag],
                )
                self.assertTrue(buyer_reply, f"{tag} missing buyer reply fact")

                turns = [
                    G.Turn(
                        index=1, stage_id="llm", expects="",
                        pm_line=pm_line, text=text,
                        onset_latency=0.9, duration=6.0, internal_gaps=[],
                        is_objection=False, objection_label="", froze=False,
                    ),
                ]
                letters, note = Q.pull_captured(brief, turns, buyer_reply)
                self.assertGreaterEqual(
                    len(letters), 1,
                    f"{tag} captured 0 pull letters on {text!r} / {buyer_reply!r}",
                )
                self.assertIn(
                    self.EXPECTED_PRIMARY_LETTER[tag],
                    letters,
                    f"{tag} expected {self.EXPECTED_PRIMARY_LETTER[tag]} in {letters}",
                )
                self.assertTrue(note.startswith("Qualification pulled:"))
                self.assertIn(buyer_reply, note)

    def test_seven_meeting_close_briefs_yield_exact_two_time_offers(self):
        for bid in self.MEETING_CLOSE_BRIEFS:
            with self.subTest(brief=bid):
                brief = B.get_brief(bid)
                close_line = f"{Q.PAX8_PROOFS[bid]} {Q.PAX8_FACTS['close']}"
                offers = RG.riq_time_offers(close_line)
                self.assertEqual(offers, ["tuesday", "wednesday"])
                level, _detail = RG._cta_level(offers, close_line)
                self.assertEqual(level, RG.STRONG)
                self.assertEqual(brief.evidence, [Q.PAX8_PROOFS[bid]])

    def test_email_and_callback_closes_yield_no_false_two_time_offers(self):
        all_ten = (
            set(self.MEETING_CLOSE_BRIEFS)
            | set(self.EMAIL_CLOSE_BRIEFS)
            | set(self.CALLBACK_CLOSE_BRIEFS)
        )
        self.assertEqual(all_ten, {f"P{i}" for i in range(1, 11)})

        for bid in self.EMAIL_CLOSE_BRIEFS:
            with self.subTest(brief=bid, close_type="email"):
                brief = B.get_brief(bid)
                close_line = self.EMAIL_CLOSES[bid]
                offers = RG.riq_time_offers(close_line)
                self.assertEqual(offers, [])
                self.assertIsNotNone(
                    re.search(RG.LOW_FRICTION_RE, close_line.lower()),
                )
                level, _detail = RG._cta_level(offers, close_line)
                self.assertEqual(level, RG.PASS)
                self.assertEqual(brief.evidence, [])
                for scen in brief.scenarios:
                    self.assertEqual(scen.evidence, "")

        for bid in self.CALLBACK_CLOSE_BRIEFS:
            with self.subTest(brief=bid, close_type="callback"):
                brief = B.get_brief(bid)
                offers = RG.riq_time_offers(self.CALLBACK_CLOSE)
                self.assertEqual(offers, [])
                self.assertIsNotNone(
                    re.search(RG.CALLBACK_RE, self.CALLBACK_CLOSE.lower()),
                )
                level, _detail = RG._cta_level(offers, self.CALLBACK_CLOSE)
                self.assertEqual(level, RG.PASS)
                self.assertEqual(brief.evidence, [])
                self.assertEqual(brief.scenarios[0].evidence, "")

    def test_negative_controls_capture_zero_pull_letters(self):
        p1 = B.get_brief("P1")
        controls = [
            ("color_question", "What's your favorite color?", "Blue."),
            ("pax8_cta", Q.PAX8_FACTS["close"], "Tuesday works."),
            (
                "permissive_opener",
                "Hi Dan, I know you weren't expecting my call. Do you mind "
                "if I take thirty seconds to tell you why I'm calling?",
                "Thirty seconds, go.",
            ),
            ("plain_ack", "Fair enough, that makes sense.", "Yeah, we're fine."),
        ]
        for label, cand_line, buyer_reply in controls:
            with self.subTest(control=label):
                turns = [
                    G.Turn(
                        index=1, stage_id="llm", expects="",
                        pm_line="Thirty seconds, go.", text=cand_line,
                        onset_latency=0.8, duration=4.0, internal_gaps=[],
                        is_objection=False, objection_label="", froze=False,
                    ),
                ]
                letters, note = Q.pull_captured(p1, turns, buyer_reply)
                self.assertEqual(letters, [], f"{label} leaked {letters}: {note}")


if __name__ == "__main__":
    unittest.main()
