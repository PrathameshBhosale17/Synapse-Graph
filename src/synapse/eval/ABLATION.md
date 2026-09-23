# Effect of the distance cutoff

Synthetic v2 examples, 30 jobs and 540 profiles. Intervals use 1,000 whole-job bootstrap samples.

| Setting | Pair preference (95% interval) | nDCG@10 (95% interval) |
| --- | --- | --- |
| Direct only | 0.500 [0.500, 0.500] | 0.987 [0.987, 0.987] |
| 0.20 | 0.575 [0.540, 0.610] | 0.986 [0.983, 0.988] |
| 0.30 | 0.598 [0.558, 0.638] | 0.980 [0.977, 0.983] |
| 0.40 | 0.615 [0.571, 0.660] | 0.970 [0.962, 0.977] |

See [methodology](METHODOLOGY.md) for the proxy labels, ties and limitations.
The two hosted labeling experiments are excluded from these offline results.
