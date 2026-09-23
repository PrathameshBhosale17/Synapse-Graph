"""Report point estimates and whole-job bootstrap intervals."""

import numpy as np

from synapse_graph.evaluate import dcg, metrics


def summarize(records, samples=1000, seed=123):
    values = np.asarray(records, dtype=float)
    if values.ndim != 2 or values.shape[1] != 2 or len(values) == 0:
        raise ValueError("Expected one pair of metrics per job.")
    indices = np.random.default_rng(seed).integers(len(values), size=(samples, len(values)))
    means = values[indices].mean(axis=1)
    limits = np.quantile(means, [.025, .975], axis=0)
    return {name: dict(mean=round(float(values[:,i].mean()), 6),
                       ci95=limits[:,i].round(6).tolist())
            for i,name in enumerate(["pair_preference", "ndcg_at_10"])}
