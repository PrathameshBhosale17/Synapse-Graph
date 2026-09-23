"""Answer questions about a validated batch from a local client."""

from ..agent import answer


def ask(service, batch, skills, question, *, hosted=False):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 700:
        raise ValueError("Enter a question of up to 700 characters.")
    return answer(service, batch, skills, question.strip(), hosted=hosted)
