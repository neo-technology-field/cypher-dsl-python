"""Validation when a quantifier and a quantified path pattern are constructed.

Bounds are checked from the public signature. The four form checks assert an invariant on the
private form argument a factory supplies, so a factory that contradicts its own form fails at
construction instead of rendering a quantifier it does not mean.
"""

from __future__ import annotations

import pytest

from cypher_dsl import Configuration, DslError, Quantifier, Renderer, match, name, node
from cypher_dsl.patterns.quantified import _Form

RENDERER = Renderer.get(Configuration(server_version="5.26"))


@pytest.mark.parametrize("bound", [-1, 1.5, True])
def test_a_bound_must_be_a_non_negative_integer(bound: object) -> None:
    with pytest.raises(DslError, match="non-negative integer"):
        Quantifier(bound, None)


def test_a_lower_bound_cannot_exceed_its_upper_bound() -> None:
    with pytest.raises(DslError, match="cannot exceed"):
        Quantifier(5, 1)


def test_exactly_requires_equal_bounds() -> None:
    with pytest.raises(DslError, match="requires equal bounds"):
        Quantifier(1, 3, _Form.EXACT)


def test_at_most_requires_a_zero_lower_bound_and_an_upper_bound() -> None:
    with pytest.raises(DslError, match="at_most"):
        Quantifier(1, 3, _Form.AT_MOST)
    with pytest.raises(DslError, match="at_most"):
        Quantifier(0, None, _Form.AT_MOST)


def test_at_least_requires_an_open_upper_bound() -> None:
    with pytest.raises(DslError, match="at_least"):
        Quantifier(1, 2, _Form.AT_LEAST)


def test_between_requires_an_upper_bound() -> None:
    with pytest.raises(DslError, match="between"):
        Quantifier(1, None, _Form.BETWEEN)


def test_a_quantified_path_pattern_renders_a_repeated_inner_name() -> None:
    chain = (
        node("Station", name="s")
        .relationship_to(node("Station", name="t"), "LINK", name="g")
        .relationship_to(node("Station", name="u"), "LINK", name="g")
    )
    statement = match(chain.quantified(Quantifier.one_or_more())).returning(name("s"))

    assert RENDERER.render(statement).cypher == (
        "MATCH ((s:Station)-[g:LINK]->(t:Station)-[g:LINK]->(u:Station))+ RETURN s"
    )
