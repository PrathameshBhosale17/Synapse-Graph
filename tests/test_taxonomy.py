from synapse_graph import taxonomy as source


def test_filter_and_deduplicate(monkeypatch):
    roles = [{"O*NET-SOC Code": code, "Title": "Example"} for code in ["15-1", "11-9"]]
    def row(name, hot, demand):
        return {"O*NET-SOC Code": "15-1", "Workplace Example": name,
                "Hot Technology": hot, "In Demand": demand, "Element Name": "Dev"}
    skills = [row("Python", "Y", "N"), row("Python", "N", "Y"),
              row("Rust", "N", "N"), row("Microsoft Word", "Y", "Y")]
    monkeypatch.setattr(source, "table", lambda name, cache: roles if name == "Occupation Data" else skills)
    graph = source.taxonomy()
    assert list(graph["roles"]) == ["15-1"]
    assert graph["roles"]["15-1"]["skills"] == ["Python"]
    assert "Keras" in graph["skills"]
