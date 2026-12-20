import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app, get_session
from app.models import Base


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, expire_on_commit=False)

    def override_session():
        with testing_session() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.state.session_factory = testing_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


CONSENT = {"attested": True, "basis": "all_parties", "attested_by": "rep@example.com"}


def upload(client, audio_ref="fixture://call-1", consent=CONSENT):
    body = {
        "workspace_id": "ws-1",
        "title": "Depot rollout review",
        "audio_ref": audio_ref,
        "created_by": "rep@example.com",
    }
    if consent is not None:
        body["consent"] = consent
    return client.post("/api/calls", json=body)
