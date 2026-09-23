def test_job_extraction_does_not_create_profiles(local_engine, session_id):
    job = "Develop React components using JavaScript and React.js."
    assert local_engine.job(session_id, job) == ["JavaScript", "React"]
    assert not local_engine.store.profiles(session_id)
