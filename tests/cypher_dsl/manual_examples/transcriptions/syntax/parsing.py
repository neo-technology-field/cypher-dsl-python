"""Public-DSL transcriptions for the syntax/parsing page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/syntax/parsing.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import Statement, contains, match, node


def description_contains_degree_sign() -> Statement:
    """Match a recipe whose description holds the degree sign and return it."""
    recipe = node("Recipe", name="r")
    return match(recipe).where(contains(recipe["description"], "°")).returning(recipe).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "syntax/parsing#description_contains_degree_sign": description_contains_degree_sign,
}
