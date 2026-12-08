# Storage seam — files now, Postgres later

## Contract

`ui/store.py` defines `SessionStore` (typing.Protocol). Routes and templates
only ever call these five methods plus `.root`:

    list_sessions() -> list[dict]          # newest first, full calls only
    get_transcript(kind, session_id) -> dict | None
    get_report(kind, session_id) -> str | None
    audio_path(kind, session_id) -> Path | None
    history_rows(name) -> list[dict]       # name in HISTORY_NAMES
    root: Path                             # passed to progress.collect(sessions=...)

`kind` is `"llm"` or `"offline"`. `session_id` is the CLI timestamp id
`YYYY-MM-DD_HHMMSS` (validated by SESSION_ID_RE — also the traversal guard).

## Today: FileSessionStore (the only built backend)

Files remain the source of truth. The CLI persisters (`mock_call._persist`,
`llm_call._persist`, `riq_grade.append_llm_history`) are untouched and the UI
never writes session artifacts — it only reads what the CLI/UI call loop
already saved. `MOCKCALL_SESSIONS` env var redirects the root exactly like
the CLI modules do.

## Later: Postgres (wirecode, not built)

`MOCKCALL_STORE=postgres` is already routed in `get_store()` and raises
`NotImplementedError` with a pointer here. To build it:

1. Add `ui/pg_store.py` with `PostgresSessionStore` implementing the five
   methods above. Suggested schema (mirror the artifacts 1:1):

       sessions(id TEXT PK, kind TEXT, brief TEXT, difficulty TEXT,
                model TEXT, fallback BOOL, verdict TEXT, crash TEXT,
                created_at TIMESTAMPTZ, transcript JSONB, report_md TEXT)
       history(source TEXT, session TEXT, row JSONB, PRIMARY KEY(source, session))
       audio(session_id TEXT PK, wav BYTEA)   -- or object storage + URL

2. Dual-write at the seam, not in the graders: wrap the existing
   `llm_call._persist` / `mock_call._persist` tail (after `state.persisted`)
   with an optional `store_sink` hook, or run a one-shot importer that walks
   `sessions/` and upserts. Files stay canonical until the importer is
   proven; never make grading depend on the database being up.

3. `audio_path()` may return a local cache path; keep the route contract
   (send_file) unchanged.

4. `progress.collect(profile, sessions=root)` currently reads CSVs from a
   directory. For Postgres, either (a) materialize CSV views into a temp
   dir per request (cheap, zero progress.py changes), or (b) add a
   `rows`-injection parameter to `collect` in a follow-up. Prefer (a) first.

## Rules

- The UI must never write into `sessions/` except through the existing call
  loop (which is the CLI's own persist path).
- No route may import psycopg or know SQL; only `get_store()` selects a
  backend.
- Tests inject `FileSessionStore(tmp_root)` — no test touches real sessions.
