"""Manage the lifetime of the database and checkpoint connections."""

from contextlib import closing, contextmanager

from dotenv import load_dotenv
from synapse_graph.service import Service


@contextmanager
def open_engine(directory=None, store=None):
    if store is None:
        load_dotenv(".env")
    with closing(Service(directory=directory, store=store)) as service:
        yield service
