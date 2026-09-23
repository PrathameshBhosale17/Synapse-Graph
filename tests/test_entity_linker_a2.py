import pytest

from synapse.matching.aliases import by_skill
from synapse.matching.entity_linker import resolve, suggest


def test_alias_and_spelling_review_are_separate():
    assert "k8s" in by_skill()["Kubernetes"]
    assert resolve("K8s") == "Kubernetes"
    assert resolve("Kubernets") is None
    assert suggest("Kubernets")[0] == "Kubernetes"
    assert resolve("go") is None
    assert suggest("unknown concept")[0] is None
    with pytest.raises(ValueError):
        suggest("SQL", 1.2)
