# Skill graph and scoring

The graph has 213 skills, 38 occupation nodes and 2,418 occupation requirements. The analytical export includes all 251 nodes. Ranking uses only the 773 skill similarity links. A shared occupation cannot create an artificial shortcut between unrelated tools.

The JSON catalog contains the modified O*NET data and the FastEmbed similarity values. Generation keeps five nearest neighbors per skill above the similarity floor and takes the union of those choices. A small set of explicit anchors fills gaps. See [the graph builder](../../synapse_graph/graph.py) and [data attribution](../../DATA.md).

## How a requirement earns credit

The [matching code](../../synapse_graph/scoring.py) starts a multi-source search at all recognized skills in the résumé. Each edge costs one minus its similarity. One search minimizes the sum of costs. An unweighted search computes the minimum number of steps. These paths can differ.

| Condition | Credit |
| --- | --- |
| Requirement appears directly | 1.00 |
| Minimum cost at most 0.30 and minimum hops at most two | 0.90 |
| No qualifying path | 0 |

The formula for a related skill is `min(0.90, 2 × (1 − cost))`. The cap applies throughout the current qualifying range. Repeated mentions cannot increase the score. The final score is the mean across distinct requirements, rounded to three decimal places.

## Worked example

A job lists Python, Docker, Kubernetes and Figma. A profile lists Python and Docker. Those two skills contribute 2.00. The path from Docker to Kubernetes contributes 0.90. Figma contributes zero. Dividing 2.90 by four yields 72.5%.

The path describes a connection in the catalog. It cannot verify hands-on experience. The experimental directed graph distinguishes substitutes, prerequisites and complements. Its labels do not alter production scores.

## Reproducing a score

```python
from synapse.matching import compare_text

result = compare_text("Python Docker Kubernetes Figma", "Python Docker")
assert result["score"] == 0.725
for item in result["details"]:
    print(item["skill"], item["status"], item["path"])
```
