import pytest

from synapse_graph.scoring import build_network, rank, score


def test_combines_direct_related_and_missing():
    graph = build_network("ABCD", [("A","B",0.77), ("B","C",0.75)])
    result = score(graph, "ABCD", "AD")
    assert result["score"] == 0.725
    assert result["details"][1]["path"] == ["A","B"]
    assert result["details"][2]["status"] == "missing"


def test_two_steps_at_boundary_and_three_steps():
    graph = build_network("ABCDE", [("A","B",.9), ("B","C",.8),
                                    ("B","D",.95), ("D","E",.95)])
    assert score(graph, "C", "A")["score"] == .9
    assert score(graph, "E", "A")["score"] == 0
    assert score(graph, "C", "CA")["score"] == 1


def test_multiple_sources_no_double_counting():
    graph = build_network("ABCD", [("A","B",.1), ("C","B",.9)])
    assert score(graph, "BB", "AC")["details"][0]["path"] == ["C", "B"]
    assert score(graph, "D", "A")["details"][0]["distance"] is None
    assert score(graph, "D", [])["score"] == 0


def test_invalid_requirements_and_edges():
    with pytest.raises(ValueError):
        score(build_network([], []), [], [])
    with pytest.raises(ValueError):
        build_network("AB", [("A","B",1.1)])


def test_stable_rank():
    graph = build_network("AB", [])
    people = [dict(id=name, name=name, skills=name) for name in ("B","C","A")]
    assert [p["name"] for p in rank(graph, "A", people)] == ["A","B","C"]
