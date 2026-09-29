import json
from pathlib import Path

import networkx as nx
import numpy as np
import pytest

from synapse.eval.density import similarities, threshold_pairs
from synapse.eval.history import ARCHIVES, read_edges
from synapse.eval.metrics import summarize
from synapse.eval.replay import historical_ranker, methods, quality, read_jobs
from synapse_graph.scoring import score


def test_pairs_are_unordered_and_exclude_self():
    matrix = similarities([[2, 0], [3, 0], [0, 1]])
    assert threshold_pairs("abc", matrix) == [("a", "b", 1.)]
    with pytest.raises(ValueError):
        similarities([[0, 0]])


def test_historical_credit_is_isolated():
    graph = nx.Graph()
    graph.add_edge("Docker", "Kubernetes", cost=.23)
    rank = historical_ranker(graph)
    assert rank({"Kubernetes": 1}, ["Docker"]) == 1.54
    assert score(graph, ["Kubernetes"], ["Docker"])["score"] == .9
    assert rank({"Kubernetes": 2, "Docker": 1}, ["Kubernetes"]) == 1.18
    graph2 = nx.path_graph("abcd")
    nx.set_edge_attributes(graph2, .1, "cost")
    assert historical_ranker(graph2)({"a": 1}, ["d"]) == 0


def test_ties_and_linear_ndcg():
    assert quality([3, 2, 1, 0], [4, 3, 2, 1]) == (1, 1)
    first, second = quality([2, 1], [5, 5])
    d = 1 / np.log2(3)
    assert first == .5
    assert second == pytest.approx(1.5 * (1+d) / (2+d))
    assert quality([2, 1], [0, 1])[0] == 0
    with pytest.raises(ValueError):
        quality([2, 1], [1, np.nan])


def test_replay_keeps_active_app_scores():
    graph = nx.Graph()
    graph.add_edge("Docker", "Kubernetes", cost=.23)
    job = dict(jd_skills={"Kubernetes": 1}, candidates=[dict(skills=["Docker"])])
    class Fake:
        def embed(self, docs):
            assert docs == ["Kubernetes", "Docker"]
            return [[0, 1], [1, 0]]
    values = methods(job, graph, {"research": historical_ranker(graph)}, Fake())
    assert values["Active graph"] == [.9]
    assert values["BGE cosine"] == [0.]
    assert values["research"] == [1.54]


def test_reject_other_inputs(tmp_path, monkeypatch):
    bad = tmp_path / "input.json"
    bad.write_text("{}")
    with pytest.raises(ValueError, match="dataset"):
        read_jobs(bad, set())
    monkeypatch.setattr("synapse.eval.history.subprocess.check_output", lambda cmd: b"bad input")
    with pytest.raises(ValueError, match="checksum"):
        read_edges(tmp_path, *next(iter(ARCHIVES.values())), set())


def test_saved_intervals_are_reproducible():
    report = json.loads(Path("reports/replay.json").read_text())
    assert report["profiles"] == sum(s["profiles"] for s in report["splits"].values()) == 540
    for group in report["splits"].values():
        assert len(group["methods"]) == 7 and len(group["per_job"]) == 15
        for name, values in group["methods"].items():
            scores = np.array([row[name] for row in group["per_job"].values()])
            base = np.array([row["BGE cosine"] for row in group["per_job"].values()])
            assert summarize(scores) == values["metrics"]
            assert summarize(scores-base) == values["delta_vs_cosine"]


def test_report_matches_heldout_measurements():
    report = json.loads(Path("reports/replay.json").read_text())
    guide = Path("reports/REPLAY.md").read_text(encoding="utf-8")
    for row in report["splits"]["heldout"]["methods"].values():
        cells = []
        for estimate in row["metrics"].values():
            low, high = estimate["ci95"]
            cells.append(f"{estimate['mean']:.3f} [{low:.3f}, {high:.3f}]")
        assert " | ".join(cells) in guide
