"""Public language selection and the AST/value helpers the facade exports."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from cypher_dsl import (
    AstNode,
    Builder,
    Clause,
    Configuration,
    DslError,
    Expression,
    GraphPattern,
    InTransactions,
    Language,
    Literal,
    PathSelector,
    QuantifiedPathPattern,
    Quantifier,
    Renderer,
    Requirement,
    SubqueryCallClause,
    UnsupportedFeatureError,
    Where,
    any_paths,
    asterisk,
    count,
    create,
    desc,
    dynamic_label,
    exists,
    freeze_value,
    list_,
    lit,
    map_,
    match,
    name,
    node,
    param,
    path_phrase,
    returning,
    shortest,
    thaw_value,
)
from cypher_dsl.parameters import same_binding

PERSON = node("Person", name="p")


def test_configuration_defaults_to_automatic_language() -> None:
    configuration = Configuration(server_version="5.26")

    assert configuration.language is Language.AUTO


def test_a_plain_statement_has_no_prefix_in_automatic_mode() -> None:
    assert Renderer.get(Configuration(server_version="2026.05")).render(returning(lit(1))).cypher == "RETURN 1"


@pytest.mark.parametrize(
    ("language", "expected"),
    [
        (Language.CYPHER_5, "CYPHER 5 RETURN 1"),
        (Language.CYPHER_25, "CYPHER 25 RETURN 1"),
        (Language.NONE, "RETURN 1"),
    ],
)
def test_explicit_language_settings_select_the_prefix(language: Language, expected: str) -> None:
    renderer = Renderer.get(Configuration(server_version="2026.05", language=language))

    assert renderer.render(returning(lit(1))).cypher == expected


def test_cypher_25_is_refused_below_2025_06_at_construction() -> None:
    with pytest.raises(UnsupportedFeatureError, match=r"CYPHER 25 requires Neo4j 2025\.06 or later"):
        Configuration(server_version="2025.05", language=Language.CYPHER_25)

    accepted = Configuration(server_version="2025.06", language=Language.CYPHER_25)
    assert accepted.language is Language.CYPHER_25


def _parameterised_shortest_statement() -> Builder:
    chain = PERSON.relationship_to(node("Person"), "KNOWS")
    phrase = path_phrase(chain, variable=name("route"), selector=shortest(param("k")))
    return match(phrase).returning("route")


@pytest.mark.parametrize("version", ["5.26", "2025.05"])
def test_a_parameterised_selector_requires_2025_06(version: str) -> None:
    configuration = Configuration(server_version=version)

    with pytest.raises(UnsupportedFeatureError, match=r"PARAMETERISED PATH SELECTOR requires Neo4j 2025\.06 or later"):
        Renderer.get(configuration).render(_parameterised_shortest_statement())


@pytest.mark.parametrize(
    ("language", "prefix"),
    [
        (Language.AUTO, "CYPHER 25 "),
        (Language.CYPHER_25, "CYPHER 25 "),
        (Language.NONE, ""),
    ],
)
def test_a_parameterised_selector_selects_cypher_25(language: Language, prefix: str) -> None:
    configuration = Configuration(server_version="2025.06", language=language)

    rendered = Renderer.get(configuration).render(_parameterised_shortest_statement())

    assert rendered.cypher == (f"{prefix}MATCH route = SHORTEST $k (p:Person)-[:KNOWS]->(:Person) RETURN route")


def test_a_parameterised_selector_refuses_a_cypher_5_pin() -> None:
    configuration = Configuration(server_version="2025.06", language=Language.CYPHER_5)

    with pytest.raises(UnsupportedFeatureError, match=r"PARAMETERISED PATH SELECTOR requires CYPHER 25"):
        Renderer.get(configuration).render(_parameterised_shortest_statement())


def test_language_none_does_not_lower_the_parameterised_selector_floor() -> None:
    configuration = Configuration(server_version="2025.05", language=Language.NONE)

    with pytest.raises(UnsupportedFeatureError, match=r"requires Neo4j 2025\.06 or later"):
        Renderer.get(configuration).render(_parameterised_shortest_statement())


@pytest.mark.parametrize("factory", [shortest, any_paths])
def test_a_selector_factory_rejects_a_missing_count(factory: Callable[[object], PathSelector]) -> None:
    with pytest.raises(DslError, match=r"positive integer or a parameter built with param\(\)"):
        factory(None)


@pytest.mark.parametrize("count", [True, "k", lit(2), name("k"), param("k") + lit(1), 0, -1])
def test_a_selector_count_must_be_a_positive_integer_or_a_parameter(count: object) -> None:
    with pytest.raises(DslError, match=r"positive integer or a parameter built with param\(\)"):
        shortest(count)


def test_all_shortest_refuses_a_parameter_count() -> None:
    with pytest.raises(DslError, match="all_shortest"):
        PathSelector(param("k"), shortest=True, groups=True, _all_shortest=True)


def test_configuration_rejects_a_language_value_that_is_not_the_enum() -> None:
    with pytest.raises(UnsupportedFeatureError, match=r"language is Language\.AUTO"):
        Configuration(server_version="2026.10", language="AUTO")


def test_expression_and_clause_share_the_ast_base() -> None:
    assert issubclass(Expression, AstNode)
    assert issubclass(Clause, AstNode)
    assert isinstance(match(PERSON).clauses[0], Clause)


def test_independently_built_expressions_render_the_same_text() -> None:
    ordered = PERSON["age"] + PERSON["bonus"] * 2
    same = PERSON["age"] + PERSON["bonus"] * 2
    different = PERSON["age"] - PERSON["bonus"] * 2
    renderer = Renderer.get(Configuration(server_version="5.26"))

    assert renderer.render(match(PERSON).returning(ordered)).cypher == (
        renderer.render(match(PERSON).returning(same)).cypher
    )
    assert renderer.render(match(PERSON).returning(ordered)).cypher != (
        renderer.render(match(PERSON).returning(different)).cypher
    )
    assert renderer.render(returning(map_({"a": list_(1, 2)}))).cypher == (
        renderer.render(returning(map_({"a": list_(1, 2)}))).cypher
    )
    assert renderer.render(returning(map_({"a": list_(1, 2)}))).cypher != (
        renderer.render(returning(map_({"a": list_(1, 3)}))).cypher
    )


def test_statements_built_from_the_same_syntax_render_the_same_text() -> None:
    first = match(PERSON).where(PERSON["city"] == "Berlin").returning(PERSON["city"]).build()
    same = match(PERSON).where(PERSON["city"] == "Berlin").returning(PERSON["city"]).build()
    different = match(PERSON).where(PERSON["city"] == "Paris").returning(PERSON["city"]).build()
    renderer = Renderer.get(Configuration(server_version="5.26"))

    assert renderer.render(first).cypher == renderer.render(same).cypher
    assert renderer.render(first).cypher != renderer.render(different).cypher


def test_a_retained_builder_body_renders_inside_its_owner() -> None:
    loose = Builder().match(node("Person", name="p"))
    same = Builder().match(node("Person", name="p"))
    different = Builder().match(node("Person", name="q"))
    renderer = Renderer.get(Configuration(server_version="5.26"))

    assert renderer.render(returning(exists(loose))).cypher == renderer.render(returning(exists(same))).cypher
    assert renderer.render(returning(exists(loose))).cypher != renderer.render(returning(exists(different))).cypher
    with pytest.raises(DslError, match="does not finalise"):
        loose.build()


def test_frozen_value_helpers_snapshot_compare_and_thaw() -> None:
    frozen = freeze_value({"a": [1, 2]})

    assert same_binding(frozen, freeze_value({"a": [1, 2]})) is True
    assert same_binding(frozen, freeze_value({"a": [1, 3]})) is False
    thawed = thaw_value(frozen)
    assert thawed == {"a": [1, 2]}
    thawed["a"].append(3)
    assert thaw_value(frozen) == {"a": [1, 2]}


def test_dynamic_label_requirement_records_its_release_floor() -> None:
    statement = match(node(dynamic_label(param("label")), name="n")).returning(name("n")).build()

    assert Requirement("DYNAMIC LABELS", (5, 26), None) in statement.requirements


def test_group_by_requirement_is_owned_by_the_projection() -> None:
    statement = (
        match(PERSON).returning(PERSON["city"], count(asterisk()).alias("total")).group_by(PERSON["city"]).build()
    )

    assert Requirement("GROUP BY", (2026, 7), "CYPHER 25") in statement.requirements


def test_children_is_a_property_that_returns_the_syntax_children() -> None:
    statement = match(PERSON).where(PERSON["city"] == "Berlin").returning(PERSON["city"]).build()

    assert isinstance(type(statement).children, property)
    assert statement.children == statement.clauses
    assert all(isinstance(child, AstNode) for child in statement.children)


def test_children_follow_the_field_order_of_an_expression() -> None:
    bonus = PERSON["bonus"]
    sum_expression = bonus + 1

    assert sum_expression.children[0] is bonus
    assert isinstance(sum_expression.children[1], Literal)


def test_children_of_a_match_are_the_patterns_then_the_filter() -> None:
    clause = match(PERSON).where(PERSON["city"] == "Berlin").returning(PERSON["city"]).build().clauses[0]

    patterns, attached_filter = clause.children
    assert patterns is PERSON
    assert isinstance(attached_filter, Where)


def test_children_of_a_graph_pattern_are_its_patterns() -> None:
    pattern = match(PERSON).clauses[0].pattern

    assert isinstance(pattern, GraphPattern)
    assert pattern.children == pattern.patterns


def test_children_of_a_relationship_chain_start_at_the_start_node() -> None:
    movie = node("Movie", name="m")
    chain = PERSON.relationship_to(movie, "ACTED_IN")
    relationship = chain.children[1]

    assert chain.children == (PERSON, relationship)
    assert relationship.children == (relationship.type_expression, movie)


def test_children_of_a_relationship_place_properties_before_the_reached_node() -> None:
    movie = node("Movie", name="m")
    chain = PERSON.relationship_to(movie, "ACTED_IN", properties={"since": 2000})
    relationship = chain.relationships[0]

    assert relationship.children == (relationship.type_expression, relationship.properties, movie)


def test_children_of_a_path_phrase_place_the_name_and_selector_first() -> None:
    movie = node("Movie", name="m")
    phrase = path_phrase(PERSON.relationship_to(movie, "ACTED_IN"), variable=name("route"), selector=shortest(1))

    assert phrase.children == (phrase.variable, phrase.selector, *phrase.segments)


def test_children_of_a_subquery_call_place_the_imports_before_the_body() -> None:
    movie = node("Movie", name="m")
    body = match(movie).returning(movie["title"]).build()
    statement = match(PERSON).call(body, imports=("p",)).returning(name("title"))
    clause = next(child for child in statement.clauses if isinstance(child, SubqueryCallClause))

    assert clause.children == (*clause.imports, clause.subquery)


def test_children_of_a_subquery_call_place_the_modifier_last() -> None:
    body = create(node("Clone"))
    workers = param("workers", 4)
    rows = param("rows", 100)
    modifier = InTransactions(rows=rows, concurrency=workers)
    statement = match(PERSON).call(body, imports=("p",), in_transactions=modifier).returning(PERSON)
    clause = next(child for child in statement.clauses if isinstance(child, SubqueryCallClause))

    assert clause.children == (*clause.imports, clause.subquery, modifier)
    assert modifier.children == (workers, rows)


def test_children_of_a_quantified_path_place_the_predicate_before_the_quantifier() -> None:
    movie = node("Movie", name="m")
    chain = PERSON.relationship_to(movie, "ACTED_IN")
    predicate = PERSON["age"] < movie["released"]
    quantified = chain.quantified(Quantifier.one_or_more(), where=predicate)

    assert isinstance(quantified, QuantifiedPathPattern)
    assert quantified.children == (chain, predicate, quantified.quantifier)
    assert quantified.children[1] is predicate


def test_children_of_a_relationship_place_its_quantifier_before_the_reached_node() -> None:
    movie = node("Movie", name="m")
    chain = PERSON.relationship_to(movie, "ACTED_IN", quantifier=Quantifier.one_or_more())
    relationship = chain.relationships[0]

    assert relationship.children == (
        relationship.type_expression,
        relationship.quantifier,
        movie,
    )


def test_children_of_a_populated_projection_follow_the_rendered_modifier_order() -> None:
    clause = (
        match(PERSON)
        .returning(PERSON["city"], count(asterisk()).alias("total"))
        .group_by(PERSON["city"])
        .order_by(desc(PERSON["city"]))
        .skip(1)
        .limit(2)
        .build()
        .clauses[-1]
    )

    expressions = clause.children[:2]
    grouping, ordering, skip, limit = clause.children[2:]
    assert expressions == clause.expressions
    assert grouping is clause.group_by[0]
    assert ordering is clause.order_by[0]
    assert skip is clause.skip
    assert limit is clause.limit
