"""The same ranking flow powers HTTP, MCP and Streamlit."""

import os
from pathlib import Path
from uuid import UUID

from .assistant import explain
from .documents import Vocabulary, read
from .graph import load
from .pipeline import Extractor, fingerprint
from .reference import load_reference
from .scoring import rank, score
from .storage import FileStore, NeoStore


def check_batch(batch):
    try:
        parsed = UUID(batch)
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid session ID.") from None
    if parsed.version != 4:
        raise ValueError("Use a random UUID for the session.")
    return str(parsed)


class Service:
    def __init__(self, directory=None, store=None):
        path = Path(directory or os.getenv("SYNAPSE_STATE", "private"))
        self.data, self.network = load()
        self.reference = load_reference(self.data["skills"])
        self.store = store or (NeoStore() if os.getenv("NEO4J_URI") else FileStore(path))
        if isinstance(self.store, NeoStore):
            self.network = self.store.network(self.data)
        self.extractor = Extractor(Vocabulary(self.data["skills"]), path)

    def upload(self, batch, filename, content, cloud=False):
        batch = check_batch(batch)
        text = read(filename, content)
        ident = fingerprint(text, cloud)
        for row in self.store.profiles(batch):
            if row["id"] == ident:
                return {**row, "reused": True}
        skills = self.extractor.extract(text, batch, cloud)
        if not skills:
            raise ValueError("No catalog skills found. Check the document text.")
        profile = dict(id=ident, name=Path(filename).stem[:100], skills=skills)
        created = self.store.save(batch, profile)
        return {**profile, "reused": not created}

    def job(self, batch, text, cloud=False):
        return self.extractor.extract(text, check_batch(batch), cloud)

    def roles(self, batch, candidate):
        profiles = self.store.profiles(check_batch(batch))
        person = next((p for p in profiles if p["id"] == candidate), None)
        if person is None:
            raise ValueError("Candidate not found in this batch.")
        matches = []
        for code, role in self.data["roles"].items():
            if role["skills"]:
                result = score(self.network, role["skills"], person["skills"])
                matches.append(dict(code=code, title=role["name"], score=result["score"]))
        return sorted(matches, key=lambda item: (-item["score"], item["title"]))[:5]

    def ranking(self, batch, required, reference=False):
        if not required or not set(required) <= set(self.network):
            raise ValueError("Extract the job skills before ranking.")
        if reference and self.reference is None:
            raise ValueError("Reference graph unavailable. See the benchmark setup guide.")
        if isinstance(required, dict) and not reference:
            raise ValueError("Select reference scoring to use requirement weights.")
        graph = self.reference if reference else self.network
        return rank(graph, required, self.store.profiles(check_batch(batch)), reference=reference)

    def ask(self, batch, required, question, cloud=False, reference=False):
        return explain(question, self.ranking(batch, required, reference), cloud)

    def close(self):
        self.extractor.close()
        self.store.close()
