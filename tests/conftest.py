import json
from pathlib import Path

import pytest

from copilot import db

FIX = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


@pytest.fixture
def conn():
    c = db.connect(":memory:")
    yield c
    c.close()


@pytest.fixture
def persona():
    return load("synthetic_profile.json")


@pytest.fixture
def jobs_fx():
    return load("synthetic_jobs.json")


@pytest.fixture
def content_fx():
    return load("content_sources.json")


@pytest.fixture(autouse=True)
def memory_secrets():
    """Never touch the real Windows Credential Manager from tests."""
    from copilot import secrets
    secrets.use_backend(secrets.MemoryBackend())
    yield
    secrets.use_backend(None)


@pytest.fixture
def private_dir(tmp_path, monkeypatch):
    """Redirect private/ (denylist, LinkedIn staging) into a temp folder."""
    from copilot import settings
    from copilot.kb import linkedin_export
    monkeypatch.setattr(settings, "PRIVATE", tmp_path / "private")
    monkeypatch.setattr(linkedin_export, "STAGE_DIR", tmp_path / "private" / "linkedin_export")
    return tmp_path / "private"
