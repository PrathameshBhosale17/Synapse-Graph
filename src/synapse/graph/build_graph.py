"""Export the current catalog as a NetworkX snapshot for offline analysis."""

import argparse
from html import escape
import pickle
from pathlib import Path

from synapse_graph.graph import generate, load


def snapshot():
    data, graph = load()
    for name, category in data["skills"].items():
        graph.nodes[name].update(kind="skill", category=category)
    for _, _, attrs in graph.edges(data=True):
        attrs.update(relation="similar", weight=round(1 - attrs["cost"], 6))
    for code, role in data["roles"].items():
        graph.add_node(role["name"], kind="role", code=code)
        graph.add_edges_from(((role["name"], skill) for skill in role["skills"]), relation="requires")
    return graph


def export(path):
    graph = snapshot()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(graph, protocol=5))
    return graph


def report(graph, output):
    """Write a self-contained, searchable view of role and skill connections."""
    items = sorted(graph, key=str.casefold)
    sections = []
    for name in items:
        node = graph.nodes[name]
        label = node.get("category", node.get("code"))
        neighbors = []
        for other, attrs in sorted(graph[name].items()):
            weight = f" · {attrs['weight']:.3f}" if "weight" in attrs else ""
            neighbors.append(f'<li>{escape(other)}{weight}</li>')
        sections.append(f'<details data-kind="{node["kind"]}"><summary>{escape(name)}'
                        f'<small>{escape(label)} · {len(neighbors)} links</small></summary>'
                        f'<ul>{"".join(neighbors)}</ul></details>')
    page = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Synapse Graph | Catalog</title>
<style>
body{max-width:880px;margin:auto;padding:4vw;background:#f4f7fa;color:#172941;font:16px/1.6 system-ui}
h1{letter-spacing:-1px;margin-bottom:0}section{position:sticky;top:0;padding:18px 0;background:#f4f7fa}
input,select,details{font:inherit;background:white;border:1px solid #d4dfe9;border-radius:9px;padding:12px}
details{margin:7px 0}summary{font-weight:600;cursor:pointer}small{display:block;color:#076d61}
ul{columns:2;padding-left:24px}li{break-inside:avoid}input{max-width:50%}
</style><main><h1>Skill and role catalog</h1>
<p>Explore the modified O*NET catalog. Numbers next to skills show similarity.
Unweighted links connect occupations and tools. Two occupation lists have no qualifying requirements.</p>
<section><input id="search" placeholder="Find a skill or role" aria-label="Search by name">
<select id="kind" aria-label="Node type"><option value="">Everything</option>
<option value="role">Roles</option><option value="skill">Skills</option></select>
<output id="total"></output></section>""" + "\n".join(sections) + """
</main><script>
const query=document.getElementById('search'), type=document.getElementById('kind');
function filter(){
  let count=0;
  for(const item of document.querySelectorAll('details')){
    const name=item.querySelector('summary').firstChild.textContent;
    item.hidden=(type.value && item.dataset.kind!==type.value) ||
      !name.toLowerCase().includes(query.value.trim().toLowerCase());
    if(!item.hidden) count++;
  }
  document.getElementById('total').value=count+' results';
}
query.oninput=type.onchange=filter;filter();
</script></html>"""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="Refresh O*NET and FastEmbed first")
    parser.add_argument("--output", type=Path, default=Path("data/skill_graph.pkl"))
    args = parser.parse_args()
    if args.rebuild:
        generate()
    graph = export(args.output)
    report(graph, Path("reports/graph_report.html"))
    print(graph.number_of_nodes(), "nodes,", graph.number_of_edges(), "edges")
