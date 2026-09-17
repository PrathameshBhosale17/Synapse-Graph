import json

import pytest

from synapse_graph import relationships as rel


def test_label_resume_and_direction(monkeypatch, tmp_path):
    def stub(instructions, data, schema):
        assert len(data) <= 20 and schema["additionalProperties"] is False
        return json.dumps({"labels":[dict(index=d["index"], kind="prerequisite", direction="reverse")
                                     for d in reversed(data)]})

    monkeypatch.setattr(rel, "respond", stub)
    path = tmp_path / "cache.json"
    catalog = {"links":[("A", str(i), .8) for i in range(21)]}
    assert len(rel.label_catalog(catalog, path, 1)) == 20
    rows = rel.label_catalog(catalog, path, 1)
    assert len(rows) == 21
    edges = rows[:1] + [dict(left="A",right="B",kind="substitute",direction="both"),
                        dict(left="B",right="0",kind="complement",direction="both")]
    assert set(rel.network("AB0", edges).edges) == {("A","B"), ("B","A")}
    graph = rel.network("AB0", edges, prerequisites=True)
    assert graph["0"]["A"]["cost"] == .6 and not graph.has_edge("A","0")


def test_rejects_incomplete_response(monkeypatch):
    monkeypatch.setattr(rel, "respond", lambda *args: '{"labels":[]}')
    with pytest.raises(rel.CloudError):
        rel.classify([("Python","Java")])
