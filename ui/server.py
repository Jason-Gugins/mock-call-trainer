"""Flask app for the local trainer UI. Localhost only; no auth (single user).

create_app(store=..., manager=...) is the test seam: routes never touch the
real sessions/ tree when a store rooted in a temp dir is injected, and the
call manager accepts a fake transport in tests.
"""
from __future__ import annotations

import os
import statistics

from flask import Flask, jsonify, render_template, request, send_file

import persona
import profiles
import progress
import riq_briefs
from ui.call_manager import BusyError, CallManager
from ui.store import get_store


def _int_arg(name: str, default: int) -> int:
    try:
        return int(request.args.get(name, default))
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be an integer")


def create_app(store=None, manager=None) -> Flask:
    app = Flask(__name__)
    store = store if store is not None else get_store()
    manager = manager if manager is not None else CallManager()

    # -- pages ---------------------------------------------------------------

    @app.get("/")
    def page_home():
        return render_template("home.html")

    @app.get("/setup")
    def page_setup():
        return render_template("setup.html")

    @app.get("/call/<run_id>")
    def page_call(run_id):
        return render_template("call.html", run_id=run_id)

    @app.get("/reviews")
    def page_reviews():
        return render_template("reviews.html")

    @app.get("/review/<kind>/<session_id>")
    def page_review(kind, session_id):
        return render_template("review.html", kind=kind, session_id=session_id)

    # -- read APIs -------------------------------------------------------------

    @app.get("/api/config")
    def api_config():
        return jsonify({
            "difficulties": list(persona.DIFFICULTIES),
            "profiles": [{"name": p.name, "display": p.display,
                          "buyer_name": p.buyer_name,
                          "buyer_title": p.buyer_title}
                         for p in (profiles.get_profile(n)
                                   for n in profiles.list_profiles())],
            "default_profile": profiles.DEFAULT_PROFILE,
            "buyer_provider_default": os.environ.get(
                "MOCKCALL_BRAIN_PROVIDER", "openrouter"),
            # Presence only — key VALUES never leave the server.
            "has_openrouter_key": bool(os.environ.get("OPENROUTER_API_KEY", "").strip()),
            "has_zai_key": bool(os.environ.get("ZAI_API_KEY", "").strip()),
            "modes": ["voice", "text"],
        })

    @app.get("/api/briefs")
    def api_briefs():
        return jsonify({
            "packs": [{"id": p, "label": riq_briefs.pack_label(p),
                       "briefs": [b.id for b in riq_briefs.briefs_for_pack(p)]}
                      for p in riq_briefs.list_packs()],
            "briefs": [{
            "id": b.id, "label": b.label, "persona": b.persona,
            "title": b.title, "company_desc": b.company_desc,
            "external_trigger": b.external_trigger,
            "internal_signal": b.internal_signal,
            "challenge_hint": b.challenge_hint, "play": b.play,
            "pack": b.pack, "objections": list(b.objections),
        } for b in riq_briefs.BRIEFS]})

    @app.get("/api/progress")
    def api_progress():
        profile = request.args.get("profile") or profiles.DEFAULT_PROFILE
        if profile not in profiles.list_profiles():
            return jsonify({"error": f"unknown profile {profile!r}"}), 400
        try:
            n = max(_int_arg("n", 8), 1)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        series, notes = progress.collect(profile, sessions=store.root)
        now = {k: statistics.fmean(seq[-n:]) for k, seq in series.items()}
        metrics = []
        for k in progress.ORDER:
            seq = series.get(k)
            if not seq:
                continue
            goal, shrink = progress.GOALS[k]
            wv = now[k]
            metrics.append({"key": k, "now": round(wv, 1), "goal": goal,
                            "shrink": shrink,
                            "trend": progress.trend(seq, n=n),
                            "ok": (wv <= goal if shrink else wv >= goal)})
        rows = store.history_rows("llm_history.csv")
        return jsonify({"profile": profile, "n": n, "metrics": metrics,
                        "notes": notes, "coach": progress.coach(now),
                        "llm_by_brief": progress.llm_by_brief(rows),
                        "llm_reps": len(rows)})

    @app.get("/api/sessions")
    def api_sessions():
        try:
            limit = max(_int_arg("limit", 50), 1)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        kind = request.args.get("kind") or ""
        sessions = store.list_sessions()
        if kind in ("llm", "offline"):
            sessions = [s for s in sessions if s["kind"] == kind]
        return jsonify({"sessions": sessions[:limit]})

    @app.get("/api/sessions/<kind>/<session_id>")
    def api_session(kind, session_id):
        t = store.get_transcript(kind, session_id)
        if t is None:
            return jsonify({"error": "session not found"}), 404
        hist = "llm_history.csv" if kind == "llm" else "history.csv"
        row = next((r for r in store.history_rows(hist)
                    if r.get("session") == session_id), None)
        return jsonify({"transcript": t,
                        "report_md": store.get_report(kind, session_id) or "",
                        "has_audio": store.audio_path(kind, session_id) is not None,
                        "history_row": row})

    @app.get("/api/sessions/<kind>/<session_id>/audio")
    def api_session_audio(kind, session_id):
        p = store.audio_path(kind, session_id)
        if p is None:
            return jsonify({"error": "audio not found"}), 404
        return send_file(p, mimetype="audio/wav", conditional=True)

    # -- live call APIs ----------------------------------------------------------

    @app.post("/api/call")
    def api_call_start():
        cfg = request.get_json(silent=True) or {}
        if not isinstance(cfg, dict):
            return jsonify({"error": "JSON object body required"}), 400
        mode = cfg.get("mode", "voice")
        if mode not in ("voice", "text"):
            return jsonify({"error": "mode must be voice or text"}), 400
        brief_id = cfg.get("brief") or ""
        try:
            riq_briefs.get_brief(brief_id)
        except KeyError:
            return jsonify({"error": f"unknown brief {brief_id!r}"}), 400
        difficulty = cfg.get("difficulty", "normal")
        if difficulty not in persona.DIFFICULTIES:
            return jsonify({"error": f"unknown difficulty {difficulty!r}"}), 400
        profile = cfg.get("profile") or profiles.DEFAULT_PROFILE
        if profile not in profiles.list_profiles():
            return jsonify({"error": f"unknown profile {profile!r}"}), 400
        provider = (cfg.get("buyer_provider")
                    or os.environ.get("MOCKCALL_BRAIN_PROVIDER") or "openrouter")
        if provider not in ("openrouter", "zai"):
            return jsonify({"error": "buyer_provider must be openrouter or zai"}), 400
        try:
            silence = float(cfg.get("silence", 10.0))
            max_turns = int(cfg.get("max_turns", 16))
        except (TypeError, ValueError):
            return jsonify({"error": "silence/max_turns must be numbers"}), 400
        if not (0.5 <= silence <= 60.0 and 1 <= max_turns <= 64):
            return jsonify({"error": "silence must be 0.5..60 and max_turns 1..64"}), 400
        config = {"mode": mode, "brief": brief_id, "difficulty": difficulty,
                  "profile": profile, "buyer_provider": provider,
                  "silence": silence, "max_turns": max_turns}
        try:
            run = manager.start(config)
        except BusyError as exc:
            return jsonify({"error": str(exc)}), 409
        except KeyError:
            return jsonify({"error": f"unknown brief {brief_id!r}"}), 400
        return jsonify({"run_id": run.id})

    @app.get("/api/call/active")
    def api_call_active():
        return jsonify(manager.snapshot())

    @app.get("/api/call/<run_id>/events")
    def api_call_events(run_id):
        try:
            after = max(_int_arg("after", 0), 0)
            return jsonify(manager.events(run_id, after))
        except KeyError:
            return jsonify({"error": "no such call (server restarted?)"}), 404
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    def _control(run_id, action):
        try:
            action(run_id)
            return jsonify({"ok": True})
        except KeyError:
            return jsonify({"error": "no such call"}), 404

    @app.post("/api/call/<run_id>/dial")
    def api_call_dial(run_id):
        return _control(run_id, manager.dial)

    @app.post("/api/call/<run_id>/talk")
    def api_call_talk(run_id):
        return _control(run_id, manager.talk)

    @app.post("/api/call/<run_id>/stop")
    def api_call_stop(run_id):
        return _control(run_id, manager.stop)

    @app.post("/api/call/<run_id>/say")
    def api_call_say(run_id):
        cfg = request.get_json(silent=True) or {}
        if not isinstance(cfg, dict):
            return jsonify({"error": "JSON object body required"}), 400
        if not isinstance(cfg.get("text"), str):
            return jsonify({"error": "text (string) is required"}), 400
        try:
            manager.say(run_id, cfg["text"])
            return jsonify({"ok": True})
        except KeyError:
            return jsonify({"error": "no such call"}), 404
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    return app
