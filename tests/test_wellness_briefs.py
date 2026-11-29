"""WellnessLiving briefs: schema extension + W1-W5, full RIQ, pack-faithful."""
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


class W2Tests(unittest.TestCase):
    """W2 — The Incumbent: Mindbody on the desk, a fresh renewal on the wall."""

    def setUp(self):
        self.w2 = B.get_brief("W2")

    def test_identity_and_riq_terms(self):
        self.assertEqual(self.w2.pack, "wl")
        self.assertEqual(self.w2.persona, "Leo")     # Natural Selection's owner
        self.assertEqual(self.w2.title, "Owner running Mindbody")
        self.assertEqual(self.w2.play, "Incumbent / The Sore-Spot Play")
        self.assertIn("retention", " ".join(self.w2.riq_terms["R"]))
        self.assertIn("which part of it still leaves your team doing things "
                      "by hand?", self.w2.challenge_hint)
        for p in self.w2.riq_terms["R"] + self.w2.riq_terms["I"]:
            re.compile(p)

    def test_incumbent_riq_terms_bank(self):
        joined = " ".join(self.w2.riq_terms["I"])
        for needle in ("mindbody", "renew", "perfectmind", "incumbent", "april"):
            self.assertIn(needle, joined)

    def test_scenarios_scripts_5_and_6_verbatim(self):
        by_id = {s.id: s for s in self.w2.scenarios}
        self.assertEqual(set(by_id), {"W2-S5", "W2-S6"})
        s5 = by_id["W2-S5"]
        self.assertEqual(s5.position, "mid_call")
        self.assertEqual(
            s5.setup,
            "R, annual retention is about two-thirds. I, they are running "
            "Mindbody. Q, where does it still leave you doing things by hand?")
        self.assertEqual(s5.objection, "We already use Mindbody.")
        self.assertEqual(
            s5.evidence,
            "PeaceCore Studios ran Mindbody, then grew 488% in five years "
            "after switching.")
        self.assertEqual(s5.source, "Owner pack Script 5 + Arsenal")
        s6 = by_id["W2-S6"]
        self.assertEqual(s6.position, "mid_call")
        self.assertEqual(
            s6.setup,
            "R, annual retention is about two-thirds. I, a recent renewal. "
            "Q, what would make next year cheaper to run than this one?")
        self.assertEqual(s6.objection,
                         "We just renewed with Mindbody. You're a year early.")
        self.assertEqual(
            s6.evidence,
            "Neaumix Fit scaled from 2 to 13 locations on one login.")
        self.assertEqual(s6.source, "Owner pack Script 6 + Arsenal")

    def test_evidence_lines_sayable_in_one_breath(self):
        # Arsenal rule: business name + one number, <=15 spoken words.
        for s in self.w2.scenarios:
            if s.evidence:
                self.assertLessEqual(len(s.evidence.split()), 15, s.id)
        for line in self.w2.evidence:
            self.assertLessEqual(len(line.split()), 15, line)

    def test_brief_evidence_arms_the_buyer(self):
        joined = " | ".join(self.w2.evidence)
        self.assertIn("PeaceCore Studios ran Mindbody, then grew 488% in five "
                      "years after switching.", joined)
        self.assertIn("Advantage Personal Training grew 395% over nine years "
                      "on this platform.", joined)
        self.assertIn("Neaumix Fit scaled from 2 to 13 locations on one login "
                      "and boosted collections 20%.", joined)
        self.assertIn("WellnessLiving is much easier to use than Mindbody.",
                      joined)              # Natural Selection's own quote

    def test_pickup_lines_are_the_pack_openers(self):
        self.assertEqual(self.w2.pickup, "This is Leo.")
        for line in ("We already use Mindbody. You're a year early.",
                     "It works, we're fine.",
                     "Ninety seconds, I've got a class."):
            self.assertIn(line, self.w2.objections)

    def test_script5_scores_note_chain(self):
        # The pack's scores-note for Script 5: acknowledge, one question, no
        # product — the grader's three flags must read the model response
        # exactly that way.
        s5 = next(s for s in self.w2.scenarios if s.id == "W2-S5")
        self.assertEqual(s5.objection, "We already use Mindbody.")
        response = ("That makes sense. Which part of it still leaves your "
                    "team doing things by hand?")
        self.assertTrue(G.is_acknowledged(response))
        self.assertTrue(G.has_question(response))
        self.assertFalse(G.mentions_capability(response))

    def test_script2_clean_exit_exception(self):
        # The pack's ONE exception: Script 2's second no is answered with a
        # clean exit that asks nothing — and the pack calls that the right
        # line.  The grader logs question=N; pinned here as correct.
        response = ("Fair enough. I'll leave it there. I'll send one short "
                    "email so you have it, and I won't chase. Have a good one.")
        self.assertTrue(G.is_acknowledged(response))
        self.assertFalse(G.has_question(response))


class W3Tests(unittest.TestCase):
    """W3 — The Burn Scar + Price: a failed switch and a tight margin."""

    def setUp(self):
        self.w3 = B.get_brief("W3")

    def test_identity_and_riq_terms(self):
        self.assertEqual(self.w3.pack, "wl")
        self.assertEqual(self.w3.persona, "Rosie")
        self.assertEqual(self.w3.title, "Owner of a small studio")
        self.assertEqual(self.w3.play, "Switching / The Migration-Assurance Play")
        self.assertIn("retention", " ".join(self.w3.riq_terms["R"]))
        self.assertIn("what failed, the software or the setup?",
                      self.w3.challenge_hint)
        for p in self.w3.riq_terms["R"] + self.w3.riq_terms["I"]:
            re.compile(p)

    def test_burn_scar_riq_terms_bank(self):
        joined = " ".join(self.w3.riq_terms["I"])
        for needle in ("tried software", "disaster", "migration", "afford",
                       "small studio", "training"):
            self.assertIn(needle, joined)

    def test_scenarios_scripts_12_and_7_verbatim(self):
        by_id = {s.id: s for s in self.w3.scenarios}
        self.assertEqual(set(by_id), {"W3-S12", "W3-S7"})
        s12 = by_id["W3-S12"]
        self.assertEqual(s12.position, "any_point")
        self.assertEqual(
            s12.setup,
            "R, annual retention is about two-thirds. I, a failed switch two "
            "years ago. Q, what failed, the software or the setup?")
        self.assertEqual(
            s12.objection,
            "We tried software like this two years ago. It was a disaster.")
        self.assertEqual(
            s12.evidence,
            "PeaceCore's data, memberships and schedules were migrated for "
            "them.")
        self.assertEqual(s12.source, "Owner pack Script 12 + Arsenal")
        s7 = by_id["W3-S7"]
        self.assertEqual(s7.position, "after_pain")
        self.assertEqual(
            s7.setup,
            "R, annual retention is about two-thirds. I, a small studio.")
        self.assertEqual(
            s7.objection,
            "We're a small studio. We can't afford software. How much is "
            "this, anyway?")
        self.assertEqual(
            s7.evidence,
            "Mississauga Fine Arts grew 75% once recurring payments replaced "
            "chasing.")
        self.assertEqual(s7.source, "Owner pack Script 7 + Arsenal")

    def test_evidence_lines_sayable_in_one_breath(self):
        for s in self.w3.scenarios:
            if s.evidence:
                self.assertLessEqual(len(s.evidence.split()), 15, s.id)
        for line in self.w3.evidence:
            self.assertLessEqual(len(line.split()), 15, line)

    def test_pickup_lines_are_the_pack_openers(self):
        self.assertEqual(self.w3.pickup, "This is Rosie.")
        for line in ("If this is another software pitch, we're done.",
                     "We can't afford software.",
                     "Fast — I've got clients."):
            self.assertIn(line, self.w3.objections)


class W4Tests(unittest.TestCase):
    """W4 — The Gatekeepers: a partner, a manager, or a front desk between
    you and the owner — answered by multi-threading, not by a stat."""

    def setUp(self):
        self.w4 = B.get_brief("W4")

    def test_identity_and_riq_terms(self):
        self.assertEqual(self.w4.pack, "wl")
        self.assertEqual(self.w4.persona, "Priya")   # Script 10 names the owner
        self.assertEqual(self.w4.title, "Studio owner behind a gatekeeper")
        self.assertEqual(self.w4.play, "Champion / The Multi-Thread Play")
        self.assertIn("retention", " ".join(self.w4.riq_terms["R"]))
        self.assertIn("what's she going to want to know first?",
                      self.w4.challenge_hint)
        for p in self.w4.riq_terms["R"] + self.w4.riq_terms["I"]:
            re.compile(p)

    def test_gatekeeper_riq_terms_bank(self):
        joined = " ".join(self.w4.riq_terms["I"])
        for needle in ("partner", "manager", "front desk", "owner", "dana"):
            self.assertIn(needle, joined)

    def test_dana_is_the_manager_never_the_persona(self):
        # Dana is Script 9's manager: she lives in the status quo admissions
        # and the I-term bank, never as the brief's persona.
        self.assertIn("Dana handles the software", self.w4.status_quo)
        self.assertIsNotNone(re.search(r"\bdana\b", self.w4.status_quo.lower()))
        self.assertNotEqual(self.w4.persona, "Dana")

    def test_scenarios_scripts_8_9_10_verbatim(self):
        by_id = {s.id: s for s in self.w4.scenarios}
        self.assertEqual(set(by_id), {"W4-S8", "W4-S9", "W4-S10"})
        s8 = by_id["W4-S8"]
        self.assertEqual(s8.position, "after_price")
        self.assertEqual(
            s8.setup,
            "After the question, once price has come up. I, a co-owner who "
            "controls the money.")
        self.assertEqual(
            s8.objection,
            "I'd have to run it by my business partner. She handles the money.")
        self.assertEqual(s8.evidence, "")   # the play is multi-threading, not a stat
        self.assertEqual(s8.source, "Owner pack Script 8")
        s9 = by_id["W4-S9"]
        self.assertEqual(s9.position, "mid_call")
        self.assertEqual(
            s9.setup,
            "R, annual retention is about two-thirds. I, the owner has a "
            "manager. Q, how many members haven't been in for a month?")
        self.assertEqual(
            s9.objection,
            "My manager handles all of that. I don't get involved in the "
            "software.")
        self.assertEqual(
            s9.evidence,
            "Karaté Sportif grew to 10,000 students across 42 locations.")
        self.assertEqual(s9.source, "Owner pack Script 9 + Arsenal")
        s10 = by_id["W4-S10"]
        self.assertEqual(s10.position, "gate")
        self.assertEqual(s10.setup, "You asked for the owner and got the front desk.")
        self.assertEqual(s10.objection, "I'm not the owner, I just run the front desk.")
        self.assertEqual(s10.evidence, "")   # the champion asks to be included
        self.assertEqual(s10.source, "Owner pack Script 10")

    def test_evidence_lines_sayable_in_one_breath(self):
        # Arsenal rule: business name + one number, <=15 spoken words.
        for s in self.w4.scenarios:
            if s.evidence:
                self.assertLessEqual(len(s.evidence.split()), 15, s.id)

    def test_pickup_lines_are_the_pack_openers(self):
        self.assertEqual(self.w4.pickup, "This is Priya.")
        for line in ("I don't take sales calls.",
                     "My manager handles all of that.",
                     "Make it quick, I'm mid-class."):
            self.assertIn(line, self.w4.objections)


class W5Tests(unittest.TestCase):
    """W5 — The Boutique Pushback: 'your numbers don't apply' and app-refusing
    members, answered with honest sourcing instead of a bigger statistic."""

    def setUp(self):
        self.w5 = B.get_brief("W5")

    def test_identity_and_riq_terms(self):
        self.assertEqual(self.w5.pack, "wl")
        self.assertEqual(self.w5.persona, "Deb")     # fresh name; no AV collision
        self.assertEqual(self.w5.title, "Owner of a small boutique studio")
        self.assertEqual(self.w5.play, "Boutique / The Honest-Sourcing Play")
        self.assertIn("retention", " ".join(self.w5.riq_terms["R"]))
        self.assertIn(r"\bno-?shows?\b", self.w5.riq_terms["R"])   # benchmark
        self.assertIn("when someone cancels at the last minute, how do you "
                      "fill that spot?", self.w5.challenge_hint)
        for p in self.w5.riq_terms["R"] + self.w5.riq_terms["I"]:
            re.compile(p)

    def test_honest_sourcing_lives_in_the_r_text(self):
        # Script 14's honest answer ("industry roundups, not a study I can
        # name, so treat it as rough") is caller behavior — the buyer-facing
        # framing must live in the R text the buyer sees.
        self.assertIn("industry roundups", self.w5.external_trigger)
        self.assertIn("not a named study", self.w5.external_trigger)

    def test_boutique_riq_terms_bank(self):
        joined = " ".join(self.w5.riq_terms["I"])
        for needle in ("boutique", "spin", "waitlist", "older", "app",
                       "group chat"):
            self.assertIn(needle, joined)

    def test_scenarios_scripts_14_13_4_verbatim(self):
        by_id = {s.id: s for s in self.w5.scenarios}
        self.assertEqual(set(by_id), {"W5-S14", "W5-S13", "W5-S4"})
        s14 = by_id["W5-S14"]
        self.assertEqual(s14.position, "mid_call")
        self.assertEqual(
            s14.setup,
            "R, no-shows of 10 to 20 percent in group classes at boutique "
            "studios without a strict cancellation window. I, evening classes "
            "are waitlisted. Q, when someone cancels at the last minute, how "
            "do you fill that spot?")
        self.assertEqual(
            s14.objection,
            "Hold on. Those gym numbers don't apply to us. We're a "
            "thirty-person spin studio.")
        self.assertEqual(
            s14.evidence,
            "Farm Girl Fitness doubled revenue after switching from Glofox.")
        self.assertEqual(s14.source, "Owner pack Script 14 + Arsenal")
        s13 = by_id["W5-S13"]
        self.assertEqual(s13.position, "mid_call")
        self.assertEqual(
            s13.setup,
            "R, annual retention is about two-thirds. I, an older member "
            "base. Q, how do your members book today?")
        self.assertEqual(
            s13.objection,
            "Our members are older. They don't use apps, they want to walk "
            "in and book at the desk.")
        self.assertEqual(s13.source, "Owner pack Script 13")
        s4 = by_id["W5-S4"]
        self.assertEqual(s4.position, "after_pain")
        self.assertEqual(
            s4.setup,
            "After the hook and the question, once they have told you one pain.")
        self.assertEqual(s4.objection, "Send me an email and I'll take a look.")
        self.assertEqual(
            s4.evidence,
            "Divine Med Spa evaluated seven systems before choosing this one.")
        self.assertEqual(s4.source, "Owner pack Script 4 + Arsenal")

    def test_script13_carries_no_statistic_on_purpose(self):
        # The pack deliberately uses NO statistic on Script 13 — a weak
        # number would undo the trust.  The scenario must stay unarmed.
        s13 = next(s for s in self.w5.scenarios if s.id == "W5-S13")
        self.assertEqual(s13.evidence, "")

    def test_breathe_row_is_brief_level_evidence_not_a_scenario(self):
        # The Arsenal row "Honestly, we don't have that problem." → Breathe
        # has no script of its own and the pack gives it no setup line, so it
        # rides as brief-level evidence — never invented into a scenario.
        self.assertIn("Breathe Hot Yoga runs without a front desk and nearly "
                      "doubled revenue.", self.w5.evidence)
        objections = [s.objection for s in self.w5.scenarios]
        self.assertNotIn("Honestly, we don't have that problem.", objections)
        self.assertIn("Honestly, we don't have that problem.",
                      self.w5.objections)      # apathetic pickup, bare pool

    def test_evidence_lines_sayable_in_one_breath(self):
        for s in self.w5.scenarios:
            if s.evidence:
                self.assertLessEqual(len(s.evidence.split()), 15, s.id)
        for line in self.w5.evidence:
            self.assertLessEqual(len(line.split()), 15, line)

    def test_pickup_lines_are_the_pack_openers(self):
        self.assertEqual(self.w5.pickup, "Hold on — who is this?")
        for line in ("Those gym numbers don't apply to us.",
                     "Honestly, we don't have that problem.",
                     "I've got a class in five."):
            self.assertIn(line, self.w5.objections)


if __name__ == "__main__":
    unittest.main()
