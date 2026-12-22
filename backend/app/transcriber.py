"""Transcription sits behind one interface (stack audit 4.23) so the
provider can be chosen on accuracy and consent terms and swapped without
touching the pipeline. The provider is never a recorder: SecondListen does
not record calls. It processes recordings the user made and uploaded.
"""

from __future__ import annotations

from typing import Protocol


class TranscriptionError(Exception):
    pass


class Transcriber(Protocol):
    name: str

    def transcribe(self, audio_ref: str) -> str:
        """Return the transcript text for an uploaded recording."""
        ...


FIXTURE_TRANSCRIPT = (
    "Thanks for joining. The pilot covered three depots last month. "
    "What would make the rollout easier for your team? "
    "I will send the updated pricing sheet by Friday. "
    "We will schedule the training sessions once the hardware lands. "
    "Please send the signed agreement back this week."
)


class FixtureTranscriber:
    """Deterministic transcriber for tests and local development.

    Handles fixture:// refs with a fixed synthetic transcript. Any other ref
    raises, the same way a real provider being unreachable would, so failure
    handling is exercised honestly.
    """

    name = "fixture"

    def transcribe(self, audio_ref: str) -> str:
        if not audio_ref.startswith("fixture://"):
            raise TranscriptionError(f"fixture transcriber cannot handle ref: {audio_ref}")
        return FIXTURE_TRANSCRIPT
