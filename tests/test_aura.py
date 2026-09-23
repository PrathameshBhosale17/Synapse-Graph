from types import SimpleNamespace

import pytest

from synapse.graph.aura import check_database, validate
from synapse_graph.graph import load


def test_requires_verified_tls_and_credentials():
    settings = dict(NEO4J_URI="neo4j+s://example.databases.neo4j.io",
                    NEO4J_USERNAME="neo4j", NEO4J_PASSWORD="example")
    validate(settings)
    for uri in ("", "bolt://localhost", "neo4j+ssc://example.databases.neo4j.io",
                settings["NEO4J_URI"]+".other.com", "neo4j+s://user:pwd@example.databases.neo4j.io"):
        with pytest.raises(ValueError):
            validate(dict(settings, NEO4J_URI=uri))
    with pytest.raises(ValueError):
        validate(dict(settings, NEO4J_PASSWORD=""))


def test_seed_rejects_occupied_database_and_verification_is_read_only():
    catalog, graph = load()
    calls = []
    records = [dict(code=c, **r) for c,r in catalog["roles"].items()]
    db = SimpleNamespace(seed=calls.append, network=lambda _: graph,
                         query=lambda q: SimpleNamespace(records=records))
    with pytest.raises(ValueError, match="empty database"):
        check_database(db, seed=True)
    assert check_database(db)["requirements"] == 2418
    assert not calls
    db.query = lambda q: SimpleNamespace(records=[] if "LIMIT" in q else records)
    assert check_database(db, seed=True)["links"] == 773
    assert calls == [catalog]
