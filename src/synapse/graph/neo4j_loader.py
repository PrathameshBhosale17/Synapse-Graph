"""Verify both the skill network and the occupation assignments."""

from synapse_graph.graph import load


def verify(store):
    catalog, _ = load()
    graph = store.network(catalog)
    records = store.query("""
        MATCH (r:SGRole) OPTIONAL MATCH (r)-[:SG_REQUIRES]->(s:SGSkill)
        RETURN r.code AS code, r.name AS name, collect(s.name) AS skills
    """).records
    roles = {r["code"]: dict(name=r["name"], skills=sorted(r["skills"])) for r in records}
    if roles != catalog["roles"]:
        raise RuntimeError("Neo4j role requirements differ from the active catalog.")
    return dict(skills=len(graph), links=graph.number_of_edges(), roles=len(roles),
                requirements=sum(len(r["skills"]) for r in roles.values()))
