"""--pack scoping: the employer axis on the CLI. No mic, no network."""
from __future__ import annotations

import os
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mock_call
import riq_briefs


def run_cli(*argv):
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run(
        [sys.executable, "-B", str(ROOT / "mock_call.py"), *argv],
        cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120, env=env)


def brief_ids(stdout):
    """Brief lines are indented two spaces; pack headers are not."""
    return [ln.split()[0] for ln in stdout.splitlines() if ln.startswith("  ")]


class PackPickTests(unittest.TestCase):
    def test_pick_brief_scoped_to_pack(self):
        pax8 = {f"P{i}" for i in range(1, 11)}
        wl = {f"W{i}" for i in range(1, 7)}
        for seed in range(25):
            self.assertIn(mock_call.pick_brief(seed, "pax8"), pax8)
            self.assertIn(mock_call.pick_brief(seed, "wl"), wl)

    def test_pick_brief_unscoped_is_unchanged(self):
        # identical to the behaviour before --pack existed: same RNG, same pool order
        for seed in (0, 1, 42, 1234):
            self.assertEqual(
                mock_call.pick_brief(seed, None),
                random.Random(seed).choice([b.id for b in riq_briefs.BRIEFS]))


class PackCliTests(unittest.TestCase):
    def test_list_briefs_pack_filter(self):
        r = run_cli("--list-briefs", "--pack", "pax8")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Pax8 (10 briefs)", r.stdout)
        self.assertEqual(brief_ids(r.stdout), [f"P{i}" for i in range(1, 11)])

    def test_list_briefs_without_pack_unchanged(self):
        r = run_cli("--list-briefs")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([ln.split()[0] for ln in r.stdout.splitlines()
                          if ln.strip()],
                         [b.id for b in riq_briefs.BRIEFS])

    def test_pack_brief_contradiction_exits_2(self):
        r = run_cli("--llm", "--text", "--brief", "P3", "--pack", "wl")
        self.assertEqual(r.returncode, 2)
        out = r.stdout + r.stderr
        self.assertIn("P3", out)
        self.assertIn("not in the", out)

    def test_pack_without_llm_or_list_exits_2(self):
        r = run_cli("--pack", "pax8")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--pack", r.stdout + r.stderr)
        self.assertIn("scopes", r.stdout + r.stderr)

    def test_pack_with_grid_exits_2(self):
        # --grid dispatches BEFORE the plain --llm branch and shuffles all 28
        # briefs when --brief is absent, so --pack must be rejected, not ignored
        r = run_cli("--grid", "--pack", "pax8")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--grid", r.stdout + r.stderr)
        # "scopes" is the guard's own wording; argparse's usage line also
        # contains --grid, so asserting only the flag name passes for the
        # wrong reason before --pack exists.
        self.assertIn("scopes", r.stdout + r.stderr)

    def test_pack_with_objection_llm_exits_2(self):
        # --objection --llm dispatches BEFORE the plain --llm branch and falls
        # back to a fixed A1, so --pack must be rejected here too
        r = run_cli("--objection", "--llm", "--pack", "pax8", "--text")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--objection", r.stdout + r.stderr)
        self.assertIn("scopes", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
