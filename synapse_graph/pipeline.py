"""Chunked skill extraction. Checkpoints contain skill names, never raw documents."""

import hashlib
import sqlite3
from pathlib import Path
from threading import Lock
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, END, StateGraph

from .assistant import MODEL, cloud_skills


class Progress(TypedDict):
    offset: int
    skills: list[str]


def fingerprint(text, cloud):
    mode = f"ollama:{MODEL}:v1" if cloud else "False"
    return hashlib.sha256((mode + ":" + text).encode()).hexdigest()


class Extractor:
    def __init__(self, vocab, directory):
        self.vocab = vocab
        self.lock = Lock()
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(directory / "progress.sqlite", check_same_thread=False)
        self.saver = SqliteSaver(self.conn)

    def extract(self, text, batch, cloud=False):
        words = text.split()
        if not words or len(text) > 80000:
            raise ValueError("Use between 1 and 80,000 characters.")
        if cloud and len(words) > 3600:
            raise ValueError("Turn off Llama 3 for documents longer than 3,600 words.")
        chunks = [" ".join(words[i:i+620]) for i in range(0, len(words), 600)]
        key = batch + ":" + fingerprint(text, cloud)
        config = {"configurable": {"thread_id": key}, "recursion_limit": len(chunks) + 5}

        def collect(state):
            chunk = chunks[state["offset"]]
            hits = cloud_skills(chunk, self.vocab) if cloud else self.vocab.find(chunk)
            return {"offset": state["offset"] + 1, "skills": sorted(set(state["skills"]).union(hits))}

        flow = StateGraph(Progress)
        flow.add_node("collect", collect)
        flow.add_edge(START, "collect")
        flow.add_conditional_edges("collect", lambda s: END if s["offset"] == len(chunks) else "collect")
        graph = flow.compile(checkpointer=self.saver)
        with self.lock:
            prior = graph.get_state(config)
            if prior.values and not prior.next:
                return prior.values["skills"]
            start = None if prior.next else {"offset": 0, "skills": []}
            return graph.invoke(start, config)["skills"]

    def close(self):
        self.conn.close()
