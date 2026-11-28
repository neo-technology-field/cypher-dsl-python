"""Inline predicates on node and relationship patterns."""

from __future__ import annotations

import pytest

from cypher_dsl import (
    Configuration,
    DslError,
    Quantifier,
    RelationshipDirection,
    Renderer,
    any_paths,
    has_label,
    lit,
    match,
    name,
    node,
    optional_match,
    param,
    path_pattern,
    path_phrase,
    relationship_pattern,
)

RENDERER = Renderer.get(Configuration(server_version="5.26"))


def test_a_node_predicate_follows_the_label_and_the_property_map() -> None:
    pattern = node(
        "Person",
        name="p",
        properties={"email": param("email")},
        predicate=name("p")["age"] > param("min_age"),
    )

    rendered = RENDERER.render(match(pattern).returning(name("p")))

    assert rendered.cypher == "MATCH (p:Person {email: $email} WHERE p.age > $min_age) RETURN p"
    assert rendered.unbound_parameters == frozenset({"email", "min_age"})


def test_a_node_predicate_binds_its_parameters() -> None:
    pattern = node(
        "Person",
        name="p",
        predicate=name("p")["email"] == param("email", "ada@example.com"),
    )

    rendered = RENDERER.render(match(pattern).returning(name("p")))

    assert rendered.cypher == "MATCH (p:Person WHERE p.email = $email) RETURN p"
    assert rendered.parameters == {"email": "ada@example.com"}


def test_a_relationship_predicate_follows_its_type_and_properties() -> None:
    chain = node("Person", name="p").relationship_to(
        node("Movie", name="m"),
        "ACTED_IN",
        name="r",
        properties={"since": 2000},
        predicate=name("r")["character"] == param("character"),
    )

    assert (
        RENDERER.render(match(chain).returning(name("p"))).cypher
        == "MATCH (p:Person)-[r:ACTED_IN {since: 2000} WHERE r.character = $character]->(m:Movie) RETURN p"
    )


@pytest.mark.parametrize(
    ("method_name", "relationship"),
    [
        ("relationship_to", "-[r:R WHERE r.enabled]->"),
        ("relationship_from", "<-[r:R WHERE r.enabled]-"),
        ("relationship_with", "-[r:R WHERE r.enabled]-"),
    ],
)
def test_every_direction_method_carries_the_predicate(method_name: str, relationship: str) -> None:
    source = node("A", name="a")
    target = node("B", name="b")
    chain = getattr(source, method_name)(target, "R", name="r", predicate=name("r")["enabled"])

    assert RENDERER.render(match(chain).returning(name("a"))).cypher == f"MATCH (a:A){relationship}(b:B) RETURN a"


@pytest.mark.parametrize(
    ("method_name", "relationship"),
    [
        ("relationship_to", "-[r:S WHERE r.enabled]->"),
        ("relationship_from", "<-[r:S WHERE r.enabled]-"),
        ("relationship_with", "-[r:S WHERE r.enabled]-"),
    ],
)
def test_every_chain_extension_carries_the_predicate(method_name: str, relationship: str) -> None:
    chain = node("A", name="a").relationship_to(node("B", name="b"), "R")
    extended = getattr(chain, method_name)(node("C", name="c"), "S", name="r", predicate=name("r")["enabled"])

    assert (
        RENDERER.render(match(extended).returning(name("a"))).cypher
        == f"MATCH (a:A)-[:R]->(b:B){relationship}(c:C) RETURN a"
    )


@pytest.mark.parametrize(
    ("direction", "relationship"),
    [
        (RelationshipDirection.OUTGOING, "-[:R WHERE a.enabled]->"),
        (RelationshipDirection.INCOMING, "<-[:R WHERE a.enabled]-"),
        (RelationshipDirection.UNDIRECTED, "-[:R WHERE a.enabled]-"),
    ],
)
def test_the_factory_takes_the_direction_and_the_predicate(direction: RelationshipDirection, relationship: str) -> None:
    source = node("A", name="a")
    target = node("B", name="b")
    chain = relationship_pattern(source, target, direction, "R", predicate=name("a")["enabled"])

    assert RENDERER.render(match(chain).returning(name("a"))).cypher == f"MATCH (a:A){relationship}(b:B) RETURN a"


def test_a_pattern_without_a_predicate_renders_as_before() -> None:
    chain = node("A", name="a").relationship_to(node("B", name="b"), "R", name="r")

    assert RENDERER.render(match(chain).returning(name("a"))).cypher == "MATCH (a:A)-[r:R]->(b:B) RETURN a"
    assert chain.start.predicate is None
    assert chain.relationships[0].predicate is None


def test_an_anonymous_node_predicate_has_no_leading_space() -> None:
    statement = match(node(predicate=param("active"))).returning(lit(1))

    assert RENDERER.render(statement).cypher == "MATCH (WHERE $active) RETURN 1"


def test_an_anonymous_relationship_predicate_has_no_leading_space() -> None:
    chain = node(name="a").relationship_to(node(name="b"), predicate=param("active"))

    assert RENDERER.render(match(chain).returning(name("a"))).cypher == ("MATCH (a)-[WHERE $active]->(b) RETURN a")


def test_with_labels_preserves_and_composes_with_the_predicate() -> None:
    base = node("Person", name="p")
    filtered = base.with_predicate(has_label(name("p"), "Director"))
    labelled = filtered.with_labels("Premium")

    assert base.predicate is None
    assert filtered.label_expression is base.label_expression
    assert labelled.predicate is filtered.predicate
    assert RENDERER.render(match(labelled).returning(name("p"))).cypher == (
        "MATCH (p:Person:Premium WHERE p:Director) RETURN p"
    )


def test_repeated_node_predicates_combine_with_and() -> None:
    pattern = node("Person", name="p").with_predicate(name("p")["enabled"]).with_predicate(name("p")["age"] > 18)

    assert RENDERER.render(match(pattern).returning(name("p"))).cypher == (
        "MATCH (p:Person WHERE p.enabled AND p.age > 18) RETURN p"
    )


def test_with_predicate_on_a_chain_applies_to_the_last_relationship_only() -> None:
    start = node("A", name="a")
    middle = node("B", name="b")
    end = node("C", name="c")
    chain = start.relationship_to(middle, "R").relationship_to(end, "S", name="last")

    filtered = chain.with_predicate(name("last")["delayed"])

    assert chain.relationships[-1].predicate is None
    assert filtered.start is chain.start
    assert filtered.endpoint is chain.endpoint
    assert filtered.relationships[0] is chain.relationships[0]
    assert RENDERER.render(match(filtered).returning(name("a"))).cypher == (
        "MATCH (a:A)-[:R]->(b:B)-[last:S WHERE last.delayed]->(c:C) RETURN a"
    )


def test_repeated_chain_predicates_combine_with_and() -> None:
    start = node("A", name="a")
    chain = start.relationship_to(node("B", name="b"), "R", name="last")

    filtered = chain.with_predicate(name("last")["delayed"]).with_predicate(name("last")["cancelled"])

    assert RENDERER.render(match(filtered).returning(name("a"))).cypher == (
        "MATCH (a:A)-[last:R WHERE last.delayed AND last.cancelled]->(b:B) RETURN a"
    )


def test_a_node_predicate_works_under_a_path_selector() -> None:
    start = node("Station", name="a")
    hub = node("Station", name="p", predicate=name("p")["hub"])
    end = node("Station", name="b")
    route = path_phrase(
        start.relationship_to(hub, "LINK").relationship_to(end, "LINK"),
        selector=any_paths(1),
    )

    assert RENDERER.render(match(route).returning(name("p"))).cypher == (
        "MATCH ANY 1 (a:Station)-[:LINK]->(p:Station WHERE p.hub)-[:LINK]->(b:Station) RETURN p"
    )


def test_a_quantified_relationship_keeps_its_predicate_inside_the_quantifier() -> None:
    chain = node("Station", name="s").relationship_to(
        node("Station", name="t"),
        "LINK",
        name="legs",
        quantifier=Quantifier.one_or_more(),
        predicate=name("legs")["delayed"],
    )

    assert chain.single_bindings() == ("s", "t")
    assert RENDERER.render(match(chain).returning(name("s"), name("legs"))).cypher == (
        "MATCH (s:Station)-[legs:LINK WHERE legs.delayed]->+(t:Station) RETURN s, legs"
    )


def test_a_path_phrase_declares_a_quantified_relationship_before_its_predicate() -> None:
    route = node("Station", name="a").relationship_to(
        node("Station", name="b"),
        "LINK",
        name="legs",
        quantifier=Quantifier.between(1, 2),
        predicate=name("legs")["delayed"],
    )
    phrase = path_phrase(route, variable=name("p"), selector=any_paths(1))

    assert RENDERER.render(match(phrase).returning(name("p"))).cypher == (
        "MATCH p = ANY 1 (a:Station)-[legs:LINK WHERE legs.delayed]->{1,2}(b:Station) RETURN p"
    )


def test_a_quantified_relationship_predicate_reads_its_own_name_as_a_singleton() -> None:
    probe = path_pattern(node(name="a").relationship_to(node(name="b"), name="r"))
    chain = node("A", name="a").relationship_to(
        node("B", name="b"),
        "R",
        name="r",
        quantifier=Quantifier.one_or_more(),
        predicate=probe,
    )

    assert RENDERER.render(match(chain).returning(name("a"))).cypher == (
        "MATCH (a:A)-[r:R WHERE (a)-[r]->(b)]->+(b:B) RETURN a"
    )


def test_an_inline_predicate_inside_a_quantified_path_pattern_is_kept() -> None:
    source = node("Station", name="s")
    target = node("Station", name="t")
    segment = source.relationship_to(
        target,
        "LINK",
        predicate=name("s")["departs"] < name("t")["arrives"],
    )
    route = segment.quantified(Quantifier.between(1, 3), where=name("s")["departs"] < name("t")["departs"])

    assert RENDERER.render(match(route).returning(name("s"), name("t"))).cypher == (
        "MATCH ((s:Station)-[:LINK WHERE s.departs < t.arrives]->(t:Station) "
        "WHERE s.departs < t.departs){1,3} RETURN s, t"
    )


def test_optional_match_carries_an_inline_predicate() -> None:
    statement = optional_match(node(name="p", predicate=name("p")["enabled"])).returning(name("p"))

    assert RENDERER.render(statement).cypher == "OPTIONAL MATCH (p WHERE p.enabled) RETURN p"


def test_a_bound_node_label_reuse_is_tested_inline_on_the_reference() -> None:
    person = node("Person", name="p")
    statement = match(person).match(node(name="p", predicate=has_label(name("p"), "Director"))).returning(name("p"))

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) MATCH (p WHERE p:Director) RETURN p")


def test_a_predicate_reads_a_name_bound_by_an_earlier_clause() -> None:
    statement = (
        match(node("Person", name="p"))
        .match(node("Person", name="q", predicate=name("q")["age"] > name("p")["age"]))
        .returning(name("q"))
    )

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) MATCH (q:Person WHERE q.age > p.age) RETURN q")


def test_a_predicate_reads_a_name_declared_by_a_later_pattern_in_the_same_match() -> None:
    statement = match(
        node("Person", name="p", predicate=name("p")["age"] > name("q")["age"]),
        node("Person", name="q"),
    ).returning(name("p"))

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person WHERE p.age > q.age), (q:Person) RETURN p")


def test_a_predicate_name_must_be_bound_at_its_position() -> None:
    statement = match(node("Person", name="p", predicate=name("other")["enabled"])).returning(name("p"))

    with pytest.raises(DslError, match="Name 'other' is not bound at this position"):
        RENDERER.render(statement)


@pytest.mark.parametrize(
    "build",
    [
        lambda: node("Person", name="p", predicate=lit(1)),
        lambda: node("Person", name="p").with_predicate(lit(1)),
        lambda: node("A", name="a").relationship_to(node("B", name="b"), "R", predicate=lit(1)),
        lambda: node("A", name="a").relationship_to(node("B", name="b"), "R").with_predicate(lit(1)),
    ],
    ids=["node", "node_with_predicate", "relationship", "relationship_with_predicate"],
)
def test_a_non_boolean_predicate_literal_is_rejected(build) -> None:
    with pytest.raises(DslError, match="A predicate must be a boolean"):
        build()


def test_children_of_a_node_place_the_predicate_after_the_properties() -> None:
    pattern = node(
        "Person",
        name="p",
        properties={"uid": param("uid")},
        predicate=name("p")["enabled"],
    )

    assert pattern.children == (
        pattern.label_expression,
        pattern.properties,
        pattern.predicate,
    )


def test_children_of_a_relationship_place_the_predicate_before_the_quantifier() -> None:
    chain = node("A", name="a").relationship_to(
        node("B", name="b"),
        "R",
        properties={"x": 1},
        predicate=name("a")["enabled"],
        quantifier=Quantifier.one_or_more(),
    )
    relationship = chain.relationships[0]

    assert relationship.children == (
        relationship.type_expression,
        relationship.properties,
        relationship.predicate,
        relationship.quantifier,
        relationship.right,
    )
