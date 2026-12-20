"""The event-driven pipeline: transcribe -> analyse -> notify.

Each stage is idempotent (a stage with a SUCCEEDED event for the call is
skipped on re-run) and independently retryable (a FAILED stage records the
failure and stops the run; a later run resumes at the failed stage).
Production transport is Redis Streams consumer groups (stack audit 4.23);
this engine is transport-independent and is invoked by the worker entry
point in main.py.
"""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from .analysis import analyse
from .models import Analysis, Call, CallStatus, StageEvent, Transcript
from .transcriber import Transcriber, TranscriptionError

STAGES = ("transcribe", "analyse", "notify")


def _succeeded(session: Session, call_id: int, stage: str) -> bool:
    row = session.execute(
        select(StageEvent).where(
            StageEvent.call_id == call_id,
            StageEvent.stage == stage,
            StageEvent.status == "SUCCEEDED",
        )
    ).first()
    return row is not None


def _record(session: Session, call_id: int, stage: str, status: str, detail: str | None = None) -> None:
    attempts = session.execute(
        select(StageEvent).where(StageEvent.call_id == call_id, StageEvent.stage == stage)
    ).scalars().all()
    session.add(StageEvent(call_id=call_id, stage=stage, attempt=len(attempts) + 1,
                           status=status, detail=detail))
    session.commit()


def _fail(session: Session, call: Call, stage: str, detail: str) -> None:
    call.status = CallStatus.FAILED
    call.failed_stage = stage
    session.commit()
    _record(session, call.id, stage, "FAILED", detail)


def run_pipeline(session: Session, call: Call, transcriber: Transcriber) -> Call:
    """Run every unfinished stage for a call. Returns the call, refreshed."""
    if not _succeeded(session, call.id, "transcribe"):
        call.status = CallStatus.TRANSCRIBING
        session.commit()
        try:
            text = transcriber.transcribe(call.audio_ref)
        except TranscriptionError as exc:
            _fail(session, call, "transcribe", str(exc))
            return call
        existing = session.execute(
            select(Transcript).where(Transcript.call_id == call.id)
        ).scalar_one_or_none()
        if existing is None:
            session.add(Transcript(call_id=call.id, text=text, provider=transcriber.name))
        call.status = CallStatus.TRANSCRIBED
        session.commit()
        _record(session, call.id, "transcribe", "SUCCEEDED")

    if not _succeeded(session, call.id, "analyse"):
        call.status = CallStatus.ANALYSING
        session.commit()
        transcript = session.execute(
            select(Transcript).where(Transcript.call_id == call.id)
        ).scalar_one_or_none()
        if transcript is None:
            _fail(session, call, "analyse", "transcript missing")
            return call
        result = analyse(transcript.text)
        existing = session.execute(
            select(Analysis).where(Analysis.call_id == call.id)
        ).scalar_one_or_none()
        if existing is None:
            session.add(Analysis(
                call_id=call.id,
                summary=result.summary,
                action_items=json.dumps(result.action_items),
                questions=json.dumps(result.questions),
            ))
        call.status = CallStatus.ANALYSED
        session.commit()
        _record(session, call.id, "analyse", "SUCCEEDED")

    if not _succeeded(session, call.id, "notify"):
        # The slice records the notification as an event; a real notifier
        # (email or in-app) plugs in here without changing the engine.
        _record(session, call.id, "notify", "SUCCEEDED", "analysis ready")

    session.refresh(call)
    return call
