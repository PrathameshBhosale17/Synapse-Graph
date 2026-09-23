from synapse.ingest.pipeline import Extractor
from synapse.ingest.skill_extractor import vocabulary


def test_multiword_skill_at_chunk_boundary(tmp_path):
    text = "word " * 599 + "Microsoft Power BI and Docker"
    engine = Extractor(vocabulary(), tmp_path)
    try:
        assert engine.extract(text, "test") == ["Docker", "Microsoft Power BI"]
    finally:
        engine.close()
