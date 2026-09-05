import pytest
from synapse_graph.graph import load, nearest
from synapse_graph.scoring import score


def test_catalog():
    data, net = load()
    assert len(data["roles"]) == 38
    assert sum(len(r["skills"]) for r in data["roles"].values()) == 2418
    assert len(net) == 213
    assert all(set(r["skills"]) <= set(net) for r in data["roles"].values())
    result = score(net, ["Python","Docker","Kubernetes","Figma"], ["Python","Docker"])
    assert result["score"] == .725


def test_similarity_uses_normalized_vectors():
    assert nearest(["A","B","C"], [[2,0],[3,0],[0,1]]) == {("A","B"):1}
    with pytest.raises(ValueError):
        nearest(["A"], [[0,0]])
