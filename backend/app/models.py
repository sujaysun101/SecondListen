"""SecondListen data model (SQLAlchemy 2.0).

Postgres is the production store (DATABASE_URL); tests use SQLite through
the same models. Redis Streams is the production pipeline transport; the
stage engine in pipeline.py is transport-independent.
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class CallStatus(str, enum.Enum):
    UPLOADED = "UPLOADED"
    TRANSCRIBING = "TRANSCRIBING"
    TRANSCRIBED = "TRANSCRIBED"
    ANALYSING = "ANALYSING"
    ANALYSED = "ANALYSED"
    FAILED = "FAILED"


class Call(Base):
    __tablename__ = "calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(100), index=True)
    title: Mapped[str] = mapped_column(String(300))
    # Reference to the audio object in object storage (signed URLs are minted
    # at access time; the raw object key is what we keep).
    audio_ref: Mapped[str] = mapped_column(String(500))
    status: Mapped[CallStatus] = mapped_column(Enum(CallStatus), default=CallStatus.UPLOADED)
    failed_stage: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_by: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    consent: Mapped["ConsentRecord"] = relationship(back_populates="call", cascade="all, delete-orphan")
    transcript: Mapped["Transcript"] = relationship(back_populates="call", cascade="all, delete-orphan")
    analysis: Mapped["Analysis"] = relationship(back_populates="call", cascade="all, delete-orphan")
    events: Mapped[list["StageEvent"]] = relationship(back_populates="call", cascade="all, delete-orphan")
    access_audit: Mapped[list["AccessAudit"]] = relationship(back_populates="call", cascade="all, delete-orphan")


class ConsentRecord(Base):
    """Consent attested at upload. No call exists without one of these."""

    __tablename__ = "consent_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    call_id: Mapped[int] = mapped_column(ForeignKey("calls.id"), unique=True)
    attested_by: Mapped[str] = mapped_column(String(100))
    basis: Mapped[str] = mapped_column(String(50))  # e.g. all_parties, one_party
    attested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    call: Mapped[Call] = relationship(back_populates="consent")


class Transcript(Base):
    __tablename__ = "transcripts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    call_id: Mapped[int] = mapped_column(ForeignKey("calls.id"), unique=True)
    text: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    call: Mapped[Call] = relationship(back_populates="transcript")


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    call_id: Mapped[int] = mapped_column(ForeignKey("calls.id"), unique=True)
    summary: Mapped[str] = mapped_column(Text)
    action_items: Mapped[str] = mapped_column(Text, default="[]")  # JSON list
    questions: Mapped[str] = mapped_column(Text, default="[]")  # JSON list
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    call: Mapped[Call] = relationship(back_populates="analysis")


class StageEvent(Base):
    """One row per pipeline stage attempt. The idempotency record: a stage
    with a SUCCEEDED row for a call is never run again for that call."""

    __tablename__ = "stage_events"
    __table_args__ = (UniqueConstraint("call_id", "stage", "attempt", name="uq_stage_attempt"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    call_id: Mapped[int] = mapped_column(ForeignKey("calls.id"), index=True)
    stage: Mapped[str] = mapped_column(String(50))
    attempt: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20))  # SUCCEEDED or FAILED
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    call: Mapped[Call] = relationship(back_populates="events")


class AccessAudit(Base):
    """Recordings and transcripts are sensitive: reads are audit-logged."""

    __tablename__ = "access_audit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    call_id: Mapped[int] = mapped_column(ForeignKey("calls.id"), index=True)
    actor: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(50))  # e.g. read_transcript, delete_call
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    call: Mapped[Call] = relationship(back_populates="access_audit")
