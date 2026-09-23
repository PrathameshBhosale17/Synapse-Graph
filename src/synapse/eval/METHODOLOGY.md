# How the examples are scored

Version 1 varies the number of direct matches, from all six required skills down to zero. It checks whether a complete profile ranks first. Version 2 keeps an exact profile and an unrelated control and adds eight paired comparisons per job. Each pair shares the same direct matches. One profile draws its other skills from the job's O*NET occupation list. The other draws from outside that list.

The generator selects 30 eligible occupations in code order. Each job receives six distinct requirements. Each profile contains six skills. A fixed seed derived from the occupation code makes every draw repeatable. Run `python -m synapse.eval.dataset` to rebuild both snapshots, then `python -m synapse.eval.run_eval` to verify the checksums and rankings.

## Outcomes

Pair preference measures the fraction of pairs where the profile with same-occupation tools scores higher. A tie counts as half a win. For nDCG@10 the relevance grade is the count of exact requirements plus half a point for same-occupation extras. The scorer averages gain across tied scores before applying logarithmic rank discounts. Results are averages across jobs. Intervals resample entire jobs with replacement 1,000 times using seed 123.

The comparison uses the current embedding graph, a graph connecting tools in the same category, direct coverage, uniform credit for missing requirements and TF-IDF cosine over skill names. Flat credit is a linear transformation of direct coverage, so these two controls should tie. The distance sweep keeps a maximum of two hops and includes a direct-only control.

## Interpretation

Occupation membership is a proxy for related experience. It does not establish that two tools are substitutes. The constructed relevance grades reward exact overlap by design. No hiring outcomes, independent human judgments or held-out applicants were measured. The results cannot validate a hiring policy or reproduce a separate study.

Run `python -m synapse.eval.run_eval_arms` to regenerate the checked-in offline results. Use `python -m synapse_graph.evaluate` for optional runs with a complete local set of relationship labels.
