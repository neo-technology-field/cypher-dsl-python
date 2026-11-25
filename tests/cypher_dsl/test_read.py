"""End-to-end tests for the pipeline spine and the read slice."""

from __future__ import annotations

import pytest

from cypher_dsl import (
    BooleanOperation,
    Builder,
    Configuration,
    DslError,
    Expression,
    Renderer,
    UnsupportedFeatureError,
    condition,
    exists,
    has_label,
    lit,
    match,
    name,
    node,
    param,
    returning,
    with_,
)
from cypher_dsl.clauses.projection import ProjectionClause

RENDERER = Renderer.get(Configuration(server_version="5.26"))
PRETTY = Renderer.get(Configuration(server_version="5.26", pretty_print=True))

BOUND_NODE_LABEL_ERROR = (
    "Node 'p' is already bound. Use node(name='p') in the pattern and has_label() in WHERE to test its labels."
)


class CountingExpression(Expression):
    """Count build visits without taking part in name resolution."""

    def __init__(self) -> None:
        self.visits = 0

    def __setattr__(self, name: str, value: object) -> None:
        """Allow the counter to change; the node base refuses a second assignment."""
        object.__setattr__(self, name, value)

    def build_cypher(self, scope, writer):
        self.visits += 1
        writer.text("1")
        return scope


class ServiceCapturingExpression(Expression):
    """Keep the walk state it was given so the caller can mutate it after finalisation."""

    def __init__(self) -> None:
        self.state = None

    def __setattr__(self, name: str, value: object) -> None:
        """Allow the captured services to change; the node base refuses a second assignment."""
        object.__setattr__(self, name, value)

    def build_cypher(self, scope, writer):
        self.state = writer.state
        writer.text("1")
        return scope


class RequiringExpression(Expression):
    """State one capability requirement during its build."""

    def __init__(self, capability: str, minimum_version: tuple[int, ...], language: str | None = None) -> None:
        self.capability = capability
        self.minimum_version = minimum_version
        self.language = language

    def build_cypher(self, scope, writer):
        writer.state.require(self.capability, self.minimum_version, self.language)
        writer.text("1")
        return scope


def test_read_query_renders_compact() -> None:
    person = node("Person", name="p")

    statement = (
        match(person).where(person["rating"] > param("min_rating")).returning(person["display_name"], person["rating"])
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) WHERE p.rating > $min_rating RETURN p.display_name, p.rating"
    )


def test_read_query_renders_pretty_when_it_overflows() -> None:
    person = node("Person", name="p")

    statement = (
        match(person)
        .where((person["rating"] > param("min_rating")) & (person["email"] == param("email")))
        .returning(
            person["display_name"],
            person["rating"],
            person["uid"],
            person["email"],
            person["first_name"],
        )
    )

    assert PRETTY.render(statement).cypher == (
        "MATCH (p:Person)\n"
        "  WHERE p.rating > $min_rating AND p.email = $email\n"
        "RETURN p.display_name, p.rating, p.uid, p.email, p.first_name"
    )


def test_a_short_pretty_query_stays_on_one_line() -> None:
    person = node("Person", name="p")

    statement = match(person).returning(person["display_name"])

    assert PRETTY.render(statement).cypher == "MATCH (p:Person) RETURN p.display_name"


def test_match_renders_an_unlabelled_named_node() -> None:
    statement = match(node(name="p")).returning("p")

    assert RENDERER.render(statement).cypher == "MATCH (p) RETURN p"


def test_match_renders_an_unlabelled_node_in_a_chain() -> None:
    statement = match(node(name="p").relationship_to(node(), "FOO")).returning("p")

    assert RENDERER.render(statement).cypher == "MATCH (p)-[:FOO]->() RETURN p"


def test_an_unlabelled_node_keeps_its_properties() -> None:
    named = node(name="p", properties={"uid": param("uid", "ada")})
    anonymous = node(properties={"uid": param("uid", "ada")})

    named_rendered = RENDERER.render(match(named).returning("p"))
    anonymous_rendered = RENDERER.render(match(anonymous).returning(lit(1)))

    assert named_rendered.cypher == "MATCH (p {uid: $uid}) RETURN p"
    assert anonymous_rendered.cypher == "MATCH ({uid: $uid}) RETURN 1"
    assert named_rendered.parameters == {"uid": "ada"}
    assert anonymous_rendered.parameters == {"uid": "ada"}


def test_a_relationship_with_a_name_and_no_type_keeps_its_properties() -> None:
    chain = node(name="p").relationship_to(node(name="q"), name="r", properties={"since": 1999})

    assert RENDERER.render(match(chain).returning("p")).cypher == "MATCH (p)-[r {since: 1999}]->(q) RETURN p"


def test_a_relationship_with_only_properties_has_no_leading_space() -> None:
    chain = node(name="p").relationship_to(node(name="q"), properties={"since": 1999})

    assert RENDERER.render(match(chain).returning("p")).cypher == "MATCH (p)-[{since: 1999}]->(q) RETURN p"


def test_with_labels_adds_the_first_label_to_an_unlabelled_node() -> None:
    source = node(name="p")

    labelled = source.with_labels("Person")

    assert RENDERER.render(match(labelled).returning("p")).cypher == "MATCH (p:Person) RETURN p"
    assert RENDERER.render(match(source).returning("p")).cypher == "MATCH (p) RETURN p"
    assert source.children == ()


@pytest.mark.parametrize("label", ["Person", "Director"])
def test_match_rejects_a_label_on_an_already_bound_node(label: str) -> None:
    statement = match(node("Person", name="p")).match(node(label, name="p")).returning("p")

    with pytest.raises(DslError) as caught:
        statement.build()

    assert str(caught.value) == BOUND_NODE_LABEL_ERROR


def test_optional_match_rejects_a_label_on_an_already_bound_endpoint() -> None:
    bound = match(node("Person", name="p"))

    with pytest.raises(DslError) as caught:
        bound.optional_match(node("Person", name="p").relationship_to(node("Bar"), "FOO")).returning("p").build()
    assert str(caught.value) == BOUND_NODE_LABEL_ERROR

    statement = (
        bound.optional_match(node(name="p").relationship_to(node("Bar"), "FOO"))
        .where(has_label(name("p"), "Director"))
        .returning("p")
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) OPTIONAL MATCH (p)-[:FOO]->(:Bar) WHERE p:Director RETURN p"
    )


def test_match_rejects_a_label_on_a_node_repeated_in_the_same_clause() -> None:
    person = node("Person", name="p")

    with pytest.raises(DslError) as caught:
        match(person, person.relationship_to(node("Bar"), "FOO")).returning("p").build()
    assert str(caught.value) == BOUND_NODE_LABEL_ERROR

    statement = match(person, node(name="p").relationship_to(node("Bar"), "FOO")).returning("p")

    assert RENDERER.render(statement).cypher == "MATCH (p:Person), (p)-[:FOO]->(:Bar) RETURN p"


def test_match_rejects_a_label_on_an_alias_or_import() -> None:
    aliased = match(node("Person", name="m")).with_(name("m").alias("p")).match(node("Person", name="p")).returning("p")

    with pytest.raises(DslError) as caught:
        aliased.build()
    assert str(caught.value) == BOUND_NODE_LABEL_ERROR

    body = match(node("Person", name="p")).returning(name("p").alias("person"))
    imported = match(node("Person", name="p")).call(body, imports=("p",)).returning("person")

    with pytest.raises(DslError) as caught:
        imported.build()
    assert str(caught.value) == BOUND_NODE_LABEL_ERROR

    local = match(node("Person", name="p")).call(body).returning("person")

    assert RENDERER.render(local).cypher == (
        "MATCH (p:Person) CALL () { MATCH (p:Person) RETURN p AS person } RETURN person"
    )


def test_match_accepts_a_label_on_a_name_dropped_by_with() -> None:
    statement = (
        match(node("Person", name="p"), node("Movie", name="m"))
        .with_("m")
        .match(node("Person", name="p"))
        .returning("p")
    )

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person), (m:Movie) WITH m MATCH (p:Person) RETURN p")


def test_a_masked_name_is_reported_before_a_labelled_bound_repeat() -> None:
    person = node("Person", name="p")
    movie = node("Movie", name="m")
    body = match(person, movie)
    statement = match(person, movie).with_(name("m")).distinct().where(exists(body)).returning(name("m"))

    with pytest.raises(DslError, match="masked"):
        statement.build()


def test_ordinary_with_filter_sees_input_and_projected_names() -> None:
    person = node("Person", name="p")

    statement = (
        match(person)
        .with_(person["uid"].alias("uid"), person["display_name"].alias("display_name"))
        .where(person["uid"] == name("uid"))
        .where(person["display_name"] == name("display_name"))
        .returning(name("uid"), name("display_name"))
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) "
        "WITH p.uid AS uid, p.display_name AS display_name "
        "WHERE p.uid = uid AND p.display_name = display_name "
        "RETURN uid, display_name"
    )


def test_distinct_with_filter_sees_only_projected_names() -> None:
    person = node("Person", name="p")

    with pytest.raises(DslError, match="masked"):
        (
            match(person)
            .with_(person["uid"].alias("uid"))
            .distinct()
            .where(person["email"] == "x")
            .returning(name("uid"))
            .build()
        )

    statement = (
        match(person)
        .with_(person["uid"].alias("uid"))
        .distinct()
        .where(name("uid") == "someone")
        .returning(name("uid"))
    )
    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) WITH DISTINCT p.uid AS uid WHERE uid = 'someone' RETURN uid"
    )


def test_return_sees_only_the_projected_names() -> None:
    person = node("Person", name="p")

    with pytest.raises(DslError, match="not bound"):
        match(person).with_(person["uid"].alias("uid")).returning(person["display_name"]).build()

    assert RENDERER.render(match(person).with_(person["uid"].alias("uid")).returning("uid")).cypher == (
        "MATCH (p:Person) WITH p.uid AS uid RETURN uid"
    )


def test_graph_pattern_binds_names_before_checking_properties() -> None:
    city = node("City", name="c", properties={"name": name("p")["city"]})
    person = node("Person", name="p")

    statement = match(city, person).returning("c")

    assert RENDERER.render(statement).cypher == "MATCH (c:City {`name`: p.city}), (p:Person) RETURN c"


def test_an_earlier_match_cannot_read_a_name_declared_by_a_later_match() -> None:
    city = node("City", name="c", properties={"name": name("p")["city"]})
    person = node("Person", name="p")

    with pytest.raises(DslError, match="not bound"):
        match(city).match(person).returning("c").build()


def test_each_position_is_visited_once_per_walk() -> None:
    counted = CountingExpression()
    statement = returning(counted.alias("a"), counted.alias("b")).build()

    assert counted.visits == 2
    assert RENDERER.render(statement).cypher == "RETURN 1 AS a, 1 AS b"
    assert counted.visits == 4


def test_a_non_boolean_literal_predicate_is_rejected_at_construction() -> None:
    person = node("Person", name="p")

    with pytest.raises(DslError, match="predicate must be a boolean"):
        match(person).where(42)

    with pytest.raises(DslError, match="predicate must be a boolean"):
        lit(1) & lit(True)


def test_the_public_boolean_constructor_rejects_a_non_predicate_operand() -> None:
    with pytest.raises(DslError, match="BooleanOperation holds predicates"):
        BooleanOperation("AND", lit(42), condition(True))


def test_parameter_bindings_and_unbound_names_are_materialised() -> None:
    rendered = RENDERER.render(returning(param("value", 1), param("other")))

    assert rendered.cypher == "RETURN $value, $other"
    assert rendered.parameters == {"value": 1}
    assert rendered.unbound_parameters == frozenset({"other"})


def test_target_quoting_applies_when_the_fragment_is_rendered() -> None:
    quoted = Renderer.get(Configuration(server_version="5.26", always_escape_names=True))

    assert quoted.render(returning(lit(1).alias("p"))).cypher == "RETURN 1 AS `p`"


def test_equal_precedence_comparison_operands_are_grouped() -> None:
    statement = returning((lit(1) < 2) == (lit(3) < 4))

    assert RENDERER.render(statement).cypher == "RETURN (1 < 2) = (3 < 4)"


def test_a_property_receiver_is_grouped() -> None:
    statement = returning((lit(1) == 2)["x"])

    assert RENDERER.render(statement).cypher == "RETURN (1 = 2).x"


def test_a_satisfied_version_floor_ignores_trailing_zero_components() -> None:
    statement = returning(RequiringExpression("test.floor", (5, 26, 0))).build()

    assert RENDERER.render(statement).cypher == "RETURN 1"


def test_an_unmet_version_floor_names_the_capability() -> None:
    statement = returning(RequiringExpression("test.floor", (5, 27))).build()

    with pytest.raises(UnsupportedFeatureError, match=r"test\.floor"):
        RENDERER.render(statement)


def test_an_unsupported_language_pin_names_the_capability() -> None:
    statement = returning(RequiringExpression("test.language", (5, 26), "CYPHER 25")).build()

    with pytest.raises(UnsupportedFeatureError, match=r"test\.language"):
        RENDERER.render(statement)


def test_conflicting_language_pins_name_both_capabilities() -> None:
    statement = returning(
        RequiringExpression("test.cypher5", (5, 26), "CYPHER 5"),
        RequiringExpression("test.cypher25", (5, 26), "CYPHER 25"),
    ).build()

    with pytest.raises(UnsupportedFeatureError, match=r"test\.cypher5.*test\.cypher25"):
        Renderer.get(Configuration(server_version="2026.10")).render(statement)


def test_compatible_language_pins_emit_one_prefix() -> None:
    statement = returning(
        RequiringExpression("test.first", (5, 26), "CYPHER 5"),
        RequiringExpression("test.second", (5, 26), "CYPHER 5"),
    ).build()

    assert RENDERER.render(statement).cypher == "CYPHER 5 RETURN 1, 1"


def test_a_cypher_25_pin_uses_its_release_floor() -> None:
    statement = returning(RequiringExpression("test.cypher25", (5, 26), "CYPHER 25")).build()

    assert Renderer.get(Configuration(server_version="2026.10")).render(statement).cypher == "CYPHER 25 RETURN 1"


def test_build_metadata_is_snapshotted_at_finalisation() -> None:
    captured = ServiceCapturingExpression()
    statement = returning(captured).build()

    captured.state.require("late.feature", (5, 26), "CYPHER 5")
    captured.state.parameters.record("late", param("late", 1).binding)

    rendered = RENDERER.render(statement)

    assert rendered.cypher == "RETURN 1"
    assert rendered.parameters == {}
    assert rendered.unbound_parameters == frozenset()


def test_parameter_containers_are_fresh_per_render() -> None:
    statement = returning(param("values", [1])).build()

    first = RENDERER.render(statement).parameters
    second = RENDERER.render(statement).parameters

    assert first == second == {"values": [1]}
    assert first is not second
    first["values"].append(2)
    assert RENDERER.render(statement).parameters == {"values": [1]}


def test_the_shared_projection_body_is_not_syntax() -> None:
    with pytest.raises(DslError, match="shared projection body"):
        ProjectionClause((lit(1),))


def test_builder_and_factories_share_one_shape() -> None:
    person = node("Person", name="p")

    built_directly = Builder().match(person).returning("p")
    built_factory = match(person).returning("p")
    started_with_projection = with_(lit(1).alias("uid")).returning("uid")

    assert RENDERER.render(built_directly).cypher == "MATCH (p:Person) RETURN p"
    assert RENDERER.render(built_factory).cypher == "MATCH (p:Person) RETURN p"
    assert RENDERER.render(started_with_projection).cypher == "WITH 1 AS uid RETURN uid"
