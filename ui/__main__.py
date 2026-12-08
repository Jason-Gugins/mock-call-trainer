"""python -m ui --port 8765 — the local trainer UI (localhost only).

The CLI is untouched: `python mock_call.py ...` works exactly as before.
Every UI call saves through the same llm_call._persist path into sessions/.
"""
from __future__ import annotations

import argparse
import atexit

from ui.call_manager import CallManager
from ui.server import create_app


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m ui",
                                description="Local web UI for the mock call trainer")
    p.add_argument("--port", type=int, default=8765)
    args = p.parse_args(argv)
    manager = CallManager()
    atexit.register(manager.shutdown)   # server Ctrl+C mid-call still saves PARTIAL
    app = create_app(manager=manager)
    print(f"  Dialtone UI: http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
    app.run(host="127.0.0.1", port=args.port, debug=False, threaded=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
