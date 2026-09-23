from synapse.ingest.pipeline import ingest_batch
from synapse.ingest.schemas import Profile, RejectedFile


def test_continue_on_bad_file(local_engine, session_id, samples):
    files = [samples / name for name in ("sam_data.txt", "absent.txt", "meera_frontend.txt")]
    rows = list(ingest_batch(local_engine, session_id, files))
    assert list(map(type, rows)) == [Profile, RejectedFile, Profile]
    assert "React" in rows[2].skills
    assert len(local_engine.store.profiles(session_id)) == 2
