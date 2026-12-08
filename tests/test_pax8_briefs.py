"""Pax8 RIQ drill pack: qualify.py pull banks/addendum, schema extensions,
and P1-P10 briefs."""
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


class P3MarginSkepticTests(unittest.TestCase):
    def setUp(self):
        self.p3 = B.get_brief("P3")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p3.pack, "pax8")
        self.assertEqual(self.p3.caller_company, "Pax8")
        self.assertEqual(self.p3.persona, "Priya")
        self.assertEqual(self.p3.pickup, "Make it fast.")
        self.assertEqual(self.p3.pull, "M,I")
        self.assertIn(
            "what would a marketplace have to save you a month to be worth "
            "the switch?",
            self.p3.challenge_hint.lower(),
        )
        for pat in self.p3.riq_terms["R"] + self.p3.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p3.meddic, B.MeddicFacts)
        self.assertEqual(
            self.p3.meddic.metrics,
            "Five hundred dollars and my Saturdays back.",
        )
        self.assertIn("Five hundred dollars and my Saturdays back",
                      self.p3.meddic.decision_criteria)
        self.assertIn("switching distributors is a pain",
                      self.p3.meddic.pain_echo)
        self.assertIn("Saturdays", self.p3.meddic.pain_echo)

    def test_scenario_verbatim(self):
        self.assertEqual(len(self.p3.scenarios), 1)
        s = self.p3.scenarios[0]
        self.assertEqual(s.id, "P3-S3")
        self.assertEqual(s.position, "after_opener")
        self.assertEqual(s.setup, "Right after the opener.")
        self.assertEqual(
            s.objection,
            "I don't know, a few hundred? And switching distributors is a pain.",
        )
        self.assertIn("Braden Business Systems", s.evidence)
        self.assertIn("full time job", s.evidence)
        self.assertIn("forty percent year over year", s.evidence)
        self.assertIn("doubled in three years", s.evidence)

    def test_brief_evidence_is_braden_close_proof(self):
        self.assertEqual(len(self.p3.evidence), 1)
        self.assertIn("Braden Business Systems", self.p3.evidence[0])
        self.assertIn("automated billing", self.p3.evidence[0])


class P4SmallShopTests(unittest.TestCase):
    def setUp(self):
        self.p4 = B.get_brief("P4")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p4.pack, "pax8")
        self.assertEqual(self.p4.caller_company, "Pax8")
        self.assertEqual(self.p4.persona, "Tom")
        self.assertEqual(self.p4.pickup, "Go ahead.")
        self.assertEqual(self.p4.pull, "M,E")
        self.assertIn(
            "who is helping your clients turn ai into results, you, or the "
            "internet?",
            self.p4.challenge_hint.lower(),
        )
        for pat in self.p4.riq_terms["R"] + self.p4.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p4.meddic, B.MeddicFacts)
        self.assertEqual(self.p4.meddic.metrics,
                         "Twenty two, all small offices.")
        self.assertEqual(self.p4.meddic.economic_buyer,
                         "That's... me, I guess?")

    def test_scenario_verbatim(self):
        self.assertEqual(len(self.p4.scenarios), 1)
        s = self.p4.scenarios[0]
        self.assertEqual(s.id, "P4-S4")
        self.assertEqual(s.position, "after_opener")
        self.assertEqual(s.setup, "Right after the opener.")
        self.assertEqual(
            s.objection,
            ("That's... me, I guess? But we're a three-person shop, too "
             "small for a marketplace or whatever this is."),
        )
        self.assertIn("Academy", s.evidence)
        self.assertIn("nine thousand partner organizations", s.evidence)
        self.assertIn("F1 Information Technologies", s.evidence)
        self.assertIn("forty one percent sales increase", s.evidence)

    def test_brief_evidence_is_academy_and_f1_close_proof(self):
        self.assertEqual(len(self.p4.evidence), 1)
        self.assertIn("Academy", self.p4.evidence[0])
        self.assertIn("F1 Information Technologies", self.p4.evidence[0])


class P5EmailBrushOffTests(unittest.TestCase):
    def setUp(self):
        self.p5 = B.get_brief("P5")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p5.pack, "pax8")
        self.assertEqual(self.p5.caller_company, "Pax8")
        self.assertEqual(self.p5.persona, "Elena")
        self.assertIn("ops lead", self.p5.title.lower())
        self.assertIn("gatekeeper", self.p5.title.lower())
        self.assertEqual(self.p5.pickup, "Just send me information.")
        self.assertEqual(self.p5.pull, "DC")
        self.assertIn(
            "how many hours a month does your team spend just reconciling "
            "vendor invoices?",
            self.p5.challenge_hint.lower(),
        )
        for pat in self.p5.riq_terms["R"] + self.p5.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p5.meddic, B.MeddicFacts)
        self.assertEqual(
            self.p5.meddic.decision_criteria,
            "The billing, honestly. We waste hours on it.",
        )

    def test_scenario_verbatim_and_empty_evidence(self):
        self.assertEqual(len(self.p5.scenarios), 1)
        s = self.p5.scenarios[0]
        self.assertEqual(s.id, "P5-S5")
        self.assertEqual(s.position, "after_hook")
        self.assertEqual(
            s.setup,
            "The hook has barely started when the brush-off lands.",
        )
        self.assertEqual(s.objection, "Just send me information.")
        # The pack: the win is the scoped email — "no pitch inside the
        # agreement". The evidence field stays EMPTY; a coaching note is
        # forbidden here.
        self.assertEqual(s.evidence, "")
        self.assertEqual(s.source, "Pax8 RIQ Master Framework Script 5")

    def test_brief_evidence_empty_no_pitch_inside_the_agreement(self):
        self.assertEqual(self.p5.evidence, [])


class P6ClockObjectionTests(unittest.TestCase):
    def setUp(self):
        self.p6 = B.get_brief("P6")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p6.pack, "pax8")
        self.assertEqual(self.p6.caller_company, "Pax8")
        self.assertEqual(self.p6.persona, "Ray")
        self.assertEqual(self.p6.pickup, "No time this week, we're slammed.")
        self.assertEqual(self.p6.pull, "DP")
        # No hook — non-empty documentation per required-fields test.
        self.assertEqual(
            self.p6.challenge_hint,
            "None yet, the win is the callback",
        )
        self.assertIn("whole days lost to vendor admin in busy seasons",
                      self.p6.pains)
        self.assertIn("mid-project, can't step away", self.p6.pains)
        for pat in self.p6.riq_terms["R"] + self.p6.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p6.meddic, B.MeddicFacts)
        self.assertEqual(
            self.p6.meddic.decision_process,
            "Four thirty, but make it quick.",
        )

    def test_scenario_verbatim_and_empty_evidence(self):
        self.assertEqual(len(self.p6.scenarios), 1)
        s = self.p6.scenarios[0]
        self.assertEqual(s.id, "P6-S6")
        self.assertEqual(s.position, "after_opener")
        self.assertEqual(
            s.setup,
            "The first thing he says after your opener.",
        )
        self.assertEqual(s.objection, "No time this week, we're slammed.")
        # The callback is the win — evidence stays EMPTY.
        self.assertEqual(s.evidence, "")
        self.assertEqual(s.source, "Pax8 RIQ Master Framework Script 6")

    def test_brief_evidence_empty_callback_is_the_win(self):
        self.assertEqual(self.p6.evidence, [])


class P7AiWaveTests(unittest.TestCase):
    def setUp(self):
        self.p7 = B.get_brief("P7")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p7.pack, "pax8")
        self.assertEqual(self.p7.caller_company, "Pax8")
        self.assertEqual(self.p7.persona, "Sofia")
        self.assertIn("ops lead", self.p7.title.lower())
        self.assertEqual(self.p7.pickup, "Go.")
        self.assertEqual(self.p7.pull, "C,M,I")
        self.assertIn(
            "who is helping your clients turn ai into results, you, or the "
            "internet?",
            self.p7.challenge_hint.lower(),
        )
        for pat in self.p7.riq_terms["R"] + self.p7.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p7.meddic, B.MeddicFacts)
        self.assertIn("Four or five", self.p7.meddic.metrics)
        self.assertEqual(self.p7.meddic.champion, "the clients asking")
        self.assertEqual(
            self.p7.meddic.pain_echo,
            "Nobody yet — still figuring out Copilot ourselves",
        )

    def test_scenario_verbatim(self):
        self.assertEqual(len(self.p7.scenarios), 1)
        s = self.p7.scenarios[0]
        self.assertEqual(s.id, "P7-S7")
        self.assertEqual(s.position, "after_opener")
        self.assertEqual(s.setup, "Right after the opener.")
        self.assertEqual(
            s.objection,
            "Nobody yet, honestly. We're still figuring out Copilot ourselves.",
        )
        self.assertEqual(s.evidence, Q.PAX8_PROOFS["P7"])
        self.assertIn("LeafTech", s.evidence)
        self.assertIn("seventy five percent", s.evidence)
        self.assertIn("ninety days", s.evidence)
        self.assertEqual(s.source, "Pax8 RIQ Master Framework Script 7")

    def test_brief_evidence_is_leaftech_close_proof(self):
        self.assertEqual(len(self.p7.evidence), 1)
        self.assertEqual(self.p7.evidence[0], Q.PAX8_PROOFS["P7"])


class P8RegulatedVerticalTests(unittest.TestCase):
    def setUp(self):
        self.p8 = B.get_brief("P8")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p8.pack, "pax8")
        self.assertEqual(self.p8.caller_company, "Pax8")
        self.assertEqual(self.p8.persona, "Grace")
        self.assertIn("clinics", self.p8.title.lower())
        self.assertEqual(self.p8.pickup, "Go ahead.")
        self.assertEqual(self.p8.pull, "DP,I")
        self.assertEqual(
            self.p8.challenge_hint,
            "When a client needs to move off an old platform, how does your "
            "team handle the risk question?",
        )
        for pat in self.p8.riq_terms["R"] + self.p8.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p8.meddic, B.MeddicFacts)
        self.assertEqual(
            self.p8.meddic.decision_process,
            "A four-hundred-user group practice moving to Azure. Too risky "
            "for five of us.",
        )
        self.assertIn("big-project risk", self.p8.meddic.pain_echo)

    def test_scenario_verbatim(self):
        self.assertEqual(len(self.p8.scenarios), 1)
        s = self.p8.scenarios[0]
        self.assertEqual(s.id, "P8-S8")
        self.assertEqual(s.position, "after_opener")
        self.assertEqual(s.setup, "Right after the opener.")
        self.assertEqual(
            s.objection,
            "Carefully. Honestly, we turn down big migrations sometimes.",
        )
        self.assertEqual(s.evidence, Q.PAX8_PROOFS["P8"])
        self.assertIn("NexusTek", s.evidence)
        self.assertIn("nine hundred employee healthcare", s.evidence)
        self.assertIn("two weeks", s.evidence)
        self.assertIn("zero downtime", s.evidence)
        self.assertIn("fifteen percent", s.evidence)
        self.assertEqual(s.source, "Pax8 RIQ Master Framework Script 8")

    def test_brief_evidence_is_nexustek_close_proof(self):
        self.assertEqual(len(self.p8.evidence), 1)
        self.assertEqual(self.p8.evidence[0], Q.PAX8_PROOFS["P8"])


class P9VerticalSpecialistTests(unittest.TestCase):
    def setUp(self):
        self.p9 = B.get_brief("P9")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p9.pack, "pax8")
        self.assertEqual(self.p9.caller_company, "Pax8")
        self.assertEqual(self.p9.persona, "Victor")
        self.assertIn("law firms", self.p9.title.lower())
        self.assertEqual(self.p9.pickup, "Go.")
        self.assertEqual(self.p9.pull, "M,I")
        self.assertEqual(
            self.p9.challenge_hint,
            "How are you tracking margins across your AWS clients today?",
        )
        for pat in self.p9.riq_terms["R"] + self.p9.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p9.meddic, B.MeddicFacts)
        self.assertIn("Ten, fifteen", self.p9.meddic.metrics)
        self.assertIn("hours", self.p9.meddic.metrics.lower())
        self.assertIn("Spreadsheets. Painfully", self.p9.meddic.pain_echo)

    def test_scenario_verbatim(self):
        self.assertEqual(len(self.p9.scenarios), 1)
        s = self.p9.scenarios[0]
        self.assertEqual(s.id, "P9-S9")
        self.assertEqual(s.position, "after_opener")
        self.assertEqual(s.setup, "Right after the opener.")
        self.assertEqual(s.objection, "Spreadsheets. Painfully.")
        self.assertEqual(s.evidence, Q.PAX8_PROOFS["P9"])
        self.assertIn("Innovative Computing Systems", s.evidence)
        self.assertIn("law firms", s.evidence)
        self.assertIn("AWS", s.evidence)
        self.assertIn("automated billing", s.evidence)
        self.assertIn("fifteen percent annual growth", s.evidence)
        self.assertEqual(s.source, "Pax8 RIQ Master Framework Script 9")

    def test_brief_evidence_is_ics_close_proof(self):
        self.assertEqual(len(self.p9.evidence), 1)
        self.assertEqual(self.p9.evidence[0], Q.PAX8_PROOFS["P9"])


class P10TheGauntletTests(unittest.TestCase):
    def setUp(self):
        self.p10 = B.get_brief("P10")

    def test_identity_and_pack_fields(self):
        self.assertEqual(self.p10.pack, "pax8")
        self.assertEqual(self.p10.caller_company, "Pax8")
        self.assertEqual(self.p10.persona, "Ben")
        self.assertIn("fifteen-person", self.p10.title.lower())
        self.assertEqual(
            self.p10.pickup,
            "Is this a sales call? Because I don't take them.",
        )
        self.assertEqual(self.p10.pull, "M,DC,DP")
        self.assertIn(
            "what the ai wave is doing to msps your size",
            self.p10.challenge_hint.lower(),
        )
        for pat in self.p10.riq_terms["R"] + self.p10.riq_terms["I"]:
            re.compile(pat)

    def test_meddic_facts_populated(self):
        self.assertIsInstance(self.p10.meddic, B.MeddicFacts)
        self.assertIn("Forty, more or less. All small", self.p10.meddic.metrics)
        self.assertEqual(
            self.p10.meddic.decision_criteria,
            "A day of admin... The admin. Just the admin.",
        )
        self.assertIn("Next Tuesday, maybe", self.p10.meddic.decision_process)

    def test_five_chained_scenarios_in_order_with_empty_evidence(self):
        self.assertEqual(len(self.p10.scenarios), 5)
        expected = [
            (
                "P10-G1",
                "after_opener",
                "Is this a sales call? Because I don't take them.",
            ),
            (
                "P10-G2",
                "after_hook",
                "We buy direct from Microsoft, we don't need a marketplace.",
            ),
            (
                "P10-G3",
                "mid_call",
                "And look, we're slammed as it is. We're too small to add a "
                "whole marketplace right now.",
            ),
            (
                "P10-G4",
                "mid_call",
                "And I've got no time this week anyway, so.",
            ),
            (
                "P10-G5",
                "any_point",
                "Next Tuesday, maybe. Just email me something.",
            ),
        ]
        expected_setup = (
            "Right after the opener, and five objections come in a row, "
            "every first reply an acknowledgement plus one question."
        )
        for scen, (exp_id, exp_pos, exp_obj) in zip(self.p10.scenarios, expected):
            with self.subTest(scenario=exp_id):
                self.assertEqual(scen.id, exp_id)
                self.assertEqual(scen.position, exp_pos)
                self.assertEqual(scen.setup, expected_setup)
                self.assertEqual(scen.objection, exp_obj)
                # The pack: "Proof. None spoken, correctly, the email carries it."
                self.assertEqual(scen.evidence, "")
                self.assertEqual(
                    scen.source, "Pax8 RIQ Master Framework Script 10",
                )
        # Review-corrected: "The admin. Just the admin." lives in MeddicFacts,
        # NOT as a chained objection.
        for scen in self.p10.scenarios:
            self.assertNotIn("The admin. Just the admin.", scen.objection)

    def test_brief_evidence_empty_email_carries_it(self):
        self.assertEqual(self.p10.evidence, [])


class Pax8BankWideTests(unittest.TestCase):
    def test_all_ten_p_briefs_riq_terms_compile_and_pulls_are_meddic(self):
        expected_ids = [f"P{i}" for i in range(1, 11)]
        pax8_briefs = [b for b in B.BRIEFS if b.pack == "pax8"]
        self.assertEqual([b.id for b in pax8_briefs], expected_ids)

        meddic_letters = set(Q.LETTER_ORDER)
        self.assertEqual(meddic_letters, {"M", "E", "DC", "DP", "I", "C"})

        for bid in expected_ids:
            with self.subTest(brief=bid):
                b = B.get_brief(bid)
                self.assertEqual(b.pack, "pax8")
                self.assertEqual(b.caller_company, "Pax8")
                self.assertIsInstance(b.meddic, B.MeddicFacts)
                self.assertIn("R", b.riq_terms)
                self.assertIn("I", b.riq_terms)
                self.assertTrue(b.riq_terms["R"])
                self.assertTrue(b.riq_terms["I"])
                for pat in b.riq_terms["R"] + b.riq_terms["I"]:
                    re.compile(pat)
                letters = [tok.strip() for tok in b.pull.split(",") if tok.strip()]
                self.assertTrue(letters, f"{bid}.pull empty")
                self.assertEqual(len(letters), len(set(letters)), f"{bid}.pull duplicates")
                for letter in letters:
                    self.assertIn(letter, meddic_letters, f"{bid}: invalid letter {letter!r}")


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

    def test_pull_captured_script3_margin_skeptic(self):
        p3 = B.get_brief("P3")
        turns = [
            _turn(1, "Make it fast.",
                  "What would a marketplace have to save you a month to be "
                  "worth the switch?"),
            _turn(2, "I don't know, a few hundred? And switching distributors is a pain.",
                  "Fair enough, switching is a pain. How much does that "
                  "billing admin cost you a month today?"),
        ]
        letters, note = Q.pull_captured(
            p3, turns, "Honestly? Five hundred dollars and my Saturdays back.",
        )
        self.assertEqual(letters, ["M", "I"])
        self.assertIn("Five hundred dollars and my Saturdays back", note)

    def test_pull_captured_script4_small_shop(self):
        p4 = B.get_brief("P4")
        turns = [
            _turn(1, "Go ahead.",
                  "Fair enough. Can I ask how many clients you're managing "
                  "right now?"),
            _turn(2, "Twenty two, all small offices.",
                  "Twenty two clients. Are you the owner?"),
        ]
        letters, note = Q.pull_captured(p4, turns, "That's... me, I guess?")
        self.assertEqual(letters, ["M", "E"])
        self.assertIn("Twenty two", note)
        self.assertIn("That's... me, I guess?", note)

    def test_pull_captured_script5_email_brush_off(self):
        p5 = B.get_brief("P5")
        turns = [
            _turn(1, "Just send me information.",
                  "Happy to. So it isn't a brochure, what's the one thing "
                  "worth covering, the billing side or the AI piece?"),
        ]
        letters, note = Q.pull_captured(
            p5, turns, "The billing, honestly. We waste hours on it.",
        )
        self.assertEqual(letters, ["DC"])
        self.assertIn("The billing, honestly", note)

    def test_pull_captured_script6_clock_objection(self):
        p6 = B.get_brief("P6")
        turns = [
            _turn(1, "No time this week, we're slammed.",
                  "You're right, I caught you mid-thing. What time works to "
                  "call you back for five minutes?"),
        ]
        letters, note = Q.pull_captured(
            p6, turns, "Four thirty, but make it quick.",
        )
        self.assertEqual(letters, ["DP"])
        self.assertIn("Four thirty, but make it quick.", note)

    def test_pull_captured_script7_ai_wave(self):
        p7 = B.get_brief("P7")
        turns = [
            _turn(1, "Go.",
                  "Who is helping your clients turn AI into results, you, "
                  "or the internet?"),
            _turn(2, "Nobody yet, honestly. We're still figuring out Copilot ourselves.",
                  "Still figuring out Copilot. How many of your clients have "
                  "asked about it so far?"),
            _turn(3, "Four or five.",
                  "Who else is pushing for Copilot on your clients' side?"),
        ]
        letters, note = Q.pull_captured(
            p7, turns, "Clients are pushing for Copilot, and Dana handles our rollout.",
        )
        self.assertEqual(letters, ["M", "I", "C"])
        self.assertIn("Copilot", note)
        self.assertIn("Four or five", note)
        self.assertIn("Dana handles", note)

    def test_pull_captured_script8_regulated_vertical(self):
        p8 = B.get_brief("P8")
        turns = [
            _turn(1, "Go ahead.",
                  "When a client needs to move off an old platform, how does "
                  "your team handle the risk question?"),
            _turn(2, "Carefully. Honestly, we turn down big migrations sometimes.",
                  "You turn them down. Have you passed on a big migration "
                  "recently?"),
        ]
        letters, note = Q.pull_captured(
            p8,
            turns,
            "A four-hundred-user group practice moving to Azure. Too risky for five of us.",
        )
        self.assertEqual(letters, ["DP", "I"])
        self.assertIn("four-hundred-user", note)
        self.assertIn("turn down", note)

    def test_pull_captured_script9_vertical_specialist(self):
        p9 = B.get_brief("P9")
        turns = [
            _turn(1, "Go.",
                  "How are you tracking margins across your AWS clients today?"),
            _turn(2, "Spreadsheets. Painfully.",
                  "Spreadsheets, painfully. How many hours does that cost you "
                  "a month?"),
        ]
        letters, note = Q.pull_captured(p9, turns, "Ten, fifteen.")
        self.assertEqual(letters, ["M", "I"])
        self.assertIn("Ten, fifteen.", note)
        self.assertIn("Spreadsheets. Painfully.", note)

    def test_pull_captured_script10_gauntlet(self):
        p10 = B.get_brief("P10")
        turns = [
            _turn(1, "We buy direct from Microsoft, we don't need a marketplace.",
                  "Fair enough, that's a real position. How many clients are "
                  "you managing through that direct setup?"),
            _turn(2, "Forty, more or less. All small.",
                  "You're right, I caught you mid-thing. When would be a better "
                  "time to call you back for five minutes?"),
            _turn(3, "Next Tuesday, maybe. Just email me something.",
                  "Happy to. So it isn't a brochure, what's the one thing "
                  "worth covering, the admin side or the AI piece?"),
        ]
        letters, note = Q.pull_captured(p10, turns, "The admin. Just the admin.")
        self.assertEqual(letters, ["M", "DC", "DP"])
        self.assertIn("Forty, more or less. All small.", note)
        self.assertIn("The admin. Just the admin.", note)
        self.assertIn("Next Tuesday, maybe", note)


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
        for bid in tuple(f"P{i}" for i in range(1, 11)):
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
