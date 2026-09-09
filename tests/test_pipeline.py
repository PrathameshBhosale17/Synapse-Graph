import pytest
from synapse_graph import pipeline
from synapse_graph.documents import Vocabulary


def test_resume_after_interruption(tmp_path, monkeypatch):
    text = "Python " + ("word " * 625) + "Docker"
    seen = []
    def run(chunk, vocab):
        seen.append(chunk[:6])
        if len(seen) == 2:
            raise RuntimeError("interrupted")
        return vocab.find(chunk)
    monkeypatch.setattr(pipeline, "cloud_skills", run)
    vocab = Vocabulary(["Python", "Docker"])
    first = pipeline.Extractor(vocab, tmp_path)
    with pytest.raises(RuntimeError):
        first.extract(text, "batch", True)
    first.close()
    second = pipeline.Extractor(vocab, tmp_path)
    try:
        assert second.extract(text, "batch", True) == ["Docker", "Python"]
        assert seen.count("Python") == 1
        assert second.extract(text, "batch", True) == ["Docker", "Python"]
        assert len(seen) == 3
        assert second.extract("Python", "batch") == ["Python"]
    finally:
        second.close()
