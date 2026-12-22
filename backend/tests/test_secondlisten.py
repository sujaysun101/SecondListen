"""Consent gate, pipeline stages, idempotency, failure handling, deletion."""

from tests.conftest import CONSENT, upload


def test_upload_without_consent_creates_nothing(client):
    response = upload(client, consent=None)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "consent_required"
    # Nothing was stored: the would-be first call does not exist.
    assert client.get("/api/calls/1").status_code == 404


def test_upload_with_unattested_consent_creates_nothing(client):
    response = upload(client, consent={"attested": False, "basis": "all_parties",
                                        "attested_by": "rep@example.com"})
    assert response.status_code == 422
    assert client.get("/api/calls/1").status_code == 404


def test_upload_with_consent_is_accepted_as_a_job(client):
    response = upload(client)
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "UPLOADED"
    assert body["title"] == "Depot rollout review"


def test_pipeline_runs_all_stages_in_order(client):
    call_id = upload(client).json()["id"]
    response = client.post(f"/api/calls/{call_id}/run")
    assert response.status_code == 200
    assert response.json()["status"] == "ANALYSED"

    transcript = client.get(f"/api/calls/{call_id}/transcript")
    assert transcript.status_code == 200
    assert transcript.json()["provider"] == "fixture"

    events = client.get(f"/api/calls/{call_id}/events")
    assert events.status_code == 200
    text = events.text
    assert text.index('"stage": "transcribe"') < text.index('"stage": "analyse"') \
        < text.index('"stage": "notify"')
    assert text.count('"status": "SUCCEEDED"') == 3


def test_analysis_extracts_actions_and_questions(client):
    call_id = upload(client).json()["id"]
    client.post(f"/api/calls/{call_id}/run")
    analysis = client.get(f"/api/calls/{call_id}/analysis")
    assert analysis.status_code == 200
    body = analysis.json()
    assert any("pricing sheet" in item for item in body["action_items"])
    assert any(item.endswith("?") for item in body["questions"])
    assert body["summary"].startswith("Thanks for joining")


def test_pipeline_rerun_is_idempotent(client):
    call_id = upload(client).json()["id"]
    client.post(f"/api/calls/{call_id}/run")
    again = client.post(f"/api/calls/{call_id}/run")
    assert again.json()["status"] == "ANALYSED"
    events = client.get(f"/api/calls/{call_id}/events").text
    # Still exactly one SUCCEEDED event per stage, no duplicates.
    assert events.count('"status": "SUCCEEDED"') == 3


def test_failed_transcription_marks_call_failed_at_stage(client):
    call_id = upload(client, audio_ref="s3://bucket/real-call.mp3").json()["id"]
    response = client.post(f"/api/calls/{call_id}/run")
    body = response.json()
    assert body["status"] == "FAILED"
    assert body["failed_stage"] == "transcribe"
    events = client.get(f"/api/calls/{call_id}/events").text
    assert '"status": "FAILED"' in events
    assert client.get(f"/api/calls/{call_id}/transcript").status_code == 404


def test_transcript_read_is_audit_logged(client):
    from sqlalchemy import select

    from app.main import app
    from app.models import AccessAudit

    call_id = upload(client).json()["id"]
    client.post(f"/api/calls/{call_id}/run")
    response = client.get(f"/api/calls/{call_id}/transcript", headers={"x-actor": "manager@example.com"})
    assert response.status_code == 200

    with app.state.session_factory() as session:
        rows = session.execute(
            select(AccessAudit).where(AccessAudit.call_id == call_id)
        ).scalars().all()
    assert len(rows) == 1
    assert rows[0].actor == "manager@example.com"
    assert rows[0].action == "read_transcript"


def test_delete_removes_call_and_derived_artifacts(client):
    call_id = upload(client).json()["id"]
    client.post(f"/api/calls/{call_id}/run")
    assert client.delete(f"/api/calls/{call_id}").status_code == 204
    assert client.get(f"/api/calls/{call_id}").status_code == 404
    assert client.get(f"/api/calls/{call_id}/transcript").status_code == 404
    assert client.get(f"/api/calls/{call_id}/analysis").status_code == 404
    assert client.get(f"/api/calls/{call_id}/events").status_code == 404


def test_unknown_call_is_a_clean_404(client):
    response = client.get("/api/calls/999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "call_not_found"
