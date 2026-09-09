"""Private profile storage. All lookups require a batch ID."""

import json
import os
import sqlite3
from contextlib import closing


class FileStore:
    def __init__(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "profiles.sqlite"
        with closing(sqlite3.connect(self.path)) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS profiles(
                batch TEXT, id TEXT, name TEXT, skills TEXT, PRIMARY KEY(batch, id))""")
            con.commit()

    def save(self, batch, profile):
        with closing(sqlite3.connect(self.path)) as con:
            cur = con.execute("INSERT OR IGNORE INTO profiles VALUES (?,?,?,?)",
                              (batch, profile["id"], profile["name"], json.dumps(profile["skills"])))
            con.commit()
            return cur.rowcount == 1

    def profiles(self, batch):
        with closing(sqlite3.connect(self.path)) as con:
            rows = con.execute("SELECT id,name,skills FROM profiles WHERE batch=? ORDER BY id", (batch,))
            return [dict(id=k, name=n, skills=json.loads(s)) for k, n, s in rows]

    def close(self):
        pass


class NeoStore:
    """Neo4j 5.x. Dedicated labels keep the catalog separate from other apps."""

    def __init__(self):
        from neo4j import GraphDatabase

        self.db = os.getenv("NEO4J_DATABASE", "neo4j")
        self.driver = GraphDatabase.driver(
            os.environ["NEO4J_URI"],
            auth=(os.getenv("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"]),
            connection_timeout=5, max_transaction_retry_time=5,
        )
        self.driver.verify_connectivity()

    def query(self, cypher, **params):
        return self.driver.execute_query(cypher, parameters_=params, database_=self.db)

    def seed(self, data):
        for label, key in [("SGSkill", "name"), ("SGRole", "code"), ("SGProfile", "uid")]:
            self.query(f"CREATE CONSTRAINT IF NOT EXISTS FOR (x:{label}) REQUIRE x.{key} IS UNIQUE")
        self.query("""UNWIND $rows AS row MERGE (s:SGSkill {name: row.name})
                      SET s.category = row.category""",
                   rows=[dict(name=n, category=c) for n,c in data["skills"].items()])
        self.query("""UNWIND $links AS pair
                      MATCH (a:SGSkill {name: pair[0]}), (b:SGSkill {name: pair[1]})
                      MERGE (a)-[r:SG_SIMILAR]->(b) SET r.weight=pair[2]""", links=data["links"])
        self.query("""UNWIND $roles AS row MERGE (r:SGRole {code: row.code})
                      SET r.name=row.name WITH row,r UNWIND row.skills AS name
                      MATCH (s:SGSkill {name:name}) MERGE (r)-[:SG_REQUIRES]->(s)""",
                   roles=[dict(code=k, **v) for k,v in data["roles"].items()])

    def network(self, data):
        from .scoring import build_network

        skills = [r[0] for r in self.query("MATCH (s:SGSkill) RETURN s.name").records]
        links = [list(r.values()) for r in self.query(
            "MATCH (a:SGSkill)-[l:SG_SIMILAR]->(b:SGSkill) RETURN a.name,b.name,l.weight"
        ).records]
        if set(skills) != set(data["skills"]) or sorted(links) != sorted(data["links"]):
            raise RuntimeError("Neo4j catalog mismatch. Run the seed command on a fresh database.")
        return build_network(skills, links)

    def save(self, batch, profile):
        result = self.query("""
            MERGE (p:SGProfile {uid:$uid})
            ON CREATE SET p.batch=$batch,p.id=$doc.id,p.name=$doc.name
            WITH p UNWIND $doc.skills AS term
            MATCH (s:SGSkill {name:term}) MERGE (p)-[:SG_HAS]->(s)
        """, uid=batch + "/" + profile["id"], batch=batch, doc=profile)
        return result.summary.counters.nodes_created == 1

    def profiles(self, batch):
        rows = self.query("""
            MATCH (p:SGProfile {batch:$batch})
            OPTIONAL MATCH (p)-[:SG_HAS]->(s:SGSkill)
            RETURN p.id AS id,p.name AS name,collect(s.name) AS skills ORDER BY id
        """, batch=batch)
        return [dict(id=r["id"], name=r["name"], skills=sorted(r["skills"])) for r in rows.records]

    def close(self):
        self.driver.close()


if __name__ == "__main__":
    from dotenv import load_dotenv
    from .graph import load

    load_dotenv(".env")
    catalog, _ = load()
    with closing(NeoStore()) as database:
        database.seed(catalog)
        graph = database.network(catalog)
        print(len(graph), "skills,", graph.number_of_edges(), "links verified")
