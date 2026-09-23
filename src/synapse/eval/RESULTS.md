# Offline ranking methods

Synthetic v2 examples, 30 jobs and 540 profiles. Intervals use 1,000 whole-job bootstrap samples.

| Setting | Pair preference (95% interval) | nDCG@10 (95% interval) |
| --- | --- | --- |
| embedding | 0.598 [0.558, 0.638] | 0.980 [0.977, 0.983] |
| category | 0.613 [0.577, 0.650] | 0.979 [0.973, 0.984] |
| direct only | 0.500 [0.500, 0.500] | 0.987 [0.987, 0.987] |
| flat gap credit | 0.500 [0.500, 0.500] | 0.987 [0.987, 0.987] |
| TF-IDF cosine | 0.692 [0.594, 0.777] | 0.991 [0.989, 0.994] |

See [methodology](METHODOLOGY.md) for the proxy labels, ties and limitations.
The two hosted labeling experiments are excluded from these offline results.
