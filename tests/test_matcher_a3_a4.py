from synapse.matching.matcher import compare_text


def test_bridge_has_path_and_literal_source():
    result = compare_text("Python Docker K8s Figma", "Python3 and Docker")
    assert result["score"] == .725
    assert result["held"]["Python"] == "Python3"
    assert result["required"]["Kubernetes"] == "K8s"
    related = [d for d in result["details"] if d["status"] == "related"]
    assert len(related) == 1
    assert related[0]["path"][0] == "Docker" and related[0]["path"][-1] == "Kubernetes"
