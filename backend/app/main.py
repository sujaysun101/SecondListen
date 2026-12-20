"""SecondListen API.

Hard product rule: SecondListen never records calls. It processes
recordings the user lawfully made and uploads, with consent attested at
upload. An upload without a consent attestation creates nothing.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from .models import AccessAudit, Analysis, Base, Call, ConsentRecord, StageEvent, Transcript
from .pipeline import run_pipeline
from .transcriber import FixtureTranscriber, Transcriber

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./secondlisten.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
Base.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


def get_transcriber() -> Transcriber:
    # One interface, swappable provider (audit 4.23). The fixture provider is
    # the local default; a real provider is configured at deployment.
    return FixtureTranscriber()


app = FastAPI(title="SecondListen", version="0.1.0")


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


class ConsentIn(BaseModel):
    attested: bool
    basis: str = Field(min_length=1)
    attested_by: str = Field(min_length=1)


class CallIn(BaseModel):
    workspace_id: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=300)
    audio_ref: str = Field(min_length=1)
    created_by: str = Field(min_length=1)
    consent: ConsentIn | None = None


def call_view(call: Call) -> dict:
    return {
        "id": call.id,
        "workspace_id": call.workspace_id,
        "title": call.title,
        "audio_ref": call.audio_ref,
        "status": call.status.value,
        "failed_stage": call.failed_stage,
        "created_by": call.created_by,
        "created_at": call.created_at.isoformat() if call.created_at else None,
    }


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.post("/api/calls")
def create_call(body: CallIn, session: Session = Depends(get_session)):
    # Consent gate: no attestation, no call, no rows at all.
    if body.consent is None or not body.consent.attested:
        return error(422, "consent_required",
                     "Consent must be attested at upload; nothing was stored")
    call = Call(
        workspace_id=body.workspace_id,
        title=body.title,
        audio_ref=body.audio_ref,
        created_by=body.created_by,
    )
    session.add(call)
    session.flush()
    session.add(ConsentRecord(
        call_id=call.id,
        attested_by=body.consent.attested_by,
        basis=body.consent.basis,
    ))
    session.commit()
    session.refresh(call)
    # Uploads create jobs; they never process inline. The worker entry point
    # below (a Redis Streams consumer in production) runs the stages.
    return JSONResponse(status_code=202, content=call_view(call))


@app.post("/api/calls/{call_id}/run")
def run_call(call_id: int, session: Session = Depends(get_session),
             transcriber: Transcriber = Depends(get_transcriber)):
    call = session.get(Call, call_id)
    if call is None:
        return error(404, "call_not_found", f"No call with id {call_id}")
    run_pipeline(session, call, transcriber)
    return call_view(call)


@app.get("/api/calls/{call_id}")
def get_call(call_id: int, session: Session = Depends(get_session)):
    call = session.get(Call, call_id)
    if call is None:
        return error(404, "call_not_found", f"No call with id {call_id}")
    return call_view(call)


@app.get("/api/calls/{call_id}/transcript")
def get_transcript(call_id: int, request: Request, session: Session = Depends(get_session)):
    call = session.get(Call, call_id)
    if call is None:
        return error(404, "call_not_found", f"No call with id {call_id}")
    transcript = session.execute(
        select(Transcript).where(Transcript.call_id == call_id)
    ).scalar_one_or_none()
    if transcript is None:
        return error(404, "transcript_not_found", "Call has no transcript yet")
    actor = request.headers.get("x-actor", "unknown")
    session.add(AccessAudit(call_id=call_id, actor=actor, action="read_transcript"))
    session.commit()
    return {
        "call_id": call_id,
        "text": transcript.text,
        "provider": transcript.provider,
        "created_at": transcript.created_at.isoformat() if transcript.created_at else None,
    }


@app.get("/api/calls/{call_id}/analysis")
def get_analysis(call_id: int, session: Session = Depends(get_session)):
    analysis = session.execute(
        select(Analysis).where(Analysis.call_id == call_id)
    ).scalar_one_or_none()
    if analysis is None:
        return error(404, "analysis_not_found", "Call has no analysis yet")
    return {
        "call_id": call_id,
        "summary": analysis.summary,
        "action_items": json.loads(analysis.action_items),
        "questions": json.loads(analysis.questions),
    }


@app.get("/api/calls/{call_id}/events")
def call_events(call_id: int, session: Session = Depends(get_session)):
    call = session.get(Call, call_id)
    if call is None:
        return error(404, "call_not_found", f"No call with id {call_id}")
    events = session.execute(
        select(StageEvent).where(StageEvent.call_id == call_id).order_by(StageEvent.id)
    ).scalars().all()

    def stream() -> Iterator[str]:
        for event in events:
            payload = {
                "stage": event.stage,
                "attempt": event.attempt,
                "status": event.status,
                "detail": event.detail,
                "at": event.at.isoformat() if event.at else None,
            }
            yield f"event: stage\ndata: {json.dumps(payload)}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.delete("/api/calls/{call_id}")
def delete_call(call_id: int, request: Request, session: Session = Depends(get_session)):
    call = session.get(Call, call_id)
    if call is None:
        return error(404, "call_not_found", f"No call with id {call_id}")
    # Deleting the call cascades to consent, transcript, analysis, events,
    # and audit rows: derived artifacts go with the original (audit 4.23).
    session.delete(call)
    session.commit()
    return JSONResponse(status_code=204, content=None)
