"""One live call at a time, driven from the browser.

The call runs in a worker thread through llm_call.run_llm_call with injected
I/O seams (dial_fn/input_fn/gate) and a CallObserver that appends events.
Mic/TTS/whisper/grading/persistence are the CLI's — unchanged. Stopping
mirrors the console: voice = Ctrl+C semantics (KeyboardInterrupt into the
worker while recording), text = dry pipe (EOFError). Either way the existing
crash nets persist a PARTIAL session, so UI calls save exactly like CLI calls.
"""
from __future__ import annotations

import ctypes
import queue
import threading
import time
import types
import uuid
from dataclasses import dataclass, field
from typing import Optional

import llm_call
import riq_briefs


class BusyError(RuntimeError):
    """A call is already running (the mic is exclusive)."""


@dataclass
class CallRun:
    id: str
    mode: str                     # "voice" | "text"
    brief: str
    difficulty: str
    profile: str
    persona: str
    created_ts: float
    events: list = field(default_factory=list)
    state: str = "starting"
    done: bool = False
    session_id: str = ""
    error: str = ""
    dial_event: threading.Event = field(default_factory=threading.Event)
    talk_event: threading.Event = field(default_factory=threading.Event)
    say_queue: Optional[queue.Queue] = None   # text mode only
    stop_requested: bool = False
    thread: Optional[threading.Thread] = None
    lock: threading.Lock = field(default_factory=threading.Lock)

    def emit(self, kind: str, **data) -> None:
        with self.lock:
            self.events.append({"seq": len(self.events), "kind": kind,
                                "ts": time.time(), **data})
            if kind == "state":
                self.state = data["state"]
            elif kind in ("done", "ended"):
                self.done = True
                self.state = "ended"
                if kind == "done":
                    self.session_id = data["session_id"]
            elif kind == "error":
                self.error = data["message"]


class _Observer(llm_call.CallObserver):
    """Turns loop hooks into append-only events the browser polls."""

    def __init__(self, run: CallRun):
        self.run = run

    def on_state(self, state): self.run.emit("state", state=state)
    def on_buyer(self, turn, text): self.run.emit("buyer", turn=turn, text=text)

    def on_rep(self, turn, text, onset, duration, gaps):
        self.run.emit("rep", turn=turn, text=text, onset=onset,
                      duration=duration, gaps=gaps)

    def on_hud(self, turn, max_turns, questions, warmth):
        self.run.emit("hud", turn=turn, max_turns=max_turns,
                      questions=questions, warmth=warmth)

    def on_note(self, kind, text): self.run.emit("note", note=kind, text=text)

    def on_done(self, session_id, outdir, verdict):
        self.run.emit("done", session_id=session_id, outdir=outdir,
                      verdict=verdict)


class CallManager:
    def __init__(self):
        self._lock = threading.Lock()
        self.active: Optional[CallRun] = None

    # -- lifecycle ---------------------------------------------------------

    def start(self, config: dict, transport=None) -> CallRun:
        with self._lock:
            if self.active is not None and not self.active.done:
                raise BusyError("a call is already running")
            mode = config.get("mode", "voice")
            if mode not in ("voice", "text"):
                raise ValueError("mode must be voice or text")
            # Normalize so the worker's config["mode"] indexing sees the same
            # default the validation used (a mode-less config must not wedge).
            config = {**config, "mode": mode}
            brief = riq_briefs.get_brief(config["brief"])   # KeyError -> 400
            run = CallRun(id=uuid.uuid4().hex[:12], mode=mode, brief=brief.id,
                          difficulty=config["difficulty"],
                          profile=config["profile"], persona=brief.persona,
                          created_ts=time.time())
            if mode == "text":
                run.say_queue = queue.Queue()
            run.thread = threading.Thread(
                target=self._worker, args=(run, config, transport), daemon=True)
            self.active = run
            run.thread.start()
        return run

    def _worker(self, run: CallRun, config: dict, transport) -> None:
        try:
            # Build args INSIDE the try-net: a construction exception (e.g. a
            # missing config key) must surface as an error event + ended, not
            # silently kill the thread and wedge the manager in BusyError.
            args = types.SimpleNamespace(
                difficulty=config["difficulty"], brief=config["brief"],
                text=(config["mode"] == "text"), seed=None,
                max_turns=config.get("max_turns", 16), llm_model=None,
                profile=config["profile"], model="base.en", fast=False,
                device=None, silence=config.get("silence", 10.0),
                buyer_provider=config.get("buyer_provider", "openrouter"),
                no_ready_gate=False, voice="")
            llm_call.run_llm_call(
                args, transport=transport, observer=_Observer(run),
                dial_fn=self._dial_fn(run), input_fn=self._input_fn(run),
                gate=self._gate(run))
        except SystemExit:
            run.emit("ended", reason="abandoned before dial")
        except BaseException as exc:               # noqa: BLE001
            run.emit("error", message=f"{type(exc).__name__}: {exc}")
        finally:
            if not run.done:
                run.emit("ended", reason=run.error or "call ended")

    # -- injected I/O seams --------------------------------------------------

    def _dial_fn(self, run: CallRun):
        def dial(prompt=""):
            while not run.dial_event.wait(timeout=0.2):
                if run.stop_requested:
                    raise KeyboardInterrupt
            if run.stop_requested:
                raise KeyboardInterrupt
            return ""
        return dial

    def _input_fn(self, run: CallRun):
        def read(prompt=""):
            item = run.say_queue.get()
            if item is None:                # stop sentinel -> graceful PARTIAL
                raise EOFError
            return item
        return read

    def _gate(self, run: CallRun):
        def gate():
            while not run.talk_event.wait(timeout=0.2):
                if run.stop_requested:
                    raise KeyboardInterrupt
            run.talk_event.clear()
            if run.stop_requested:
                raise KeyboardInterrupt
        return gate

    # -- browser controls ----------------------------------------------------

    def get(self, run_id: str) -> CallRun:
        run = self.active
        if run is None or run.id != run_id:
            raise KeyError(run_id)
        return run

    def dial(self, run_id: str) -> None:
        self.get(run_id).dial_event.set()

    def talk(self, run_id: str) -> None:
        self.get(run_id).talk_event.set()

    def say(self, run_id: str, text: str) -> None:
        run = self.get(run_id)
        if run.mode != "text":
            raise ValueError("say is text-mode only")
        run.say_queue.put(text)

    def stop(self, run_id: str) -> None:
        run = self.get(run_id)
        with run.lock:
            # First stop wins; every later stop (double-click End Call,
            # shutdown-after-stop) is a no-op. Without this guard a second
            # stop re-injects KeyboardInterrupt INTO the crash-net _persist.
            if run.stop_requested:
                return
            run.stop_requested = True
        run.dial_event.set()
        run.talk_event.set()
        if run.mode == "text":
            run.say_queue.put(None)         # EOFError net -> PARTIAL, no crash
        elif run.state == "recording":
            # Ctrl+C semantics while recording: that is the long block.
            # State stays 'recording' through crash-net persistence (no state
            # emit until on_done), so the state check alone cannot keep the
            # interrupt out of _persist -- the stop_requested guard above is
            # what does: only the first stop injects, later stops are no-ops.
            # Other states stop at the next gate/dial check (seconds away).
            _interrupt(run.thread)

    def events(self, run_id: str, after: int = 0) -> dict:
        run = self.get(run_id)
        with run.lock:
            return {"events": run.events[after:], "state": run.state,
                    "done": run.done, "session_id": run.session_id,
                    "error": run.error, "mode": run.mode, "brief": run.brief,
                    "difficulty": run.difficulty, "persona": run.persona,
                    "created_ts": run.created_ts}

    def snapshot(self) -> dict:
        run = self.active
        if run is None:
            return {"active": None}
        with run.lock:
            return {"active": {"run_id": run.id, "state": run.state,
                               "done": run.done, "session_id": run.session_id,
                               "mode": run.mode, "brief": run.brief}}

    def shutdown(self, timeout: float = 10.0) -> None:
        """atexit hook: a server Ctrl+C mid-call still saves a PARTIAL."""
        run = self.active
        if run is not None and not run.done:
            self.stop(run.id)
            run.thread.join(timeout=timeout)


def _interrupt(thread: Optional[threading.Thread]) -> None:
    """Raise KeyboardInterrupt inside the worker (same as console Ctrl+C).
    Fires at the next Python bytecode boundary; the recorder's 32 ms block
    loop reaches one almost immediately."""
    if thread is None or not thread.is_alive():
        return
    n = ctypes.pythonapi.PyThreadState_SetAsyncExc(
        ctypes.c_ulong(thread.ident), ctypes.py_object(KeyboardInterrupt))
    if n > 1:
        # Catastrophic: more than one thread state was modified. Clear the
        # pending exception per CPython guidance (re-call with exc=NULL).
        ctypes.pythonapi.PyThreadState_SetAsyncExc(
            ctypes.c_ulong(thread.ident), None)
    # n == 0 is benign: the target thread already exited.
