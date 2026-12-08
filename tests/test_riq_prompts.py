"""Master prompt builder: RIQ rules, brief injection, difficulty, output format."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import riq_briefs as B
import riq_prompts as P


class SystemPromptTests(unittest.TestCase):
    def setUp(self):
        self.brief = B.get_brief("A1")
        self.sys = P.build_system_prompt(self.brief, difficulty="normal")

    def test_identity_and_brief_injection(self):
        self.assertIn(self.brief.persona, self.sys)
        self.assertIn(self.brief.title, self.sys)
        self.assertIn(self.brief.external_trigger, self.sys)     # R in prompt
        self.assertIn(self.brief.internal_signal, self.sys)      # I in prompt
        self.assertIn(self.brief.status_quo, self.sys)           # private answer
        for pain in self.brief.pains[:2]:
            self.assertIn(pain, self.sys)

    def test_riq_and_taxonomy_rules_present(self):
        for needle in ("Research", "Insight", "Questioning", "challenge question",
                       "external trigger", "internal signal",
                       "positive triggers sell growth, negative sell efficiency",
                       "neutral triggers build rapport",
                       "ONE question", "NO stage directions",
                       "reveal you are an AI", "[[HANGUP]]"):
            self.assertIn(needle, self.sys)

    def test_difficulty_variants_differ(self):
        normal = P.build_system_prompt(self.brief, "normal")
        hostile = P.build_system_prompt(self.brief, "hostile")
        self.assertIn("skeptical but fair", normal)
        self.assertNotIn("end the call in ten seconds", normal)
        self.assertIn("end the call in ten seconds", hostile)

    def test_output_format_rules(self):
        for needle in ("1-3 short spoken sentences", "[[HANGUP]]",
                       "NO stage directions"):
            self.assertIn(needle, self.sys)

    def test_invalid_difficulty_raises(self):
        with self.assertRaises(ValueError):
            P.build_system_prompt(self.brief, difficulty="furious")


class GroundTruthAddendumTests(unittest.TestCase):
    """Buyer-brain addendum (riq_briefs.buyer_addendum) injection, Task 6."""

    def setUp(self):
        self.wl = B.get_brief("W3")
        self.av = B.get_brief("A1")
        self.addendum = B.buyer_addendum(self.wl)

    def test_wellness_addendum_injected_with_needles(self):
        sys = P.build_system_prompt(self.wl, "normal",
                                    extra_context=self.addendum)
        for needle in ("$69", "Account Executive can confirm",
                       "most owners I talk to"):
            self.assertIn(needle, sys)
        self.assertIn("## Ground truth for this call", sys)
        self.assertIn(self.addendum, sys)   # whole block, verbatim

    def test_addendum_sits_after_rules_before_output_format(self):
        sys = P.build_system_prompt(self.wl, "normal",
                                    extra_context=self.addendum)
        head = sys.index("## Ground truth for this call")
        self.assertGreater(head, sys.index("skeptical but fair"))
        self.assertLess(head, sys.index("## Output format"))

    def test_av_prompt_byte_identical_when_extra_context_empty(self):
        base = P.build_system_prompt(self.av, "normal")
        self.assertEqual(base,
                         P.build_system_prompt(self.av, "normal",
                                               extra_context=""))
        self.assertNotIn("## Ground truth for this call", base)

    def test_default_extra_context_renders_prompt_unchanged(self):
        base = P.build_system_prompt(self.wl, "normal")
        self.assertEqual(base,
                         P.build_system_prompt(self.wl, "normal",
                                               extra_context=""))
        self.assertNotIn("## Ground truth for this call", base)


class TurnMessageTests(unittest.TestCase):
    def test_turn_message_carries_candidate_words_and_state(self):
        msg = P.build_turn_message("How are you handling list cleanup today?",
                                   warmth=62, turn=3, max_turns=16)
        self.assertIn("How are you handling list cleanup today?", msg)
        self.assertIn("62", msg)
        self.assertIn("turn 3 of 16", msg)

    def test_warmth_mood_instruction(self):
        hot = P.build_turn_message("go on", warmth=90, turn=2, max_turns=16)
        cool = P.build_turn_message("go on", warmth=30, turn=2, max_turns=16)
        cold = P.build_turn_message("go on", warmth=10, turn=2, max_turns=16)
        self.assertIn("warming", hot)
        self.assertIn("losing patience", cool)
        self.assertIn("one foot out the door", cold)

    def test_meta_helpers(self):
        self.assertEqual(P.strip_meta("We're set for Thursday.\n[[HANGUP]]"),
                         "We're set for Thursday.")
        self.assertEqual(P.strip_meta("[[HANGUP]]"), "")
        self.assertTrue(P.is_hangup("[[HANGUP]]"))
        self.assertTrue(P.is_hangup("Thursday works. Send the invite.\n[[HANGUP]]"))
        self.assertFalse(P.is_hangup("see you Thursday"))

    def test_strip_meta_removes_inline_hangup_tags(self):
        raw = "Thirty or so, small ones. [[HANGUP]]"
        self.assertTrue(P.is_hangup(raw))
        cleaned = P.strip_meta(raw)
        self.assertEqual(cleaned, "Thirty or so, small ones.")
        self.assertNotIn("[[", cleaned)
        mixed = "Thirty or so [[META]] small ones. [[HANGUP]]"
        self.assertEqual(P.strip_meta(mixed), "Thirty or so small ones.")
        self.assertNotIn("[[", P.strip_meta(mixed))

    def test_pickup_does_not_claim_caller_silence(self):
        msg = P.build_turn_message("", warmth=50, turn=1, max_turns=16)
        self.assertNotIn("[silence]", msg)
        self.assertIn("answered the phone", msg)
        self.assertIn("turn 1 of 16", msg)

    def test_later_silence_still_reads_as_dead_air(self):
        msg = P.build_turn_message("", warmth=50, turn=2, max_turns=16)
        self.assertIn("[The caller says:] [silence]", msg)


if __name__ == "__main__":
    unittest.main()
