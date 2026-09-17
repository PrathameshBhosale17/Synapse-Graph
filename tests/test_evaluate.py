import pytest

from synapse_graph.assistant import MODEL
from synapse_graph.benchmark import examples
from synapse_graph.evaluate import compare, interval, metrics
from synapse_graph.graph import load


def test_paired_cases():
    catalog, graph = load()
    jobs = examples(catalog)
    assert len(jobs) == 30
    for job in jobs:
        profiles = job["profiles"]
        assert len(profiles) == 18
        for a, b in zip(profiles[1:17:2], profiles[2:17:2]):
            assert set(job["required"]).intersection(a["skills"]) == set(job["required"]).intersection(b["skills"])
        assert metrics(job, [0]*18)[0] == .5
    # Mock labels exercise both optional methods without contacting a hosted model.
    fake = dict(model=MODEL, rows=[dict(left=a, right=b, kind="substitute", direction="both")
                                   for a,b,_ in catalog["links"]])
    scores = compare(catalog, graph, fake)
    assert len(scores) == 7
    assert scores["direct only"] == scores["flat gap credit"]
    assert all(0 <= a <= 1 and 0 <= b <= 1.000001 for rows in scores.values() for a,b in rows)
    assert interval(scores["embedding"]) == interval(scores["embedding"])
    with pytest.raises(ValueError):
        compare(catalog, graph, dict(model=MODEL, rows=[]))
