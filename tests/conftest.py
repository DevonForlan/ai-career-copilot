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
