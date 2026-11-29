"""LLM objection escalation drill (--objection --llm): offline seam tests.

The session core takes injected seams (capture, react, now, speak_cue), so the
whole loop is testable without audio libs or network: pool cycling, the
silent-skip net for a dead reaction API, the deterministic score components,
and the history CSV (written into a temp SESSIONS). The voice path is not
tested here — it is exercised only in live runs.

    .venv/Scripts/python.exe -m unittest tests.test_objection_llm -v
"""
from __future__ import annotations

import contextlib
import csv
import io
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import objection_llm
import riq_briefs
from openrouter_client import OpenRouterError

GOOD = "Fair enough, what would it take for you to look?"
PITCH = "Actually, our platform puts everything in one place, you can track it all."


def _brief():
    """Small brief: 2 objections + objection.BRUSH_OFFS (4) = a 6-line pool.

    The objections deliberately do NOT overlap BRUSH_OFFS so uniqueness
    assertions are exact."""
    return types.SimpleNamespace(
        id="A1", persona="Susie", title="marketing director",
        company_desc="a mid-size theatre",
        objections=["We already have a process for this.",
                    "Your competitor is cheaper."])


def _capture(responses):
    it = iter(responses)
    calls = []

    def capture():
        calls.append(1)
        return next(it), None, False     # text mode: onset None, never froze
    capture.calls = calls
    return capture


class PoolTests(unittest.TestCase):
    def test_eight_rounds_no_repeat_until_pool_exhausted(self):
        brief = _brief()
        reps = 8                                   # pool is 2 + 4 = 6 lines
        capture = _capture([GOOD] * reps)
        shots, line = objection_llm.run_objection_llm_session(
            reps=reps, seed=11, brief=brief, difficulty="normal", capture=capture)
        self.assertEqual(len(shots), reps)
        self.assertEqual([s.round for s in shots], list(range(1, reps + 1)))
        self.assertEqual(len(capture.calls), reps)
        pool = set(brief.objections) | set(objection_llm.BRUSH_OFFS)
        for s in shots:
            self.assertIn(s.objection, pool)
        first_six = [s.objection for s in shots[:6]]
        self.assertEqual(len(set(first_six)), 6)   # no repeats within the pool
        # reps exceed the pool -> the seeded order cycles, it does not reshuffle
        self.assertEqual(shots[6].objection, shots[0].objection)
        self.assertEqual(shots[7].objection, shots[1].objection)
        self.assertIn("8/8 reflexive", line)

    def test_seed_makes_the_order_deterministic(self):
        kw = dict(reps=6, seed=5, brief=_brief(), difficulty="normal")
        a, _ = objection_llm.run_objection_llm_session(capture=_capture([GOOD] * 6), **kw)
        b, _ = objection_llm.run_objection_llm_session(capture=_capture([GOOD] * 6), **kw)
        self.assertEqual([s.objection for s in a], [s.objection for s in b])


class DeadApiTests(unittest.TestCase):
    def test_dead_react_prints_note_once_and_degrades_to_local(self):
        calls = []

        def react(objection, rnd):
            calls.append((objection, rnd))
            raise OpenRouterError("boom")

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shots, _line = objection_llm.run_objection_llm_session(
                reps=3, seed=3, brief=_brief(), difficulty="normal",
                capture=_capture([GOOD] * 3), react=react)
        out = buf.getvalue()
        self.assertEqual(len(shots), 3)            # the drill completes
        self.assertEqual(len(calls), 1)            # never retried after the death
        self.assertEqual(out.count("reaction API is unreachable"), 1)
        for s in shots:
            self.assertEqual(s.brain, "local")

    def test_dead_api_history_rows_are_local(self):
        def react(objection, rnd):
            raise OpenRouterError("boom")
        shots, _line = objection_llm.run_objection_llm_session(
            reps=2, seed=3, brief=_brief(), difficulty="normal",
            capture=_capture([GOOD] * 2), react=react)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "objection_llm_history.csv"
            objection_llm.append_objection_llm_history(path, "sess-1", shots,
                                                       difficulty="normal")
            with path.open(encoding="utf-8") as f:
                reader = csv.DictReader(f)
                self.assertEqual(reader.fieldnames,
                                 objection_llm.OBJECTION_LLM_HISTORY_FIELDS)
                rows = list(reader)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r["brain"] == "local" for r in rows))
        self.assertEqual([r["session"] for r in rows], ["sess-1", "sess-1"])

    def test_react_dying_mid_session_keeps_used_brain_per_round(self):
        state = {"n": 0}

        def react(objection, rnd):
            state["n"] += 1
            if state["n"] > 1:
                raise OpenRouterError("boom")
            return "Hmph. Bold of you."
        react.provider = "openrouter"

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shots, _line = objection_llm.run_objection_llm_session(
                reps=3, seed=4, brief=_brief(), difficulty="normal",
                capture=_capture([GOOD] * 3), react=react)
        self.assertEqual([s.brain for s in shots],
                         ["openrouter", "local", "local"])
        self.assertEqual(state["n"], 2)            # parked after the failure
        self.assertEqual(buf.getvalue().count("reaction API is unreachable"), 1)


class ScoringTests(unittest.TestCase):
    def test_canned_ack_question_response_scores(self):
        shots, _line = objection_llm.run_objection_llm_session(
            reps=1, seed=1, brief=_brief(), difficulty="normal",
            capture=_capture([GOOD]))
        s = shots[0]
        self.assertTrue(s.reflex)
        self.assertEqual(s.verdict, "HIT")         # text mode: no clock
        self.assertTrue(s.ack)
        self.assertTrue(s.question)
        self.assertIsNone(s.onset)
        self.assertEqual(s.response_text, GOOD)
        self.assertEqual(s.brief, "A1")

    def test_capability_pitch_is_miss_with_cooling_marker(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shots, _line = objection_llm.run_objection_llm_session(
                reps=1, seed=1, brief=_brief(), difficulty="normal",
                capture=_capture([PITCH]))
        s = shots[0]
        self.assertFalse(s.reflex)
        self.assertEqual(s.verdict, "MISS")
        self.assertFalse(s.ack)
        self.assertFalse(s.question)
        self.assertIn("cooling", buf.getvalue())


class ReactSeamTests(unittest.TestCase):
    def test_react_provider_stamps_brain_and_gets_round_and_objection(self):
        calls = []

        def react(objection, rnd):
            calls.append((objection, rnd))
            return "Look, we just don't have time for this."
        react.provider = "zai"

        shots, _line = objection_llm.run_objection_llm_session(
            reps=2, seed=2, brief=_brief(), difficulty="normal",
            capture=_capture([GOOD] * 2), react=react)
        self.assertEqual([s.brain for s in shots], ["zai", "zai"])
        self.assertEqual([c[1] for c in calls], [1, 2])
        self.assertEqual(calls[0][0], shots[0].objection)
        self.assertEqual(calls[1][0], shots[1].objection)

    def test_react_returning_nothing_stamps_local(self):
        def react(objection, rnd):
            return "   "
        react.provider = "openrouter"
        shots, _line = objection_llm.run_objection_llm_session(
            reps=1, seed=2, brief=_brief(), difficulty="normal",
            capture=_capture([GOOD]), react=react)
        self.assertEqual(shots[0].brain, "local")


class ScenarioSessionTests(unittest.TestCase):
    """Drill-pack briefs carry scenarios: the session drives the scenario list
    in pack order (cycled when reps exceed it) instead of the shuffled
    bare-objection pool. W6's gauntlet is the fixture: G1-G5 chained."""

    def setUp(self):
        self.w6 = riq_briefs.get_brief("W6")
        self.scen = list(self.w6.scenarios)
        self.assertEqual([s.id for s in self.scen],
                         ["W6-G1", "W6-G2", "W6-G3", "W6-G4", "W6-G5"])

    def _run(self, reps, responses=None, speak_cue=None, react=None):
        responses = responses if responses is not None else [GOOD] * reps
        kw = {}
        if speak_cue is not None:
            kw["speak_cue"] = speak_cue
        if react is not None:
            kw["react"] = react
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shots, _summary = objection_llm.run_objection_llm_session(
                reps=reps, seed=5, brief=self.w6, difficulty="normal",
                capture=_capture(responses), **kw)
        return shots, buf.getvalue()

    def test_reps_equal_to_scenario_count_fires_g1_to_g5_in_order(self):
        shots, _out = self._run(5)
        self.assertEqual([s.objection for s in shots],
                         [s.objection for s in self.scen])
        self.assertEqual([s.scenario for s in shots],
                         [s.id for s in self.scen])
        self.assertEqual([s.brief for s in shots], ["W6"] * 5)

    def test_reps_beyond_scenarios_cycle_from_the_top(self):
        shots, _out = self._run(7)
        self.assertEqual([s.scenario for s in shots],
                         [s.id for s in self.scen] + ["W6-G1", "W6-G2"])
        self.assertEqual(shots[5].objection, shots[0].objection)  # G1 again
        self.assertEqual(shots[6].objection, shots[1].objection)  # G2 again

    def test_call_position_printed_before_the_objection_per_round(self):
        # speak_cue mirrors the objection into stdout after the meta print, so
        # the combined output pins the exact per-round order: position setup,
        # objection (spoken cue), verdict, armed line where armed.
        def speak_cue(cue):
            print(f"CUE: {cue}")
        _shots, out = self._run(5, speak_cue=speak_cue)
        expected = []
        for i, scen in enumerate(self.scen, start=1):
            expected.append(f"CALL POSITION: {scen.setup}")
            expected.append(f"CUE: {scen.objection}")
            expected.append(f"  [{i}] HIT  ack:Y question:Y")
            if scen.evidence:
                expected.append(f"Armed: {scen.evidence}")
        self.assertEqual([ln for ln in out.splitlines() if ln.strip()],
                         expected)

    def test_armed_revealed_only_when_evidence_is_armed(self):
        _shots, out = self._run(5)
        armed = [ln for ln in out.splitlines() if ln.startswith("Armed: ")]
        self.assertEqual(armed, [f"Armed: {s.evidence}" for s in self.scen
                                 if s.evidence])       # exactly G2, G3, G4
        self.assertEqual(out.count("Armed:"), 3)       # never G1/G5 (no evidence)

    def test_react_receives_setup_and_position_on_scenario_rounds(self):
        calls = []

        def react(objection, rnd, setup="", position=""):
            calls.append((objection, rnd, setup, position))
            return "Hmph."
        react.provider = "zai"

        shots, _out = self._run(2, react=react)
        self.assertEqual([c[0] for c in calls],
                         [s.objection for s in self.scen[:2]])
        self.assertEqual([c[1] for c in calls], [1, 2])
        self.assertEqual([c[2] for c in calls],
                         [s.setup for s in self.scen[:2]])
        self.assertEqual([c[3] for c in calls],
                         [s.position for s in self.scen[:2]])
        self.assertEqual([s.brain for s in shots], ["zai", "zai"])

    def test_dead_api_with_scenarios_degrades_silently_and_stays_local(self):
        def react(objection, rnd, setup="", position=""):
            raise OpenRouterError("boom")
        shots, out = self._run(3, react=react)
        self.assertEqual([s.scenario for s in shots],
                         [s.id for s in self.scen[:3]])   # the drill completes
        self.assertEqual([s.brain for s in shots], ["local"] * 3)
        self.assertEqual(out.count("reaction API is unreachable"), 1)
        self.assertEqual(out.count("CALL POSITION:"), 3)  # meta still printed


class MakeReactPromptTests(unittest.TestCase):
    """_make_react's buyer prompt learns where in the call it is — only when
    the session hands it a setup (scenario rounds); bare calls render the
    legacy prompt unchanged."""

    def test_setup_and_position_reach_the_buyer_prompt(self):
        seen = {}

        def transport(path, payload):
            seen["messages"] = payload["messages"]
            return {"choices": [{"message": {"content": "Fine."}}]}

        w6 = riq_briefs.get_brief("W6")
        react = objection_llm._make_react(w6, "zai", "glm-5.3-flash",
                                          transport=transport)
        scen = w6.scenarios[0]
        react(scen.objection, 1, setup=scen.setup, position=scen.position)
        user = seen["messages"][-1]["content"]
        self.assertIn(f"Where you are in the call ({scen.position}): "
                      f"{scen.setup}", user)
        self.assertIn(f'Your brush-off (round 1): "{scen.objection}"', user)

    def test_bare_call_keeps_the_legacy_buyer_prompt(self):
        seen = {}

        def transport(path, payload):
            seen["messages"] = payload["messages"]
            return {"choices": [{"message": {"content": "Fine."}}]}

        a1 = riq_briefs.get_brief("A1")
        react = objection_llm._make_react(a1, "zai", "glm-5.3-flash",
                                          transport=transport)
        line = a1.objections[0]
        react(line, 2)                       # no setup/position kwargs
        user = seen["messages"][-1]["content"]
        self.assertIn(f'Your brush-off (round 2): "{line}"', user)
        self.assertNotIn("Where you are in the call", user)


class AvUnchangedTests(unittest.TestCase):
    """AudienceView briefs carry no scenarios: the session keeps today's
    shuffled bare-objection pool and the bare two-arg react call."""

    def test_av_brief_uses_shuffled_pool_and_bare_two_arg_react(self):
        a1 = riq_briefs.get_brief("A1")
        self.assertEqual(a1.scenarios, [])           # fixture precondition

        calls = []

        def react(objection, rnd):                   # exactly (objection, rnd):
            calls.append((objection, rnd))           # kwargs would TypeError
            return "We're listening."
        react.provider = "zai"

        reps = 6
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shots, _summary = objection_llm.run_objection_llm_session(
                reps=reps, seed=9, brief=a1, difficulty="normal",
                capture=_capture([GOOD] * reps), react=react)
        out = buf.getvalue()
        self.assertEqual(len(calls), reps)
        self.assertEqual(out.count("CALL POSITION"), 0)  # no scenario meta
        self.assertEqual(out.count("Armed:"), 0)
        pool = set(a1.objections) | set(objection_llm.BRUSH_OFFS)
        for s in shots:
            self.assertIn(s.objection, pool)
            self.assertEqual(s.scenario, "")
        # seeded shuffle stays deterministic run over run
        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            again, _s = objection_llm.run_objection_llm_session(
                reps=reps, seed=9, brief=a1, difficulty="normal",
                capture=_capture([GOOD] * reps), react=react)
        self.assertEqual([s.objection for s in shots],
                         [s.objection for s in again])


class ScenarioHistoryTests(unittest.TestCase):
    def _w6_shots(self, reps=5):
        w6 = riq_briefs.get_brief("W6")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shots, _summary = objection_llm.run_objection_llm_session(
                reps=reps, seed=1, brief=w6, difficulty="normal",
                capture=_capture([GOOD] * reps))
        return w6, shots

    def test_history_rows_carry_the_scenario_id(self):
        w6, shots = self._w6_shots()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "objection_llm_history.csv"
            objection_llm.append_objection_llm_history(path, "sess-w6", shots)
            with path.open(encoding="utf-8") as f:
                reader = csv.DictReader(f)
                self.assertEqual(reader.fieldnames,
                                 objection_llm.OBJECTION_LLM_HISTORY_FIELDS)
                rows = list(reader)
        self.assertEqual([r["scenario"] for r in rows],
                         [s.id for s in w6.scenarios])
        self.assertEqual([r["objection"] for r in rows],
                         [s.objection for s in w6.scenarios])

    def test_av_history_rows_carry_empty_scenario(self):
        a1 = riq_briefs.get_brief("A1")
        shots, _summary = objection_llm.run_objection_llm_session(
            reps=2, seed=1, brief=a1, difficulty="normal",
            capture=_capture([GOOD] * 2))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "objection_llm_history.csv"
            objection_llm.append_objection_llm_history(path, "sess-a1", shots)
            with path.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        self.assertEqual([r["scenario"] for r in rows], ["", ""])

    def test_old_format_file_rotated_to_bak_before_the_first_append(self):
        # PROACTIVE migration, pinned: the header is checked BEFORE appending
        # (csv.DictWriter never reads the existing header, so a mismatched
        # append succeeds SILENTLY — an append exception never fires, so the
        # rotation cannot wait for one).
        old_fields = objection_llm.OBJECTION_LLM_HISTORY_FIELDS[:-1]
        self.assertEqual(len(old_fields), 11)        # the pre-scenario schema
        _w6, shots = self._w6_shots(reps=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "objection_llm_history.csv"
            with path.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=old_fields)
                w.writeheader()
                w.writerow({"session": "old-1", "round": "1", "brief": "A1",
                            "difficulty": "normal",
                            "objection": "we're all set on email",
                            "ack": "Y", "question": "N", "verdict": "OK",
                            "onset": "1.4", "response_text": "acknowledged",
                            "brain": "zai"})
            before = path.read_text(encoding="utf-8")

            objection_llm.append_objection_llm_history(path, "sess-w6", shots)

            bak = path.with_name(path.name + ".bak")
            self.assertTrue(bak.exists())
            self.assertEqual(bak.read_text(encoding="utf-8"), before)
            with path.open(encoding="utf-8") as f:
                reader = csv.DictReader(f)
                self.assertEqual(reader.fieldnames,
                                 objection_llm.OBJECTION_LLM_HISTORY_FIELDS)
                rows = list(reader)
        # fresh file carries ONLY the new rows — the rotation happened before
        # the first append, and no row is ragged (no None restkey)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["session"], "sess-w6")
        self.assertEqual(rows[0]["scenario"], "W6-G1")
        for row in rows:
            self.assertNotIn(None, row.values())

    def test_current_format_file_is_never_rotated_again(self):
        _w6, shots = self._w6_shots(reps=2)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "objection_llm_history.csv"
            objection_llm.append_objection_llm_history(path, "sess-1", shots)
            objection_llm.append_objection_llm_history(path, "sess-2", shots)
            self.assertFalse(path.with_name(path.name + ".bak").exists())
            with path.open(encoding="utf-8") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
        self.assertEqual([r["session"] for r in rows],
                         ["sess-1", "sess-1", "sess-2", "sess-2"])


class RunLiveTextModeTests(unittest.TestCase):
    def test_run_live_text_mode_writes_history_to_temp_sessions(self):
        # Voice path not tested (audio libs); this runs the real run_live in
        # --text mode with a dead reaction API to prove the whole live wiring:
        # banner, session, summary, one-time note, history into temp SESSIONS.
        inputs = iter([GOOD, GOOD, GOOD])          # 3 responses (dial gate is voice-only)

        def fake_input(prompt=""):
            return next(inputs)

        def dead_react_factory(brief, provider, model_used, transport=None):
            def react(objection, rnd):
                raise OpenRouterError("boom")
            react.provider = provider
            return react

        args = types.SimpleNamespace(brief="A1", difficulty="normal", reps=3,
                                     seed=7, text=True, profile="generic_saas",
                                     buyer_provider="", llm_model=None)
        with tempfile.TemporaryDirectory() as tmp:
            old = objection_llm.SESSIONS
            objection_llm.SESSIONS = Path(tmp)
            try:
                with contextlib.redirect_stdout(io.StringIO()) as buf, \
                        mock.patch("builtins.input", fake_input), \
                        mock.patch.object(objection_llm, "_make_react",
                                          dead_react_factory):
                    objection_llm.run_live(args)
            finally:
                objection_llm.SESSIONS = old

            out = buf.getvalue()
            self.assertEqual(out.count("reaction API is unreachable"), 1)
            self.assertIn("OBJECTION LLM", out)    # final summary line
            csv_path = Path(tmp) / "objection_llm_history.csv"
            with csv_path.open(encoding="utf-8") as f:
                reader = csv.DictReader(f)
                self.assertEqual(reader.fieldnames,
                                 objection_llm.OBJECTION_LLM_HISTORY_FIELDS)
                rows = list(reader)
        self.assertEqual(len(rows), 3)
        row = rows[0]
        self.assertTrue(row["session"].endswith("-objection-llm"))
        self.assertEqual(row["round"], "1")
        self.assertEqual(row["brief"], "A1")
        self.assertEqual(row["difficulty"], "normal")
        self.assertEqual(row["ack"], "Y")
        self.assertEqual(row["question"], "Y")
        self.assertEqual(row["verdict"], "HIT")
        self.assertEqual(row["onset"], "")         # text mode: no clock
        self.assertEqual(row["response_text"], GOOD)
        self.assertEqual(row["brain"], "local")

    def test_dry_pipe_mid_drill_saves_history(self):
        # Text mode with a piped script that runs dry MID-drill: no traceback,
        # the partial set persists (the graceful-EOF contract mock_call uses).
        inputs = iter([GOOD])                      # one answer, then EOF

        def fake_input(prompt=""):
            try:
                return next(inputs)
            except StopIteration:
                raise EOFError from None           # what real input() does on a dry pipe

        def dead_react_factory(brief, provider, model_used, transport=None):
            def react(objection, rnd, setup="", position=""):
                # Scenario rounds (W6) pass setup=/position=; accept them.
                raise OpenRouterError("boom")
            react.provider = provider
            return react

        args = types.SimpleNamespace(brief="W6", difficulty="normal", reps=5,
                                     seed=7, text=True, profile="generic_saas",
                                     buyer_provider="", llm_model=None)
        with tempfile.TemporaryDirectory() as tmp:
            old = objection_llm.SESSIONS
            objection_llm.SESSIONS = Path(tmp)
            try:
                with contextlib.redirect_stdout(io.StringIO()) as buf, \
                        mock.patch("builtins.input", fake_input), \
                        mock.patch.object(objection_llm, "_make_react",
                                          dead_react_factory):
                    objection_llm.run_live(args)   # must NOT raise
            finally:
                objection_llm.SESSIONS = old
            out = buf.getvalue()
            self.assertIn("dry pipe", out)
            csv_path = Path(tmp) / "objection_llm_history.csv"
            with csv_path.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1)             # the answered round only
        self.assertEqual(rows[0]["scenario"], "W6-G1")


if __name__ == "__main__":
    unittest.main()
