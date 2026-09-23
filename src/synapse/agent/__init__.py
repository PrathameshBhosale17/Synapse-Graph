"""Answer a question using the currently selected batch only."""

from synapse_graph.assistant import MODEL, enabled


def answer(service, batch, required, question, *, hosted=False):
    """Require explicit provider opt-in, even when credentials are present."""
    if hosted and not enabled():
        raise ValueError(f"{MODEL} is disabled. Choose local summaries.")
    return service.ask(batch, required, question, cloud=hosted)
