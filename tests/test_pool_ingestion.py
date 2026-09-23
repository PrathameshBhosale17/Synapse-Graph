from synapse.ingest.pipeline import ingest_batch


def test_text_and_docx_have_same_fingerprint(local_engine, session_id, samples):
    rows = list(ingest_batch(local_engine, session_id, [samples / "ravi_backend.txt",
                                                      samples / "ravi_backend.docx"]))
    assert rows[0].id == rows[1].id
    assert not rows[0].reused and rows[1].reused
    assert len(local_engine.store.profiles(session_id)) == 1
