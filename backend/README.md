# SecondListen backend

First slice of the SecondListen rewrite (Dec 18 stack audit, section
4.23): FastAPI with an event-driven pipeline, SQLAlchemy over Postgres.
The Next.js app stays as it is; this backend goes in beside it under
`backend/`. The SvelteKit frontend follows in a later slice.

**Hard product rule: SecondListen never records calls.** It processes
recordings the user lawfully made and uploads, with consent attested at
upload. An upload without a consent attestation creates nothing: no call,
no rows, a 422.

## What is in this slice

- Upload as a job, never inline processing: POST /api/calls stores the
  call and its consent record and returns 202. POST /api/calls/{id}/run is
  the worker entry point that runs the stages.
- The pipeline: transcribe -> analyse -> notify. Each stage is idempotent
  (a stage with a SUCCEEDED event is skipped on re-run) and independently
  retryable (a failure is recorded, the call is marked FAILED at that
  stage, and a later run resumes there).
- Transcription behind one interface, so the provider is chosen on
  accuracy and consent terms and can be swapped. The local default is a
  deterministic fixture transcriber for synthetic test audio.
- Analysis is deterministic sentence extraction (commitments, questions,
  opening summary). It is labeled as rules, not a model.
- Transcript reads are access-audit-logged. Deleting a call deletes the
  consent record, transcript, analysis, events, and audit rows with it.
- Progress is exposed as an SSE stream of recorded stage events at
  GET /api/calls/{id}/events.
- Errors use the program's standard format: {"error": {"code", "message"}}.

## Run it

```sh
export DATABASE_URL=postgresql+psycopg://secondlisten:<password>@localhost/secondlisten
uvicorn app.main:app
```

SQLite is the default when DATABASE_URL is unset, for local runs.

## Tests

```sh
python -m pytest
```

10 tests: the consent gate (missing and unattested consent both store
nothing), job acceptance, all three stages in order, analysis extraction,
idempotent re-runs, a failed transcription marking the call FAILED at the
transcribe stage, the transcript access audit row, and deletion removing
every derived artifact.

Deviation from the audit, recorded openly: the audit names Redis Streams
as the pipeline transport and Testcontainers for tests. The stage engine
here is transport-independent and the tests drive it through the worker
entry point against SQLite; the Redis Streams consumer is the production
wiring for the same engine, and Postgres is the production store through
DATABASE_URL.
