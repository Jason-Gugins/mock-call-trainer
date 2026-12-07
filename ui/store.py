"""Read-only session storage seam for the UI.

Files stay the source of truth: the CLI persisters (mock_call._persist,
llm_call._persist, riq_grade.append_llm_history) are untouched. The UI reads
through a SessionStore so a future Postgres adapter can replace
FileSessionStore without touching routes or templates (see ui/STORE.md).
"""
from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path
from typing import Optional, Protocol

ROOT = Path(__file__).resolve().parent.parent
SESSIONS = Path(os.environ.get("MOCKCALL_SESSIONS") or (ROOT / "sessions"))
SESSION_ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}$")
HISTORY_NAMES = ("history.csv", "llm_history.csv", "objection_history.csv",
                 "star_history.csv", "narrative_history.csv", "drill_history.csv")


class SessionStore(Protocol):
    """What the routes need from storage. A Postgres adapter implements the
    same five methods plus a .root for progress.collect(sessions=...)."""
    root: Path

    def list_sessions(self) -> list: ...
    def get_transcript(self, kind: str, session_id: str) -> Optional[dict]: ...
    def get_report(self, kind: str, session_id: str) -> Optional[str]: ...
    def audio_path(self, kind: str, session_id: str) -> Optional[Path]: ...
    def history_rows(self, name: str) -> list: ...


class FileSessionStore:
    """Reads the on-disk session tree the CLI already writes. Never writes."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def _dirs(self, kind: str, session_id: str) -> list:
        # The id regex is the traversal guard: no slashes, no dots, no '..'.
        if not SESSION_ID_RE.match(session_id or ""):
            return []
        if kind == "llm":
            return [self.root / "llm" / session_id]
        if kind == "offline":
            return sorted(p for p in self.root.glob(f"*/{session_id}")
                          if p.is_dir() and p.parent.name != "llm")
        return []

    def get_transcript(self, kind: str, session_id: str) -> Optional[dict]:
        for d in self._dirs(kind, session_id):
            p = d / "transcript.json"
            if p.exists():
                return json.loads(p.read_text(encoding="utf-8"))
        return None

    def get_report(self, kind: str, session_id: str) -> Optional[str]:
        for d in self._dirs(kind, session_id):
            p = d / "report.md"
            if p.exists():
                return p.read_text(encoding="utf-8")
        return None

    def audio_path(self, kind: str, session_id: str) -> Optional[Path]:
        for d in self._dirs(kind, session_id):
            p = d / "session.wav"
            if p.exists():
                return p
        return None

    def history_rows(self, name: str) -> list:
        if name not in HISTORY_NAMES:
            raise ValueError(f"unknown history source {name!r}")
        p = self.root / name
        if not p.exists():
            return []
        with p.open(encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def list_sessions(self) -> list:
        """Full-call sessions (llm + offline), newest first. Drill dirs carry
        only report.md (no transcript.json) and are surfaced via progress
        metrics instead. CSV rows overlay criteria counts when present."""
        llm_rows = {r["session"]: r for r in self.history_rows("llm_history.csv")}
        off_rows = {r["session"]: r for r in self.history_rows("history.csv")}
        out, seen = [], set()
        for p in sorted(self.root.glob("*/*/transcript.json")):
            try:
                t = json.loads(p.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            kind = t.get("kind")
            sid = t.get("session") or p.parent.name
            if kind not in ("llm", "offline") or (kind, sid) in seen:
                continue
            seen.add((kind, sid))
            row = llm_rows.get(sid) if kind == "llm" else off_rows.get(sid)
            out.append({
                "session": sid, "kind": kind,
                "brief": t.get("brief", ""),
                "difficulty": t.get("difficulty", ""),
                "model": t.get("model", ""),
                "fallback": bool(t.get("fallback")),
                "criteria_passed": int((row or {}).get("criteria_passed") or 0),
                "verdict": t.get("verdict", ""),
                "crash": t.get("crash", ""),
                "turns": len(t.get("turns") or []),
                "has_audio": (p.parent / "session.wav").exists(),
                "has_report": (p.parent / "report.md").exists(),
            })
        out.sort(key=lambda s: s["session"], reverse=True)
        return out


def get_store(root=None) -> SessionStore:
    """MOCKCALL_STORE selects the backend. 'files' (default) is the only
    built one; 'postgres' is a named seam that fails loudly until built."""
    backend = os.environ.get("MOCKCALL_STORE", "files").strip().lower()
    if backend == "files":
        return FileSessionStore(Path(root) if root is not None else SESSIONS)
    if backend == "postgres":
        raise NotImplementedError(
            "MOCKCALL_STORE=postgres is wired but not built yet; files remain "
            "the source of truth (see ui/STORE.md)")
    raise ValueError(f"unknown MOCKCALL_STORE {backend!r} (expected files|postgres)")
