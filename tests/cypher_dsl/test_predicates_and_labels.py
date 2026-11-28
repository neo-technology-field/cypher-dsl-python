"""Rendered forms for predicates, label predicates and dynamic labels."""

from __future__ import annotations

import pytest

from cypher_dsl import (
    ANY_LABEL,
    BinaryOperation,
    Configuration,
    DslError,
    LabelExpression,
    Language,
    Renderer,
    UnsupportedFeatureError,
    asterisk,
    boolean_operation,
    concat,
    condition,
    contains,
    count,
    create,
    dynamic_label,
    ends_with,
    has_label,
    in_,
    is_labeled,
    is_not_labeled,
    label,
    label_all,
    label_any,
    list_,
    lit,
    match,
    matches,
    merge,
    name,
    node,
    param,
    path_pattern,
    set_labels,
    starts_with,
)

NEWEST = Renderer.get(Configuration(server_version="2026.10"))
MINIMUM = Renderer.get(Configuration(server_version="5.26"))
PERSON = node("Person", name="p")


@pytest.mark.parametrize(
    ("predicate", "rendered"),
    [
        (contains(PERSON["title"], "Neo"), "MATCH (p:Person) WHERE p.title CONTAINS 'Neo' RETURN p"),
        (starts_with(PERSON["title"], "The"), "MATCH (p:Person) WHERE p.title STARTS WITH 'The' RETURN p"),
        (ends_with(PERSON["title"], "?"), "MATCH (p:Person) WHERE p.title ENDS WITH '?' RETURN p"),
        (matches(PERSON["title"], ".*Matrix.*"), "MATCH (p:Person) WHERE p.title =~ '.*Matrix.*' RETURN p"),
        (
            in_(PERSON["city"], list_("Berlin", "Paris")),
            "MATCH (p:Person) WHERE p.city IN ['Berlin', 'Paris'] RETURN p",
        ),
    ],
)
def test_named_string_and_membership_predicates_render_their_operators(predicate, rendered: str) -> None:
    assert NEWEST.render(match(PERSON).where(predicate).returning(PERSON)).cypher == rendered


def test_boolean_operation_joins_named_predicates() -> None:
    predicate = boolean_operation("AND", contains(PERSON["title"], "Neo"), starts_with(PERSON["title"], "The"))

    assert NEWEST.render(match(PERSON).where(predicate).returning(PERSON)).cypher == (
        "MATCH (p:Person) WHERE p.title CONTAINS 'Neo' AND p.title STARTS WITH 'The' RETURN p"
    )


@pytest.mark.parametrize(
    "build",
    [
        lambda: contains(asterisk(), "a"),
        lambda: contains(lit("a"), asterisk()),
        lambda: starts_with(asterisk(), "a"),
        lambda: ends_with(lit("a"), asterisk()),
        lambda: matches(asterisk(), ".*"),
        lambda: in_(asterisk(), list_(1)),
        lambda: in_(lit(1), asterisk()),
        lambda: concat(asterisk(), lit("a")),
    ],
)
def test_named_operand_positions_reject_a_bare_asterisk(build) -> None:
    with pytest.raises(DslError, match="not an asterisk"):
        build()


def test_count_and_projection_asterisks_remain_valid() -> None:
    assert NEWEST.render(match(PERSON).returning(asterisk())).cypher == "MATCH (p:Person) RETURN *"
    assert NEWEST.render(match(PERSON).returning(count(asterisk()).alias("total"))).cypher == (
        "MATCH (p:Person) RETURN count(*) AS total"
    )


def test_public_concat_is_the_expression_not_a_layout_helper() -> None:
    expression = concat(PERSON["first"], PERSON["last"])

    assert isinstance(expression, BinaryOperation)
    assert NEWEST.render(match(PERSON).returning(expression)).cypher == ("MATCH (p:Person) RETURN p.first || p.last")


def test_binary_operations_group_by_precedence() -> None:
    grouped = (PERSON["age"] + PERSON["bonus"]) * PERSON["factor"]
    ungrouped = PERSON["age"] + PERSON["bonus"] * PERSON["factor"]

    assert NEWEST.render(match(PERSON).returning(grouped)).cypher == (
        "MATCH (p:Person) RETURN (p.age + p.bonus) * p.factor"
    )
    assert NEWEST.render(match(PERSON).returning(ungrouped)).cypher == (
        "MATCH (p:Person) RETURN p.age + p.bonus * p.factor"
    )


def test_binary_operation_accepts_direct_logical_operators_with_their_precedence() -> None:
    and_inside_or = BinaryOperation("OR", BinaryOperation("AND", lit(True), lit(False)), lit(True))
    or_inside_and = BinaryOperation("AND", BinaryOperation("OR", lit(True), lit(False)), lit(True))

    assert NEWEST.render(match(PERSON).returning(and_inside_or)).cypher == (
        "MATCH (p:Person) RETURN true AND false OR true"
    )
    assert NEWEST.render(match(PERSON).returning(or_inside_and)).cypher == (
        "MATCH (p:Person) RETURN (true OR false) AND true"
    )


def test_accepted_boolean_literal_predicate_rule_is_preserved() -> None:
    assert NEWEST.render(match(PERSON).where(condition(lit(True))).returning(PERSON)).cypher == (
        "MATCH (p:Person) WHERE true RETURN p"
    )
    with pytest.raises(DslError, match="predicate must be a boolean"):
        condition(lit(1))


@pytest.mark.parametrize("operator", ["AND", "OR", "XOR"])
@pytest.mark.parametrize(
    ("left", "right"),
    [
        (asterisk(), lit(False)),
        (lit(True), asterisk()),
    ],
)
def test_direct_logical_binary_operation_rejects_a_bare_asterisk(operator, left, right) -> None:
    with pytest.raises(DslError, match=f"{operator} needs predicate operands"):
        BinaryOperation(operator, left, right)


def test_unary_operations_render_arithmetic_and_negated_predicates() -> None:
    assert NEWEST.render(match(PERSON).returning(-PERSON["rating"])).cypher == ("MATCH (p:Person) RETURN -p.rating")
    assert NEWEST.render(match(PERSON).where(~PERSON["active"]).returning(PERSON)).cypher == (
        "MATCH (p:Person) WHERE NOT p.`active` RETURN p"
    )


def test_has_label_renders_the_colon_form_of_a_label_expression() -> None:
    assert NEWEST.render(match(PERSON).where(has_label(PERSON, "Person")).returning(PERSON)).cypher == (
        "MATCH (p:Person) WHERE p:Person RETURN p"
    )
    assert (
        NEWEST.render(
            match(PERSON).where(has_label(PERSON, label("Manager") | ~label("Director"))).returning(PERSON)
        ).cypher
        == "MATCH (p:Person) WHERE p:Manager|!Director RETURN p"
    )
    assert NEWEST.render(match(PERSON).where(has_label(PERSON, ANY_LABEL)).returning(PERSON)).cypher == (
        "MATCH (p:Person) WHERE p:% RETURN p"
    )
    assert isinstance(ANY_LABEL, LabelExpression)


def test_has_label_rejects_a_value_that_is_not_a_named_element() -> None:
    with pytest.raises(DslError, match="A label predicate tests a node or a relationship"):
        has_label("Person", "Person")


def test_is_labeled_forms_require_cypher_25_from_2026_04() -> None:
    assert NEWEST.render(match(PERSON).where(is_labeled(PERSON, "Person")).returning(PERSON)).cypher == (
        "CYPHER 25 MATCH (p:Person) WHERE p IS LABELED Person RETURN p"
    )
    assert NEWEST.render(match(PERSON).where(is_not_labeled(PERSON, "Person")).returning(PERSON)).cypher == (
        "CYPHER 25 MATCH (p:Person) WHERE p IS NOT LABELED Person RETURN p"
    )


def test_is_labeled_rejects_2026_03_and_a_cypher_5_pin() -> None:
    older = Renderer.get(Configuration(server_version="2026.03"))
    with pytest.raises(UnsupportedFeatureError, match=r"IS LABELED requires Neo4j 2026\.04 or later"):
        older.render(match(PERSON).where(is_labeled(PERSON, "Person")).returning(PERSON))

    pinned = Renderer.get(Configuration(server_version="2026.10", language=Language.CYPHER_5))
    with pytest.raises(UnsupportedFeatureError, match="IS LABELED requires CYPHER 25, but language is set to CYPHER 5"):
        pinned.render(match(PERSON).where(is_labeled(PERSON, "Person")).returning(PERSON))


def test_dynamic_label_terms_render_their_three_forms() -> None:
    assert (
        NEWEST.render(match(node(dynamic_label(param("label")), name="n")).returning(name("n"))).cypher
        == "MATCH (n:$($label)) RETURN n"
    )
    assert NEWEST.render(
        match(PERSON).where(has_label(PERSON, label_any(param("names")))).returning(PERSON)
    ).cypher == ("CYPHER 25 MATCH (p:Person) WHERE p:$any($names) RETURN p")
    assert NEWEST.render(
        match(PERSON).where(has_label(PERSON, label_all(param("names")))).returning(PERSON)
    ).cypher == ("CYPHER 25 MATCH (p:Person) WHERE p:$all($names) RETURN p")


def test_dynamic_label_predicates_require_2025_07() -> None:
    older = Renderer.get(Configuration(server_version="2025.06"))
    statement = match(PERSON).where(has_label(PERSON, dynamic_label(param("label")))).returning(PERSON)

    with pytest.raises(UnsupportedFeatureError, match=r"DYNAMIC LABEL PREDICATES requires Neo4j 2025\.07 or later"):
        older.render(statement)
    assert NEWEST.render(statement).cypher == ("CYPHER 25 MATCH (p:Person) WHERE p:$($label) RETURN p")


def test_dynamic_label_renders_in_a_relationship_type_on_the_minimum_release() -> None:
    pattern = PERSON.relationship_to(node("Company", name="c"), dynamic_label(param("type")))

    assert MINIMUM.render(match(pattern).returning(name("p"))).cypher == (
        "MATCH (p:Person)-[:$($type)]->(c:Company) RETURN p"
    )


def test_a_dynamic_label_renders_in_set_labels() -> None:
    statement = match(PERSON).set_(set_labels(PERSON, "Employee", dynamic_label(param("label"))))

    assert MINIMUM.render(statement).cypher == "MATCH (p:Person) SET p:Employee:$($label)"


def test_create_and_merge_write_plain_dynamic_node_labels() -> None:
    student = create(node("Student", name="s").with_labels(dynamic_label(param("school"))))
    merged = merge(node(dynamic_label(param("school")), name="s"))

    assert MINIMUM.render(student).cypher == "CREATE (s:Student:$($school))"
    assert MINIMUM.render(merged).cypher == "MERGE (s:$($school))"


def test_create_and_merge_write_a_plain_dynamic_relationship_type() -> None:
    pattern = PERSON.relationship_to(node("Movie", name="m"), dynamic_label(param("type")))

    assert MINIMUM.render(create(pattern)).cypher == "CREATE (p:Person)-[:$($type)]->(m:Movie)"
    assert MINIMUM.render(merge(pattern)).cypher == "MERGE (p:Person)-[:$($type)]->(m:Movie)"


@pytest.mark.parametrize(
    ("build", "expected"),
    [
        (lambda: merge(node(label_all(param("labels")), name="n")), "MERGE (n:$all($labels))"),
        (
            lambda: merge(PERSON.relationship_to(node("Movie", name="m"), label_all(param("types")))),
            "MERGE (p:Person)-[:$all($types)]->(m:Movie)",
        ),
    ],
)
def test_write_label_positions_render_the_read_forms(build, expected) -> None:
    assert NEWEST.render(build()).cypher == expected


def test_with_labels_renders_a_read_form() -> None:
    student = node("Student", name="s").with_labels(label_any(param("labels")))

    assert NEWEST.render(match(student).returning("s")).cypher == "MATCH (s:Student:$any($labels)) RETURN s"


def test_read_pattern_accepts_a_static_node_colon_list() -> None:
    statement = match(node("Student", name="s").with_labels("Alum")).returning("s")

    assert NEWEST.render(statement).cypher == "MATCH (s:Student:Alum) RETURN s"


def test_a_read_pattern_renders_a_dynamic_node_colon_list() -> None:
    student = node("Student", name="s").with_labels(dynamic_label(param("school")))

    assert NEWEST.render(match(student).returning("s")).cypher == "MATCH (s:Student:$($school)) RETURN s"


def test_a_path_pattern_expression_renders_a_dynamic_node_colon_list() -> None:
    student = node("Student", name="s").with_labels(dynamic_label(param("school")))
    school = node("School", name="c")
    statement = match(student, school).where(path_pattern(student.relationship_to(school, "ATTENDS"))).returning("s")

    assert NEWEST.render(statement).cypher == (
        "MATCH (s:Student:$($school)), (c:School) WHERE (s:Student:$($school))-[:ATTENDS]->(c:School) RETURN s"
    )


def test_a_colon_list_is_not_a_relationship_type() -> None:
    colon = node("Student", name="s").with_labels("Alum").label_expression

    with pytest.raises(DslError, match=r"relationship type is one name or a \$\(\) term, not a colon list"):
        PERSON.relationship_to(node("School", name="c"), colon)


def test_a_colon_list_is_not_a_label_predicate_term() -> None:
    colon = node("Student", name="s").with_labels("Alum").label_expression

    with pytest.raises(DslError, match="A label predicate has no colon list"):
        has_label(PERSON, colon)
    with pytest.raises(DslError, match="A label predicate has no colon list"):
        is_labeled(PERSON, colon)


def test_a_colon_list_is_not_a_nested_boolean_label_term() -> None:
    colon = node("Student", name="s").with_labels("Alum").label_expression

    with pytest.raises(DslError, match=r"combines terms with &, \| or !"):
        colon & label("Staff")
    with pytest.raises(DslError, match=r"combines terms with &, \| or !"):
        label("Staff") | colon
    with pytest.raises(DslError, match=r"combines terms with &, \| or !"):
        _ = ~colon


def test_read_label_forms_still_render_in_a_match() -> None:
    assert NEWEST.render(match(node(label_any(param("labels")), name="n")).returning(name("n"))).cypher == (
        "MATCH (n:$any($labels)) RETURN n"
    )
    assert NEWEST.render(match(node(label_all(param("labels")), name="n")).returning(name("n"))).cypher == (
        "MATCH (n:$all($labels)) RETURN n"
    )


def test_literal_helpers_remain_ordinary_expressions() -> None:
    assert NEWEST.render(match(PERSON).returning(lit("Person"))).cypher == "MATCH (p:Person) RETURN 'Person'"
