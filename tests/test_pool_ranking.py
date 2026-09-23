from synapse.ingest.pipeline import ingest_batch
from synapse.eval.run_eval import check_saved
from synapse.eval.baselines import compare_direct
from synapse.eval.dataset import dataset


def test_sample_ranking_changes_with_job(local_engine, session_id, samples):
    list(ingest_batch(local_engine, session_id, sorted(samples.glob("*.txt"))))
    for job, top in [("Figma React", "meera_frontend"), ("FastAPI Docker", "ravi_backend"),
                     ("Spark Power BI", "sam_data")]:
        needs = local_engine.job(session_id, job)
        assert local_engine.ranking(session_id, needs)[0]["name"] == top


def test_fixtures_and_controls():
    for version in ("v1", "v2"):
        assert check_saved(version) == 540
    for job in dataset("v2"):
        direct = compare_direct(job)
        assert direct[0] == (1., 1.) and direct[1] == direct[2]
