"""Keep new integration cases isolated from all persistent user profiles."""

from pathlib import Path
from uuid import uuid4

import pytest

from synapse.mcp.engine import open_engine
from synapse_graph.storage import FileStore


@pytest.fixture
def samples():
    return Path(__file__).resolve().parents[1] / "data" / "samples"


@pytest.fixture
def session_id():
    return str(uuid4())


@pytest.fixture
def local_engine(tmp_path, monkeypatch):
    monkeypatch.setenv("SYNAPSE_CLOUD", "0")
    with open_engine(tmp_path, FileStore(tmp_path)) as service:
        yield service
