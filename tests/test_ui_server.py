"""Flask routes: pages, read APIs, validation, and a full text-mode call
through HTTP with a fake transport. No mic, no network, temp roots only."""
from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import llm_call
from test_ui_store import _write_session
from ui.call_manager import CallManager, CallRun
from ui.server import create_app
from ui.store import FileSessionStore


class _Scripted:
    def __init__(self, lines):
        self.lines = list(lines)

    def __call__(self, path, payload):
        if path == "/chat/completions":
            if not self.lines:
                return {"choices": [{"message": {"content": "[[HANGUP]]"}}]}
            return {"choices": [{"message": {"content": self.lines.pop(0)}}]}
        raise AssertionError(f"unexpected path {path}")


class _FakeTransportManager(CallManager):
    """Inject the fake transport without touching server code."""

    def __init__(self, transport):
        super().__init__()
        self._transport = transport

    def start(self, config, transport=None):
        return super().start(config, transport=self._transport)


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.old_sessions = llm_call.SESSIONS
        llm_call.SESSIONS = self.root
        self._env = mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "***"})
        self._env.start()
        self.mgr = _FakeTransportManager(_Scripted(
            ["Sure, but make it quick.", "By hand, every campaign.",
             "Alright, Thursday works.\n[[HANGUP]]"]))
        self.app = create_app(store=FileSessionStore(self.root), manager=self.mgr)
        self.client = self.app.test_client()

    def tearDown(self):
        self.mgr.shutdown(timeout=5)
        llm_call.SESSIONS = self.old_sessions
        self._env.stop()
        self.tmp.cleanup()

    def _wait(self, run_id, pred, timeout=20.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            snap = self.mgr.events(run_id)
            if pred(snap):
                return snap
            time.sleep(0.05)
        self.fail("timed out waiting for call state")

    def _start(self, **over):
        body = {"mode": "text", "brief": "A1", "difficulty": "normal",
                "profile": "generic_saas", "silence": 3.0, "max_turns": 8}
        body.update(over)
        r = self.client.post("/api/call", json=body)
        self.assertEqual(r.status_code, 200, r.get_json())
        return r.get_json()["run_id"]

    # -- pages -----------------------------------------------------------

    def test_pages_render(self):
        for path in ("/", "/setup", "/reviews", "/call/abc123",
                     "/review/llm/2026-11-30_115853"):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200, path)
            self.assertIn(b"Dialtone", r.data)
        self.assertIn(b'data-run="abc123"', self.client.get("/call/abc123").data)

    def test_setup_page_has_employer_subsection(self):
        html = self.client.get("/setup").get_data(as_text=True)
        for needle in ('id="employer"', 'for="employer"',
                       'id="employer-subsection"', 'id="employer-chip"',
                       "renderEmployer", "Rep profile"):
            self.assertIn(needle, html)
        # the landing page must name the same axis the same way (Task 6b)
        home = self.client.get("/").get_data(as_text=True)
        self.assertIn("Rep profile", home)
        self.assertNotIn("Employer profile", home)

    # -- read APIs ---------------------------------------------------------

    def test_config_and_briefs(self):
        cfg = self.client.get("/api/config").get_json()
        self.assertEqual(cfg["difficulties"],
                         ["normal", "hostile", "apathetic", "timepoor"])
        self.assertIn("generic_saas", [p["name"] for p in cfg["profiles"]])
        self.assertIn("voice", cfg["modes"])
        briefs = self.client.get("/api/briefs").get_json()["briefs"]
        self.assertIn("A1", [b["id"] for b in briefs])
        a1 = next(b for b in briefs if b["id"] == "A1")
        self.assertIn("Susie", a1["label"])

    def test_briefs_grouped_by_employer(self):
        data = self.client.get("/api/briefs").get_json()
        packs = data["packs"]
        self.assertEqual([p["id"] for p in packs], ["", "wl", "pax8"])
        self.assertEqual([p["label"] for p in packs],
                         ["AudienceView", "WellnessLiving", "Pax8"])
        pax8 = next(p for p in packs if p["id"] == "pax8")
        self.assertEqual(pax8["briefs"], [f"P{i}" for i in range(1, 11)])
        listed = [i for p in packs for i in p["briefs"]]
        self.assertEqual(sorted(listed),
                         sorted(b["id"] for b in data["briefs"]))
        self.assertEqual(len(listed), len(set(listed)))
        # the per-brief payload keeps its existing keys (additive change)
        a1 = next(b for b in data["briefs"] if b["id"] == "A1")
        for key in ("label", "persona", "title", "company_desc", "pack"):
            self.assertIn(key, a1)

    def test_start_accepts_pax8_brief(self):
        run_id = self._start(brief="P5")
        self.assertEqual(self.mgr.active.brief, "P5")
        self._wait(run_id, lambda s: s["state"] == "your_turn")
        self.client.post(f"/api/call/{run_id}/stop")
        self._wait(run_id, lambda s: s["done"])

    def test_progress_empty_root(self):
        r = self.client.get("/api/progress?profile=generic_saas")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["metrics"], [])
        self.assertEqual(data["llm_reps"], 0)
        self.assertTrue(data["notes"])
        self.assertEqual(
            self.client.get("/api/progress?profile=nope").status_code, 400)

    def test_sessions_and_review_roundtrip(self):
        sid = "2026-11-30_115853"
        d = _write_session(self.root, "llm", sid)
        (d / "session.wav").write_bytes(b"RIFFxxxxWAVE")
        (self.root / "llm_history.csv").write_text(
            "session,criteria_passed\n" + sid + ",4\n", encoding="utf-8")
        rows = self.client.get("/api/sessions").get_json()["sessions"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["criteria_passed"], 4)
        detail = self.client.get(f"/api/sessions/llm/{sid}").get_json()
        self.assertEqual(detail["transcript"]["brief"], "A1")
        self.assertIn("# report", detail["report_md"])
        self.assertTrue(detail["has_audio"])
        self.assertEqual(detail["history_row"]["criteria_passed"], "4")
        audio = self.client.get(f"/api/sessions/llm/{sid}/audio")
        self.assertEqual(audio.status_code, 200)
        self.assertEqual(audio.mimetype, "audio/wav")
        audio.close()   # release the file handle (Windows) before tmp cleanup
        self.assertEqual(
            self.client.get("/api/sessions/llm/1999-01-01_000000").status_code, 404)
        self.assertEqual(
            self.client.get("/api/sessions/llm/..%2F..%2Fetc").status_code, 404)

    # -- call validation ------------------------------------------------------

    def test_start_validates_inputs(self):
        for bad in ({"brief": "NOPE"}, {"difficulty": "spicy"},
                    {"mode": "telepathy"}, {"profile": "nope"},
                    {"silence": 0}, {"max_turns": 0},
                    {"buyer_provider": "nope"}):
            body = {"mode": "text", "brief": "A1", "difficulty": "normal",
                    "profile": "generic_saas"}
            body.update(bad)
            r = self.client.post("/api/call", json=body)
            self.assertEqual(r.status_code, 400, bad)
        for bad in ([1], "x", 5):
            self.assertEqual(
                self.client.post("/api/call", json=bad).status_code, 400, bad)

    def test_events_unknown_run_404(self):
        self.assertEqual(
            self.client.get("/api/call/nope/events").status_code, 404)
        self.assertEqual(
            self.client.post("/api/call/nope/stop").status_code, 404)

    def test_int_args_reject_non_integer(self):
        for url in ("/api/progress?profile=generic_saas&n=abc",
                    "/api/sessions?limit=abc",
                    "/api/call/nope/events?after=abc"):
            self.assertEqual(self.client.get(url).status_code, 400, url)

    # -- the full live-call path over HTTP -------------------------------------

    def test_text_call_over_http_saves_session(self):
        run_id = self._start()
        self._wait(run_id, lambda s: s["state"] == "your_turn")
        r = self.client.post(f"/api/call/{run_id}/say",
                             json={"text": "Hi Susie, thirty seconds?"})
        self.assertEqual(r.status_code, 200)
        self._wait(run_id, lambda s: s["state"] == "your_turn" and
                   any(e["kind"] == "buyer" and e["turn"] == 2
                       for e in s["events"]))
        self.client.post(f"/api/call/{run_id}/say",
                         json={"text": "Open to Thursday at 10 or Friday at 2?"})
        snap = self._wait(run_id, lambda s: s["done"])
        sid = snap["session_id"]
        self.assertTrue(sid)
        self.assertTrue((self.root / "llm" / sid / "report.md").exists())
        self.assertTrue((self.root / "llm_history.csv").exists())
        # the saved session is immediately visible to the read APIs
        rows = self.client.get("/api/sessions").get_json()["sessions"]
        self.assertIn(sid, [r["session"] for r in rows])
        detail = self.client.get(f"/api/sessions/llm/{sid}").get_json()
        self.assertEqual(detail["transcript"]["kind"], "llm")
        # incremental events contract
        full = self.client.get(f"/api/call/{run_id}/events").get_json()
        tail = self.client.get(
            f"/api/call/{run_id}/events?after={len(full['events'])}").get_json()
        self.assertEqual(tail["events"], [])
        self.assertTrue(tail["done"])

    def test_stop_over_http_persists_partial(self):
        run_id = self._start()
        self._wait(run_id, lambda s: s["state"] == "your_turn")
        self.assertEqual(
            self.client.post(f"/api/call/{run_id}/stop").status_code, 200)
        snap = self._wait(run_id, lambda s: s["done"])
        self.assertTrue(snap["session_id"])

    def test_busy_returns_409(self):
        run_id = self._start()
        self._wait(run_id, lambda s: s["state"] == "your_turn")
        r = self.client.post("/api/call", json={
            "mode": "text", "brief": "A1", "difficulty": "normal",
            "profile": "generic_saas"})
        self.assertEqual(r.status_code, 409)
        self.client.post(f"/api/call/{run_id}/stop")
        self._wait(run_id, lambda s: s["done"])

    def test_say_requires_string_and_text_mode(self):
        run_id = self._start()
        self._wait(run_id, lambda s: s["state"] == "your_turn")
        self.assertEqual(self.client.post(f"/api/call/{run_id}/say",
                                          json={"text": 5}).status_code, 400)
        self.assertEqual(self.client.post(f"/api/call/{run_id}/say",
                                          json=[1]).status_code, 400)
        self.client.post(f"/api/call/{run_id}/stop")
        self._wait(run_id, lambda s: s["done"])
        # voice-mode half: inject a done voice run (no worker/mic) -> say 400
        voice = CallRun(id="voicerun1234", mode="voice", brief="A1",
                        difficulty="normal", profile="generic_saas",
                        persona="Susie", created_ts=time.time(), done=True)
        self.mgr.active = voice
        r = self.client.post(f"/api/call/{voice.id}/say", json={"text": "hi"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("text-mode", r.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
