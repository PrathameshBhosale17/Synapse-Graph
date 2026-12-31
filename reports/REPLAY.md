# Reproducing the historical Synapse benchmark

This is a reproduction of [subhrajit36/Synapse](https://github.com/subhrajit36/Synapse) on its [v2 synthetic fixture](https://github.com/subhrajit36/Synapse/blob/8a5c0a58eceea7590ea83bd4d2743cedc952e29b/data/eval/v2/dataset.json) using independently implemented scoring and evaluation code. It compares seven fixed methods. The set of controls differs from the upstream seven-arm sweep. No parameters were fitted on the held-out jobs.

## Three graphs answer different questions

| Skill graph | Similarity links | Density | Role |
| --- | ---: | ---: | --- |
| [Earlier sparse snapshot](https://github.com/subhrajit36/Synapse/tree/e24985334f02b0ca7a44334ad967ec306844aa31) | 723 | 3.20% | Reproduces the historical result |
| [Dense snapshot](https://github.com/subhrajit36/Synapse/tree/a0a2127b92a5e2e1781eb5ce230eddd52bd1b136) | 15,459 | 68.47% | Illustrates the effect of excessive connections |
| [Current application](../synapse_graph/catalog.json) | 773 | 3.42% | Actual scoring network used for uploads |

Each density uses 22,578 possible undirected pairs among 213 skills. The vocabulary combines O*NET technology examples with additional tools. Occupation requirements are excluded from this denominator.

### Why the same cutoff produced different graphs

The [controlled comparison](density.json) embeds the same skill and category strings with two FastEmbed models. At a fixed cosine threshold of 0.60, MiniLM connects 217 pairs and BGE connects 15,451. The median similarity shifts from 0.232 to 0.627. The threshold-only experiment differs from the archived graph by eight links. With the application's top-five selection and anchor links, rebuilding the BGE graph reproduces all 773 current links and weights.

## Held-out results

The original split contains 15 training jobs with 272 profiles and 15 held-out jobs with 268 profiles. All 540 candidate–job pairs were scored. For every job, six bridgeable examples were compared with six weak ones. The table averages over the 15 held-out jobs. The 95% intervals come from 1,000 whole-job bootstrap resamples with seed 123. The [machine-readable report](replay.json) includes both splits, per-job metrics, paired differences and input checksums.

| Method | Bridgeable over weak | nDCG@10 |
| --- | ---: | ---: |
| Historical sparse, weighted | 0.859 [0.752, 0.944] | 0.922 [0.875, 0.960] |
| BGE cosine | 0.454 [0.289, 0.626] | 0.908 [0.878, 0.940] |
| Historical dense, weighted | 1.000 [1.000, 1.000] | 0.614 [0.554, 0.671] |
| Current graph, experimental weighting | 0.923 [0.880, 0.967] | 0.723 [0.650, 0.793] |
| Current application scoring | 0.348 [0.244, 0.448] | 0.891 [0.872, 0.912] |
| TF-IDF cosine | 0.002 [0.000, 0.006] | 0.819 [0.811, 0.825] |
| Direct overlap | 0.000 [0.000, 0.000] | 0.819 [0.811, 0.825] |

The historical sparse method scored 0.859259 against 0.453704 for BGE cosine. The paired difference before rounding was **+0.405556** with a 95% interval of [0.269, 0.541]. For nDCG@10 the difference was +0.014, with an interval spanning zero.

**Reference benchmark scoring** in the app uses the historical sparse graph and the same weighted scorer as this experiment. The standard ranker trails cosine on this fixture. The experimental weighted methods use a 0.70 cost cutoff, a separate two-hop limit, job-specific demand and twice the remaining similarity as uncapped credit. This can give a related skill more credit than a direct match. The dense graph's perfect pair preference alongside low nDCG illustrates why this is risky. Standard rankings keep the original 0.30 cutoff and 0.90 cap.

Bridge ranking gives half credit for ties. nDCG@10 uses linear relevance grades 0–3 with expected gain across tied positions. BGE cosine compares comma-separated skill lists. TF-IDF treats each skill as a term. The [independent examples](../src/synapse/eval/METHODOLOGY.md) use different labels and gain, so their numbers are separate. Neither experiment measures real applicant outcomes.

## Reproduce

Run these commands in an installed checkout from the project root. The first model run may download MiniLM and BGE. A full Git history is required. Only the public reference data are read. The application never loads upstream graph artifacts.

```sh
git clone https://github.com/subhrajit36/Synapse.git .cache/reference
git -C .cache/reference checkout --detach 8a5c0a58eceea7590ea83bd4d2743cedc952e29b
python -m synapse.eval.replay .cache/reference/data/eval/v2/dataset.json --reference-repo .cache/reference
python -m pytest -q tests/test_replay.py
```

To enable the same sparse model for uploaded profiles, run `python -m synapse.eval.history .cache/reference` from the project root. Restart the app, select **Reference benchmark scoring** and rank a batch. Adjust the weight beside each extracted requirement to rerank. Lists start with equal weights. The HTTP ranking and chat routes and MCP ranking tools accept `reference: true` and a `skills` mapping such as `{"Python": 1.5, "Kubernetes": 1.0}`. The standard role finder and catalog examples stay unchanged.

To verify the HTTP ranker against all 540 labeled profiles, set `SYNAPSE_REFERENCE_DATASET` to `.cache/reference/data/eval/v2/dataset.json` and run `python -m pytest -q tests/test_reference.py`. This checks the per-job metrics with the dataset's supplied candidate skills and job weights. It does not benchmark PDF parsing or language model extraction.

The importer writes only the sparse skill pairs and weights to `private/reference-sparse.json` (under `SYNAPSE_STATE` when configured). The server verifies its digest before use. The optional graph leaves the SQLite and Neo4j catalogs and saved profiles intact.

The verification code checks SHA-256 digests before decoding the two historical graphs and substitutes inert records for all serialized classes. The research command reads only graph connections and numeric weights. No raw upstream data files are republished here. Use `python -m synapse.eval.density` for the standalone model comparison.
