# Which skill relationships should count?

The active graph uses cosine similarity between skill descriptions. The category control instead connects tools that share an O*NET category. The [offline comparison](../../src/synapse/eval/RESULTS.md) tests both on the same paired examples.

The eight hand-labeled rows in [typed_edge_cache.jsonl](typed_edge_cache.jsonl) illustrate alternatives. A substitute can be traversed in either direction. A prerequisite has a learning direction. Complementary tools may occur together without replacing each other. Unrelated pairs create no path. Run `python -m synapse.graph.typed_edges` to validate those examples.

The examples are illustrative and are excluded from the published benchmark. Full classification uses the optional local Llama 3 workflow described in the [README](../../README.md). Generated labels stay in the private local directory. The application continues to use its original similarity links regardless of the experiment.
