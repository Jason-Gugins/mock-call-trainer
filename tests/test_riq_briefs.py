"""RIQ briefs: complete, well-formed, one per playbook persona edition."""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import riq_briefs as B


class BriefBankTests(unittest.TestCase):
    def test_twelve_briefs_six_personas(self):
        # AV bank only (pack == ""): pack extensions (wl, pax8, ..) extend
        # BRIEFS without touching the AV dozen.
        av = [b for b in B.BRIEFS if not b.pack]
        self.assertEqual(len(av), 12)
        personas = {b.persona for b in av}
        self.assertEqual(len(personas), 6)
        for p in personas:
            self.assertEqual(len([b for b in av if b.persona == p]), 2)

    def test_unique_ids_v1_v2(self):
        av = [b for b in B.BRIEFS if not b.pack]
        ids = [b.id for b in av]
        self.assertEqual(len(ids), len(set(ids)))
        for b in av:
            self.assertIn(b.id[-1], "12")          # V1 / V2 suffix

    def test_required_fields_nonempty(self):
        for b in B.BRIEFS:
            for field in ("persona", "title", "company_desc", "external_trigger",
                          "internal_signal", "challenge_hint", "status_quo",
                          "pickup", "play", "source"):
                self.assertTrue(getattr(b, field).strip(), f"{b.id}.{field} empty")
            self.assertTrue(b.pains, f"{b.id}.pains empty")
            self.assertTrue(b.objections, f"{b.id}.objections empty")
            self.assertIn("R", b.riq_terms, f"{b.id} missing R terms")
            self.assertIn("I", b.riq_terms, f"{b.id} missing I terms")

    def test_riq_terms_are_valid_regexes(self):
        for b in B.BRIEFS:
            for kind, pats in b.riq_terms.items():
                self.assertIn(kind, ("R", "I"))
                for p in pats:
                    re.compile(p)                  # raises on bad regex

    def test_get_brief(self):
        a1 = B.get_brief("A1")
        self.assertEqual(a1.persona, "Susie")
        with self.assertRaises(KeyError):
            B.get_brief("Z9")

    def test_brief_ids_listing(self):
        listing = B.list_briefs()
        self.assertIn("A1", listing)
        self.assertIn("F2", listing)


class EmployerPackTests(unittest.TestCase):
    """The employer axis: packs group briefs; profiles.py is the rep axis."""

    def test_list_packs_order(self):
        self.assertEqual(B.list_packs(), ["", "wl", "pax8"])

    def test_pack_labels(self):
        self.assertEqual(B.pack_label(""), "AudienceView")
        self.assertEqual(B.pack_label("wl"), "WellnessLiving")
        self.assertEqual(B.pack_label("pax8"), "Pax8")
        # W1 still carries the AudienceView caller_company default: the label
        # must come from the pack registry, never from brief.caller_company.
        self.assertEqual(B.get_brief("W1").caller_company, "AudienceView")
        self.assertEqual(B.pack_label(B.get_brief("W1").pack), "WellnessLiving")

    def test_pax8_pack_is_p1_to_p10(self):
        self.assertEqual([b.id for b in B.briefs_for_pack("pax8")],
                         [f"P{i}" for i in range(1, 11)])

    def test_wl_and_av_packs(self):
        self.assertEqual([b.id for b in B.briefs_for_pack("wl")],
                         [f"W{i}" for i in range(1, 7)])
        self.assertEqual([b.id for b in B.briefs_for_pack("")],
                         ["A1", "A2", "B1", "B2", "C1", "C2",
                          "D1", "D2", "E1", "E2", "F1", "F2"])

    def test_packs_partition_the_bank(self):
        listed = [b.id for p in B.list_packs() for b in B.briefs_for_pack(p)]
        self.assertEqual(listed, [b.id for b in B.BRIEFS])
        self.assertEqual(len(listed), len(set(listed)))

    def test_unknown_pack_raises(self):
        with self.assertRaises(KeyError):
            B.briefs_for_pack("nope")
        with self.assertRaises(KeyError):
            B.pack_label("nope")

    def test_resolve_pack_aliases(self):
        self.assertEqual(B.resolve_pack("av"), "")
        self.assertEqual(B.resolve_pack("wl"), "wl")
        self.assertEqual(B.resolve_pack("pax8"), "pax8")
        with self.assertRaises(KeyError):
            B.resolve_pack("nope")


if __name__ == "__main__":
    unittest.main()
