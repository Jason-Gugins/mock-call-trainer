"""Pax8 RIQ drill pack: qualify.py pull banks/addendum, schema extensions,
and P1-P2 briefs."""
from __future__ import annotations

import argparse
import contextlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import grader as G
import llm_call
import qualify as Q
import riq_briefs as B


def _turn(index: int, pm_line: str, text: str) -> G.Turn:
    return G.Turn(
        index=index, stage_id="llm", expects="", pm_line=pm_line, text=text,
        onset_latency=0.8, duration=6.0, internal_gaps=[],
        is_objection=False, objection_label="", froze=False,
    )


class SchemaAndDefaultsTests(unittest.TestCase):
    def test_meddic_facts_defined_in_riq_briefs_and_reexported_in_qualify(self):
        self.assertIs(Q.MeddicFacts, B.MeddicFacts)
        m = B.MeddicFacts()
        for field in ("metrics", "economic_buyer", "decision_criteria",
                      "decision_process", "champion", "pain_echo"):
            self.assertEqual(getattr(m, field), "")

    def test_av_and_wl_briefs_keep_default_caller_company_and_meddic(self):
        for bid in ("A1", "F2", "W1", "W6"):
            with self.subTest(brief=bid):
                b = B.get_brief(bid)
                self.assertEqual(b.caller_company, "AudienceView")
                self.assertIsNone(b.meddic)
                self.assertEqual(b.pull, "")


class P1DirectCspTests(unittest.TestCase):
    def setUp(self):
        self.p1 = B.get_brief("P1")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p1.pack, "pax8")
        self.assertEqual(self.p1.caller_company, "Pax8")
        self.assertEqual(self.p1.persona, "Dan")
        self.assertEqual(self.p1.pickup, "Thirty seconds, go.")
        self.assertEqual(self.p1.pull, "M,DC")
        self.assertIn("what keeps your monthly recurring revenue safe?",
                      self.p1.challenge_hint.lower())
        self.assertIn("Copilot", self.p1.external_trigger)
        for pat in self.p1.riq_terms["R"] + self.p1.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p1.meddic, B.MeddicFacts)
        self.assertIn("Thirty or so", self.p1.meddic.metrics)
        self.assertIn("cobble", self.p1.meddic.decision_criteria)
        self.assertIn("portals", self.p1.meddic.decision_criteria)
        self.assertIn("owner", self.p1.meddic.economic_buyer.lower())

    def test_scenario_verbatim(self):
        self.assertEqual(len(self.p1.scenarios), 1)
        s = self.p1.scenarios[0]
        self.assertEqual(s.id, "P1-S1")
        self.assertEqual(s.position, "after_opener")
        self.assertEqual(
            s.setup,
            "Right after the opener, and the objection IS the hook's first answer.",
        )
        self.assertEqual(
            s.objection,
            "We're actually our own CSP, we buy direct from Microsoft.",
        )
        self.assertEqual(
            s.evidence,
            "TrueIT, a direct CSP like yours, moved off manual licensing for "
            "exactly that reason and came out with double digit margins.",
        )


class P2IncumbentTests(unittest.TestCase):
    def setUp(self):
        self.p2 = B.get_brief("P2")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p2.pack, "pax8")
        self.assertEqual(self.p2.caller_company, "Pax8")
        self.assertEqual(self.p2.persona, "Marcus")
        self.assertEqual(self.p2.pickup, "Go.")
        self.assertEqual(self.p2.pull, "DC")
        self.assertIn("five new seats", self.p2.challenge_hint.lower())
        self.assertIn("how many portals", self.p2.challenge_hint.lower())
        for pat in self.p2.riq_terms["R"] + self.p2.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p2.meddic, B.MeddicFacts)
        self.assertIn("Ingram", self.p2.meddic.decision_criteria)
        self.assertIn("Cloud was never really their thing",
                      self.p2.meddic.decision_criteria)
        self.assertIn("dozens", self.p2.meddic.metrics.lower())

    def test_scenario_verbatim(self):
        self.assertEqual(len(self.p2.scenarios), 1)
        s = self.p2.scenarios[0]
        self.assertEqual(s.id, "P2-S2")
        self.assertEqual(s.position, "after_opener")
        self.assertEqual(
            s.setup,
            "Right after the opener, before the hook has landed.",
        )
        self.assertEqual(
            s.objection,
            "Depends. Microsoft, maybe our backup vendor. Two or three portals.",
        )
        self.assertIn("F1 Information Technologies", s.evidence)
        self.assertIn("triple cloud growth", s.evidence)
        self.assertIn("forty one percent", s.evidence)
        self.assertIn("twenty two percent EBITDA", s.evidence)


class QualifyConstantsAndBanksTests(unittest.TestCase):
    def test_pax8_facts_complete(self):
        required = (
            "scale", "portal", "provisioning", "academy", "ai_stat",
            "profservices", "admin_math", "aws_msft", "close",
            "bridge", "ai_challenge",
        )
        for key in required:
            self.assertIn(key, Q.PAX8_FACTS)
            self.assertTrue(Q.PAX8_FACTS[key].strip(), key)
        self.assertIn("forty seven thousand", Q.PAX8_FACTS["scale"])
        self.assertIn("one consolidated monthly invoice", Q.PAX8_FACTS["portal"])
        self.assertIn("Channel Development", Q.PAX8_FACTS["close"])
        self.assertIn("ramp period", Q.PAX8_FACTS["bridge"])

    def test_pax8_proofs_include_scripts_and_solulan(self):
        for key in ("P1", "P2", "P3", "P4", "P7", "P8", "P9", "solulan"):
            self.assertIn(key, Q.PAX8_PROOFS)
            self.assertTrue(Q.PAX8_PROOFS[key].strip(), key)
        self.assertIn("TrueIT", Q.PAX8_PROOFS["P1"])
        self.assertIn("F1 Information Technologies", Q.PAX8_PROOFS["P2"])
        self.assertIn("Braden Business Systems", Q.PAX8_PROOFS["P3"])
        self.assertIn("LeafTech", Q.PAX8_PROOFS["P7"])
        self.assertIn("NexusTek", Q.PAX8_PROOFS["P8"])
        self.assertIn("Innovative Computing Systems", Q.PAX8_PROOFS["P9"])
        self.assertIn("Solulan", Q.PAX8_PROOFS["solulan"])

    def test_pull_question_banks_compile_and_reject_known_false_positives(self):
        self.assertEqual(set(Q.PULL_QUESTION_BANKS.keys()),
                         {"M", "E", "DC", "DP", "I", "C"})
        for letter, pats in Q.PULL_QUESTION_BANKS.items():
            self.assertTrue(pats, letter)
            for pat in pats:
                re.compile(pat)

        # Bare call/sign must NOT trigger E; bare worth it must NOT trigger DC.
        cta = ("Would fifteen minutes with our Channel Development team be "
               "worth it, Tuesday morning or Wednesday afternoon?")
        opener = ("Hi Dan, I know you weren't expecting my call. Do you mind "
                  "if I take thirty seconds to tell you why I'm calling?")
        callback_stmt = "I'll call you Thursday at two."
        for text in (cta, opener, callback_stmt):
            low = text.lower()
            for letter, pats in Q.PULL_QUESTION_BANKS.items():
                for pat in pats:
                    self.assertIsNone(
                        re.search(pat, low),
                        f"false positive: {letter} matched {text!r} via {pat}",
                    )


class NumberNormalizationAndPullCapturedTests(unittest.TestCase):
    def test_number_word_normalization(self):
        self.assertIn("30", Q.normalize_number_words("Thirty or so, small ones."))
        self.assertIn("22", Q.normalize_number_words("Twenty two, all small offices."))
        norm_time = Q.normalize_number_words("Four thirty, but make it quick.")
        self.assertIn("4", norm_time)
        self.assertIn("30", norm_time)
        self.assertNotIn("34", norm_time)
        self.assertIn(
            "400-user",
            Q.normalize_number_words("A four-hundred-user group practice moving to Azure."),
        )
        norm_hrs = Q.normalize_number_words("Ten, fifteen.")
        self.assertIn("10", norm_hrs)
        self.assertIn("15", norm_hrs)

    def test_pull_captured_script1_exchange_lands_exact_p1_letters(self):
        p1 = B.get_brief("P1")
        turns = [
            _turn(
                1,
                "We're actually our own CSP, we buy direct from Microsoft.",
                "Fair enough, that's a real position. Can I ask how many "
                "clients you're managing today?",
            ),
            _turn(
                2,
                "Thirty or so, small ones.",
                "Thirty clients, all on your own CSP setup. What happens when "
                "one of them needs something outside Microsoft, backup or "
                "endpoint security?",
            ),
        ]
        last_reply = ("Honestly, we cobble it together with a couple of "
                      "vendors. It's a lot of portals.")
        letters, note = Q.pull_captured(p1, turns, last_reply)
        self.assertEqual(letters, ["M", "DC"])
        self.assertIn("Metrics", note)
        self.assertIn("Thirty or so", note)
        self.assertIn("Decision Criteria", note)
        self.assertIn("lot of portals", note)

    def test_pull_captured_full_script1_does_not_false_positive_hook_or_cta(self):
        p1 = B.get_brief("P1")
        turns = [
            _turn(1, "Thirty seconds, go.",
                  "Hi Dan, I know you weren't expecting my call. Do you mind "
                  "if I take thirty seconds to tell you why I'm calling?"),
            _turn(2, "Thirty seconds, go.",
                  "Thanks. The reason I'm calling is the margin squeeze. "
                  "When vendors start selling straight to your clients, what "
                  "keeps your monthly recurring revenue safe?"),
            _turn(3, "We're actually our own CSP, we buy direct from Microsoft.",
                  "Fair enough, that's a real position. Can I ask how many "
                  "clients you're managing today?"),
            _turn(4, "Thirty or so, small ones.",
                  "Thirty clients, all on your own CSP setup. What happens "
                  "when one of them needs something outside Microsoft, backup "
                  "or endpoint security?"),
            _turn(5, "Honestly, we cobble it together with a couple of vendors. It's a lot of portals.",
                  "I'd rather show you than pitch you. Would fifteen minutes "
                  "with our Channel Development team be worth it, Tuesday "
                  "morning or Wednesday afternoon?"),
        ]
        letters, _note = Q.pull_captured(p1, turns, "...Tuesday could work.")
        self.assertEqual(letters, ["M", "DC"])

    def test_pull_captured_negative_control_favorite_color(self):
        p1 = B.get_brief("P1")
        turns = [_turn(1, "Thirty seconds, go.", "What's your favorite color?")]
        letters, note = Q.pull_captured(p1, turns, "Blue.")
        self.assertEqual(letters, [])
        self.assertIn("no letters captured", note.lower())

    def test_pull_captured_requires_buyer_reply_on_final_turn(self):
        p1 = B.get_brief("P1")
        turns = [
            _turn(1, "Thirty seconds, go.",
                  "Can I ask how many clients you're managing today?"),
        ]
        letters, _note = Q.pull_captured(p1, turns, "")
        self.assertEqual(letters, [])

    def test_pull_captured_script2_distributor(self):
        p2 = B.get_brief("P2")
        turns = [
            _turn(1, "Two or three portals.",
                  "Two or three portals for one client. Which distributor are "
                  "you using today?"),
        ]
        letters, note = Q.pull_captured(p2, turns, "Ingram for most of it.")
        self.assertEqual(letters, ["DC"])
        self.assertIn("Ingram", note)


class Pax8AddendumAndPrimerTests(unittest.TestCase):
    def test_pax8_addendum_content_for_p1(self):
        p1 = B.get_brief("P1")
        text = Q.pax8_addendum(p1)
        for needle in (
            "140",
            "a hundred and forty",
            "Channel Development",
            "one consolidated monthly invoice",
            "ramp period",
            "Tier 1 CSP",
            "one letter per question",
            "close only",
            "second no",
            "5.2 percent",
            "M,DC",
        ):
            self.assertIn(needle.lower(), text.lower(), f"missing {needle!r}")

    def test_pax8_addendum_empty_for_non_pax8_briefs(self):
        self.assertEqual(Q.pax8_addendum(B.get_brief("W1")), "")
        self.assertEqual(Q.pax8_addendum(B.get_brief("A1")), "")

    def test_whisper_primer_for_pax8_briefs(self):
        for bid in ("P1", "P2"):
            with self.subTest(brief=bid):
                primer = B.whisper_primer_for(B.get_brief(bid))
                for term in ("MSP", "CSP", "Pax8", "Ingram", "PSA", "seats",
                             "Copilot", "Azure", "AWS", "EBITDA",
                             "TrueIT", "LeafTech", "NexusTek"):
                    self.assertIn(term, primer)


class CallerCompanyWiringTests(unittest.TestCase):
    def _capture_system_prompt(self, brief_id: str) -> str:
        captured = {}

        def fake_transport(path, payload):
            captured["system"] = payload["messages"][0]["content"]
            return {"choices": [{"message": {"content": "[[HANGUP]]"}}]}

        args = argparse.Namespace(
            brief=brief_id, difficulty="normal", seed=1, text=True,
            max_turns=4, profile="", llm_model="test/model",
            buyer_provider="openrouter", model="tiny", fast=True,
            device=None, silence=10.0, voice="", no_ready_gate=True,
        )
        old_sessions = llm_call.SESSIONS
        with tempfile.TemporaryDirectory() as tmp:
            llm_call.SESSIONS = Path(tmp)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    llm_call.run_llm_call(args, transport=fake_transport)
            finally:
                llm_call.SESSIONS = old_sessions
        return captured["system"]

    def test_pax8_brief_sends_pax8_caller_company_in_system_prompt(self):
        sys_prompt = self._capture_system_prompt("P1")
        self.assertIn("with Pax8", sys_prompt)
        self.assertNotIn("with AudienceView", sys_prompt)

    def test_av_and_wl_briefs_keep_audienceview_caller_company(self):
        for bid in ("A1", "W1"):
            with self.subTest(brief=bid):
                sys_prompt = self._capture_system_prompt(bid)
                self.assertIn("with AudienceView", sys_prompt)


if __name__ == "__main__":
    unittest.main()
