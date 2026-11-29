"""WellnessLiving briefs: schema extension + W1, full RIQ, pack-faithful."""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import riq_briefs as B
import grader as G
import riq_grade as RG


class SchemaTests(unittest.TestCase):
    def test_new_fields_default_cleanly(self):
        b = B.get_brief("A1")                     # AV brief, built before the fields
        self.assertEqual(b.pack, "")
        self.assertEqual(b.evidence, [])
        self.assertEqual(b.scenarios, [])

    def test_objection_scenario_shape(self):
        w1 = B.get_brief("W1")
        s = w1.scenarios[0]
        for field in ("setup", "objection", "position", "evidence", "source"):
            self.assertTrue(hasattr(s, field))
            self.assertTrue(getattr(s, field).strip() or field == "evidence")
        re.compile("")  # placeholder no-op; real regex checks live in brief tests


class W1Tests(unittest.TestCase):
    def setUp(self):
        self.w1 = B.get_brief("W1")

    def test_identity_and_riq_terms(self):
        self.assertEqual(self.w1.pack, "wl")
        self.assertEqual(self.w1.persona, "Sam")     # pack Script 3: "Ask for Sam."
        self.assertIn("retention", " ".join(self.w1.riq_terms["R"]))
        for p in self.w1.riq_terms["R"] + self.w1.riq_terms["I"]:
            re.compile(p)

    def test_full_call_script1_grades_well(self):
        # Script 1's caller lines, verbatim, through the real RIQ grader.
        lines = [
            "Hey, I know you weren't expecting my call. Do you mind if I take "
            "30 seconds to tell you why I'm calling?",
            "Thanks. The reason I'm calling is retention. Industry benchmarks "
            "put annual gym retention around two-thirds, so the average gym "
            "replaces about a third of its members every year. And I saw "
            "you've already got your January challenge up. So what are you "
            "doing to make sure the people who sign up this January are still "
            "members in the summer?",
            "Fair enough. Can I ask, fine on signups, or fine on how many are "
            "left by the summer?",
            "That's an honest answer. Can I ask how many locations you're running?",
            "And what are you using for bookings right now?",
            "Would it be worth a demo with one of our account executives? "
            "I've got Tuesday morning or Wednesday afternoon.",
        ]
        rep = RG.grade_riq(
            [G.Turn(index=i, stage_id="llm", expects="", pm_line="", text=t,
                    onset_latency=0.8, duration=10.0, internal_gaps=[],
                    is_objection=False, objection_label="", froze=False)
             for i, t in enumerate(lines, 1)],
            self.w1)
        self.assertGreaterEqual(rep.passed_count, 4)
        self.assertTrue(rep.verdict.startswith("YES"))
        # The pack's headline challenge Q itself must be the detector's hit
        # (review finding: without the RIQ_CHALLENGE_RE extension, challenge
        # passes only by accident of the 'how many' follow-ups).
        self.assertTrue(re.search(RG.RIQ_CHALLENGE_RE, lines[1].lower()))

    def test_scenarios_cover_scripts_1_2_3_11(self):
        setups = " | ".join(s.setup for s in self.w1.scenarios)
        self.assertIn("After the opener, before the hook", setups)   # Script 2
        self.assertIn("Any point in the call", setups)               # Script 3
        self.assertIn("The first thing they say after your opener", setups)  # Script 11
        objections = [s.objection for s in self.w1.scenarios]
        self.assertIn("We're fine where we are, thanks.", objections)
        self.assertIn("Not interested.", objections)
        self.assertIn("I don't have time for this.", objections)
        self.assertIn("Is this a sales call? Because I don't take them.", objections)

    def test_script1_scenario_needs_no_evidence(self):
        # The pack scores Script 1: "No case study was needed, because the
        # question did the work."  Its scenario carries no armed line.
        fine = next(s for s in self.w1.scenarios
                    if s.objection.startswith("We're fine"))
        self.assertEqual(fine.evidence, "")


if __name__ == "__main__":
    unittest.main()
