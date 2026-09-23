"""Rebuild the offline evaluation outputs without accessing private data."""

import json
from pathlib import Path

from synapse_graph.evaluate import compare
from synapse_graph.graph import load
from .ablation import sweep
from .metrics import summarize
from .run_eval import check_saved


def write_reports(folder=Path("src/synapse/eval")):
    count = check_saved("v2")
    raw = compare(*load())
    summary = {method: summarize(values) for method, values in raw.items()}
    bundle = dict(dataset="v2", synthetic=True, comparisons=count, bootstrap_samples=1000,
                  scores=summary, excluded=["substitutes", "substitutes + prerequisites"])
    (folder / "ARMS_RESULTS.json").write_text(json.dumps(bundle, indent=2) + "\n",
                                             encoding="utf-8", newline="\n")
    for title, file, cases in [
        ("Offline ranking methods", "RESULTS.md", summary.items()),
        ("Effect of the distance cutoff", "ABLATION.md",
         [("Direct only" if c == 0 else f"{c:.2f}", row) for c, row in sweep()]),
    ]:
        lines = ["# " + title, "", "Synthetic v2 examples, 30 jobs and 540 profiles. "
                 "Intervals use 1,000 whole-job bootstrap samples.", "",
                 "| Setting | Pair preference (95% interval) | nDCG@10 (95% interval) |",
                 "| --- | --- | --- |"]
        for name, row in cases:
            cells = [name]
            for item in row.values():
                low, high = item["ci95"]
                cells.append(f"{item['mean']:.3f} [{low:.3f}, {high:.3f}]")
            lines.append("| " + " | ".join(cells) + " |")
        lines += ["", "See [methodology](METHODOLOGY.md) for the proxy labels, ties and limitations.",
                  "The two hosted labeling experiments are excluded from these offline results."]
        (folder / file).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write_reports()
