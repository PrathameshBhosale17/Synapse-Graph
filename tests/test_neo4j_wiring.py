from types import SimpleNamespace

import pytest

from synapse.graph.neo4j_loader import verify
from synapse_graph.graph import load


def test_detects_missing_role_assignments():
    catalog, graph = load()
    roles = [dict(code=key, **value) for key, value in catalog["roles"].items()]
    store = SimpleNamespace(network=lambda data: graph,
                            query=lambda query: SimpleNamespace(records=roles))
    assert verify(store) == dict(skills=213, links=773, roles=38, requirements=2418)
    roles.pop()
    with pytest.raises(RuntimeError, match="requirements"):
        verify(store)
