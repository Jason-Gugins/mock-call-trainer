"""One-shot additive seams for the web UI (llm_call.py / progress.py).

Run once from anywhere:  python tools/apply_ui_seams.py
Keeps .orig backups; re-running re-applies from the backups (idempotent).
Rollback:  python tools/apply_ui_seams.py --restore
Every anchor must occur exactly once or the script aborts without writing."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

PROGRESS = [(
'''def collect(profile: str) -> tuple:
    """(metric -> list of floats in row order, notes with per-source row counts)."""
    series: dict = {}
    notes: list = []
    for label, fname, extract in SOURCES:
        path = SESSIONS / fname''',
'''def collect(profile: str, sessions=None) -> tuple:
    """(metric -> list of floats in row order, notes with per-source row counts).

    sessions overrides the root directory (the UI store passes its own root);
    None keeps the module default, so the CLI and existing tests are unchanged.
    """
    root = sessions if sessions is not None else SESSIONS
    series: dict = {}
    notes: list = []
    for label, fname, extract in SOURCES:
        path = root / fname''')]

LLM = [
# L1: CallObserver base class
('''HISTORY_NAME = "llm_history.csv"     # history.csv (offline funnel) is never touched


@dataclass
class LlmCallState:''',
'''HISTORY_NAME = "llm_history.csv"     # history.csv (offline funnel) is never touched


class CallObserver:
    """No-op event sink; the UI subclasses it to mirror a live call. Additive
    seam: with observer=None (the CLI default) nothing here runs. All hooks
    are called from the call thread, in the order the console prints them."""

    def on_state(self, state: str) -> None: pass
    def on_buyer(self, turn: int, text: str) -> None: pass
    def on_rep(self, turn: int, text: str, onset, duration, gaps) -> None: pass
    def on_hud(self, turn: int, max_turns: int, questions: int, warmth: int) -> None: pass
    def on_note(self, kind: str, text: str) -> None: pass
    def on_done(self, session_id: str, outdir: str, verdict: str) -> None: pass


@dataclass
class LlmCallState:'''),
# L2: observer field on the state
('''    crash: str = ""                    # exception repr when the net catches one''',
'''    crash: str = ""                    # exception repr when the net catches one
    observer: object = None            # UI event sink; None = CLI (no events)'''),
# L3: fallback note
('''    except OpenRouterError:
        state.fallback = True
        state.script = persona.build_script(difficulty, script_rng, profile)
        print("  [buyer] the buyer API is unreachable -- the scripted offline "
              "persona finishes this call (not the brief's character). "
              "The rep still grades against the brief.")
        return _scripted_line(state)''',
'''    except OpenRouterError:
        state.fallback = True
        state.script = persona.build_script(difficulty, script_rng, profile)
        print("  [buyer] the buyer API is unreachable -- the scripted offline "
              "persona finishes this call (not the brief's character). "
              "The rep still grades against the brief.")
        if state.observer is not None:
            state.observer.on_note("fallback",
                                   "buyer API unreachable -- scripted persona finishes the call")
        return _scripted_line(state)'''),
# L4: TTS warning note
('''        if not state.tts_warned:
            state.tts_warned = True
            print("  [voice] TTS unavailable, using the Windows voice")''',
'''        if not state.tts_warned:
            state.tts_warned = True
            print("  [voice] TTS unavailable, using the Windows voice")
            if state.observer is not None:
                state.observer.on_note("tts", "TTS unavailable, using the Windows voice")'''),
# L5: _persist signature
('''def _persist(outdir: Path, session_id: str, state: LlmCallState, brief,
             args, text_mode: bool) -> None:''',
'''def _persist(outdir: Path, session_id: str, state: LlmCallState, brief,
             args, text_mode: bool, observer=None) -> None:'''),
# L6: _persist tail -> on_done
('''    print(f"  History: {SESSIONS / HISTORY_NAME}\\n")
    state.persisted = True''',
'''    print(f"  History: {SESSIONS / HISTORY_NAME}\\n")
    state.persisted = True
    if observer is not None:
        observer.on_done(session_id, str(outdir), report.verdict)'''),
# L7: run_llm_call signature
('''def run_llm_call(args, transport: Optional[Callable] = None) -> None:''',
'''def run_llm_call(args, transport: Optional[Callable] = None, observer=None,
                 dial_fn=None, input_fn=None, gate=None) -> None:'''),
# L8: seam resolution
('''    text_mode = bool(args.text)

    session_id = datetime.now().strftime("%Y-%m-%d_%H%M%S")''',
'''    text_mode = bool(args.text)
    # Injectable I/O seams: None keeps console behavior byte-for-byte. They
    # resolve at call time, so tests can still patch builtins.input.
    dial = dial_fn if dial_fn is not None else input
    read_line = input_fn if input_fn is not None else input
    arm = gate if gate is not None else mock_call.ready_gate

    session_id = datetime.now().strftime("%Y-%m-%d_%H%M%S")'''),
# L9: observer onto the state
('''    state = LlmCallState(model=model_used)''',
'''    state = LlmCallState(model=model_used, observer=observer)'''),
# L10: dial gate
('''    if not text_mode:
        print()
        try:
            input("  Read the brief. Press ENTER to dial... ")''',
'''    if not text_mode:
        print()
        if observer is not None:
            observer.on_state("waiting_dial")
        try:
            dial("  Read the brief. Press ENTER to dial... ")'''),
# L11: calibrate / model load states
('''        recorder.calibrate()
        transcriber._load()''',
'''        if observer is not None:
            observer.on_state("calibrating")
        recorder.calibrate()
        if observer is not None:
            observer.on_state("loading_model")
        transcriber._load()'''),
# L12: pickup thinking state
('''    # Dial: the pickup comes from the LLM (buyer reply 1 of the cap).
    try:''',
'''    # Dial: the pickup comes from the LLM (buyer reply 1 of the cap).
    if observer is not None:
        observer.on_state("thinking")
    try:'''),
# L13: pickup hangup / spoken events
('''    hung_up = riq_prompts.is_hangup(raw)
    if hung_up:
        print("\\n  *click* (the buyer hung up immediately)\\n")
    else:
        spoken = riq_prompts.strip_meta(raw)
        print(f"{brief.persona}: {spoken}")
        if not text_mode:''',
'''    hung_up = riq_prompts.is_hangup(raw)
    if hung_up:
        print("\\n  *click* (the buyer hung up immediately)\\n")
        if observer is not None:
            observer.on_note("hangup", "the buyer hung up immediately")
    else:
        spoken = riq_prompts.strip_meta(raw)
        print(f"{brief.persona}: {spoken}")
        if observer is not None:
            observer.on_buyer(1, spoken)
            observer.on_state("buyer_speaking")
        if not text_mode:'''),
# L14: HUD event
('''            print(mock_call.hud_line(turn, max_turns, "llm", q_so_far, 0, warmth))''',
'''            print(mock_call.hud_line(turn, max_turns, "llm", q_so_far, 0, warmth))
            if observer is not None:
                observer.on_hud(turn, max_turns, q_so_far, warmth)'''),
# L15: text input seam + ready-gate seam + recording states
('''            if text_mode:
                said = input("YOU> ").strip()
                recording = mock_call.Recording(np.zeros(0, dtype=np.float32),
                                                None, 0.0, [], froze=not said)
            else:
                # The ready gate: thinking time before arming is free \u2014 the
                # recorder measures onset from when the mic opens, not from
                # when the buyer finished. --no-ready-gate restores cold timing.
                if not getattr(args, "no_ready_gate", False):
                    mock_call.ready_gate()
                recording = recorder.record_turn()
                print("  transcribing...", end="", flush=True)
                said = transcriber.transcribe(recording.audio)''',
'''            if text_mode:
                if observer is not None:
                    observer.on_state("your_turn")
                said = read_line("YOU> ").strip()
                recording = mock_call.Recording(np.zeros(0, dtype=np.float32),
                                                None, 0.0, [], froze=not said)
            else:
                # The ready gate: thinking time before arming is free \u2014 the
                # recorder measures onset from when the mic opens, not from
                # when the buyer finished. --no-ready-gate restores cold timing.
                if not getattr(args, "no_ready_gate", False):
                    if observer is not None:
                        observer.on_state("waiting_talk")
                    arm()
                if observer is not None:
                    observer.on_state("recording")
                recording = recorder.record_turn()
                print("  transcribing...", end="", flush=True)
                if observer is not None:
                    observer.on_state("transcribing")
                said = transcriber.transcribe(recording.audio)'''),
# L16: rep event (both modes), right before the graded turn is appended
('''            state.turns.append(grader.Turn(
                index=turn, stage_id="llm", expects="", pm_line=spoken,''',
'''            if observer is not None:
                observer.on_rep(turn, said, recording.onset,
                                recording.duration, list(recording.gaps))
            state.turns.append(grader.Turn(
                index=turn, stage_id="llm", expects="", pm_line=spoken,'''),
# L17: buyer thinking state
('''            # ---- buyer reply (RAW text; meta lines still inside) ----------------
            raw = _next_buyer_line(state, messages, said, warmth, turn + 1,''',
'''            # ---- buyer reply (RAW text; meta lines still inside) ----------------
            if observer is not None:
                observer.on_state("thinking")
            raw = _next_buyer_line(state, messages, said, warmth, turn + 1,'''),
# L18: mid-call hangup note
('''                hung_up = True
                print("\\n  *click* (the buyer hung up)\\n")
                break''',
'''                hung_up = True
                print("\\n  *click* (the buyer hung up)\\n")
                if observer is not None:
                    observer.on_note("hangup", "the buyer hung up")
                break'''),
# L19: buyer spoken events (loop reply; the wrapped _speak_buyer call makes
# this anchor unique vs the pickup block)
('''            spoken = riq_prompts.strip_meta(raw)
            print(f"{brief.persona}: {spoken}")
            if not text_mode:
                state.segments.append(_speak_buyer(spoken, voice, transport,
                                                   state))
                state.segments.append(pause)
            print()''',
'''            spoken = riq_prompts.strip_meta(raw)
            print(f"{brief.persona}: {spoken}")
            if observer is not None:
                observer.on_buyer(turn + 1, spoken)
                observer.on_state("buyer_speaking")
            if not text_mode:
                state.segments.append(_speak_buyer(spoken, voice, transport,
                                                   state))
                state.segments.append(pause)
            print()'''),
# L20: turn-cap note
('''        if not hung_up:
            print("\\n  *click* (turn cap reached)\\n")''',
'''        if not hung_up:
            print("\\n  *click* (turn cap reached)\\n")
            if observer is not None:
                observer.on_note("hangup", "turn cap reached")'''),
# L21: EOF net persist passes observer
('''        state.partial = True
        _persist(outdir, session_id, state, brief, args, text_mode)
        return''',
'''        state.partial = True
        _persist(outdir, session_id, state, brief, args, text_mode, observer=observer)
        return'''),
# L22: crash net + final persist both pass observer (adjacent lines; one
# anchored pair keeps uniqueness after L21 patched the EOF net)
('''    except BaseException as exc:
        state.partial = True
        state.crash = " ".join(f"{type(exc).__name__}: {exc}".split())
        _persist(outdir, session_id, state, brief, args, text_mode)
        raise
    _persist(outdir, session_id, state, brief, args, text_mode)''',
'''    except BaseException as exc:
        state.partial = True
        state.crash = " ".join(f"{type(exc).__name__}: {exc}".split())
        _persist(outdir, session_id, state, brief, args, text_mode, observer=observer)
        raise
    _persist(outdir, session_id, state, brief, args, text_mode, observer=observer)'''),
]


def apply(fname, pairs):
    p = REPO / fname
    orig = REPO / (fname + ".orig")
    if not orig.exists():
        orig.write_bytes(p.read_bytes())
    t = orig.read_text(encoding="utf-8")
    for i, (old, new) in enumerate(pairs, 1):
        n = t.count(old)
        assert n == 1, f"{fname} pair {i}: expected 1 occurrence, found {n}"
        t = t.replace(old, new)
    p.write_text(t, encoding="utf-8", newline="")
    print(f"patched {fname}: {len(pairs)} pairs")


def restore():
    for fname in ("llm_call.py", "progress.py"):
        orig = REPO / (fname + ".orig")
        if orig.exists():
            (REPO / fname).write_bytes(orig.read_bytes())
    print("restored originals")


if __name__ == "__main__":
    if "--restore" in sys.argv:
        restore()
    else:
        apply("progress.py", PROGRESS)
        apply("llm_call.py", LLM)
