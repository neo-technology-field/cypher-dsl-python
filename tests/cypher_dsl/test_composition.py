"""End-to-end tests for paths, nested queries and statement composition."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from cypher_dsl import (
    Builder,
    Configuration,
    ConflictingParameterError,
    DslError,
    Expression,
    PathSelector,
    Quantifier,
    RelationshipDirection,
    Renderer,
    Statement,
    UnionStatement,
    UnsupportedFeatureError,
    all_paths,
    all_shortest,
    any_paths,
    asterisk,
    call,
    collect_subquery,
    count_subquery,
    create,
    exists,
    list_,
    list_comprehension,
    lit,
    match,
    name,
    node,
    optional_call,
    param,
    path_pattern,
    path_phrase,
    relationship_pattern,
    returning,
    shortest,
    union,
    unwind,
    with_,
)
from cypher_dsl.fragment import CypherWriter
from cypher_dsl.scope import Scope
from cypher_dsl.statements.composition import build_body

RENDERER = Renderer.get(Configuration(server_version="5.26"))

PERSON = node("Person", name="p")
DOG = node("Dog", name="d")
CAT = node("Cat", name="c")


class _LabelledCount(int):
    """An integer whose display text is not its Cypher literal form."""

    def __str__(self) -> str:
        return f"{int(self)} paths"

    def __format__(self, format_spec: str) -> str:
        return str(int(self)) if not format_spec else super().__format__(format_spec)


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


class RequiringExpression(Expression):
    """State one capability requirement during its build."""

    def __init__(self, capability: str, minimum_version: tuple[int, ...]) -> None:
        self.capability = capability
        self.minimum_version = minimum_version

    def build_cypher(self, scope, writer):
        writer.state.require(self.capability, self.minimum_version)
        writer.text("1")
        return scope


def test_a_relationship_chain_renders_every_direction_and_detail() -> None:
    colleague = node("Person", name="c")
    outgoing = PERSON.relationship_to(colleague, "KNOWS", name="r", properties={"since": 1999})
    incoming = PERSON.relationship_from(colleague, "KNOWS")
    undirected = PERSON.relationship_with(colleague)

    assert RENDERER.render(match(outgoing).returning("p")).cypher == (
        "MATCH (p:Person)-[r:KNOWS {since: 1999}]->(c:Person) RETURN p"
    )
    assert RENDERER.render(match(incoming).returning("p")).cypher == ("MATCH (p:Person)<-[:KNOWS]-(c:Person) RETURN p")
    assert RENDERER.render(match(undirected).returning("p")).cypher == ("MATCH (p:Person)--(c:Person) RETURN p")


def test_relationship_pattern_builds_a_single_relationship_between_nodes() -> None:
    chain = relationship_pattern(PERSON, DOG, RelationshipDirection.OUTGOING, "HAS_DOG", name="r")

    assert RENDERER.render(match(chain).returning("p")).cypher == ("MATCH (p:Person)-[r:HAS_DOG]->(d:Dog) RETURN p")


def test_a_named_chain_is_usable_as_an_expression() -> None:
    chain = PERSON.relationship_to(node("Person", name="c"), "KNOWS", name="r")

    assert RENDERER.render(match(chain).returning(chain["since"])).cypher == (
        "MATCH (p:Person)-[r:KNOWS]->(c:Person) RETURN r.since"
    )


def test_a_path_binding_survives_with_and_a_named_call_import() -> None:
    route = path_phrase(PERSON.relationship_to(node("Movie"), "ACTED_IN"), variable=name("route"))
    body = returning(name("route").alias("seen"))
    statement = match(route).with_("route").call(body, imports=("route",)).returning("route", "seen")

    assert RENDERER.render(statement).cypher == (
        "MATCH route = (p:Person)-[:ACTED_IN]->(:Movie) "
        "WITH route CALL (route) { RETURN route AS seen } "
        "RETURN route, seen"
    )

    with pytest.raises(DslError, match="not bound"):
        match(route).with_("route").call(body).returning("route").build()


def test_a_path_name_and_selector_render_before_the_segments() -> None:
    chain = PERSON.relationship_to(node("Person"), "KNOWS")
    named = path_phrase(chain, variable=name("route"), selector=shortest(2))
    every = path_phrase(chain, variable=name("route"), selector=all_shortest())
    some = path_phrase(chain, selector=any_paths(3))
    all_ = path_phrase(chain, selector=all_paths())

    assert RENDERER.render(match(named).returning("route")).cypher == (
        "MATCH route = SHORTEST 2 (p:Person)-[:KNOWS]->(:Person) RETURN route"
    )
    assert RENDERER.render(match(every).returning("route")).cypher == (
        "MATCH route = ALL SHORTEST (p:Person)-[:KNOWS]->(:Person) RETURN route"
    )
    assert RENDERER.render(match(some).returning("p")).cypher == ("MATCH ANY 3 (p:Person)-[:KNOWS]->(:Person) RETURN p")
    assert RENDERER.render(match(all_).returning("p")).cypher == ("MATCH ALL (p:Person)-[:KNOWS]->(:Person) RETURN p")


@pytest.mark.parametrize(
    ("selector", "written"),
    [
        (lambda: shortest(param("k")), "SHORTEST $k"),
        (lambda: shortest(param("k"), groups=True), "SHORTEST $k GROUPS"),
        (lambda: any_paths(param("k")), "ANY $k"),
    ],
)
def test_a_path_selector_takes_a_parameter_as_its_count(selector: Callable[[], PathSelector], written: str) -> None:
    chain = PERSON.relationship_to(node("Person"), "KNOWS")
    phrase = path_phrase(chain, variable=name("route"), selector=selector())

    rendered = Renderer.get(Configuration(server_version="2025.06")).render(match(phrase).returning("route"))

    assert rendered.cypher == (f"CYPHER 25 MATCH route = {written} (p:Person)-[:KNOWS]->(:Person) RETURN route")
    assert rendered.parameters == {}
    assert rendered.unbound_parameters == frozenset({"k"})


def test_a_bound_parameter_count_passes_its_value_through() -> None:
    chain = PERSON.relationship_to(node("Person"), "KNOWS")
    phrase = path_phrase(chain, variable=name("route"), selector=any_paths(param("k", 0)))

    rendered = Renderer.get(Configuration(server_version="2025.06")).render(match(phrase).returning("route"))

    assert rendered.cypher == "CYPHER 25 MATCH route = ANY $k (p:Person)-[:KNOWS]->(:Person) RETURN route"
    assert rendered.parameters == {"k": 0}
    assert rendered.unbound_parameters == frozenset()


def test_a_compiled_query_refuses_conflicting_bindings_across_a_selector_and_a_filter() -> None:
    chain = PERSON.relationship_to(node("Person"), "KNOWS")
    phrase = path_phrase(chain, variable=name("route"), selector=shortest(param("k", 2)))
    statement = match(phrase).where(PERSON["age"] > param("k", 3)).returning("route")

    with pytest.raises(ConflictingParameterError, match=r"Conflicting bindings for \$k"):
        statement.build()


@pytest.mark.parametrize(
    ("parameter_name", "always_escape", "expected"),
    [
        ("k", False, "CYPHER 25 MATCH route = ANY $k (p:Person)-[:KNOWS]->(:Person) RETURN route"),
        (
            "k",
            True,
            "CYPHER 25 MATCH `route` = ANY $`k` (`p`:`Person`)-[:`KNOWS`]->(:`Person`) RETURN `route`",
        ),
        (
            "path count",
            False,
            "CYPHER 25 MATCH route = ANY $`path count` (p:Person)-[:KNOWS]->(:Person) RETURN route",
        ),
    ],
)
def test_a_parameterised_selector_escapes_its_name(parameter_name: str, always_escape: bool, expected: str) -> None:
    chain = PERSON.relationship_to(node("Person"), "KNOWS")
    phrase = path_phrase(chain, variable=name("route"), selector=any_paths(param(parameter_name)))
    configuration = Configuration(server_version="2025.06", always_escape_names=always_escape)

    assert Renderer.get(configuration).render(match(phrase).returning("route")).cypher == expected


def test_an_unbound_selector_parameter_is_resolved_by_a_bound_occurrence_with_an_escaped_name() -> None:
    chain = PERSON.relationship_to(node("Person"), "KNOWS")
    selector = shortest(param("path count"))
    phrase = path_phrase(chain, variable=name("route"), selector=selector)
    statement = match(phrase).where(PERSON["age"] > param("path count", 3)).returning("route")

    rendered = Renderer.get(Configuration(server_version="2025.06")).render(statement)

    assert rendered.cypher == (
        "CYPHER 25 MATCH route = SHORTEST $`path count` (p:Person)-[:KNOWS]->(:Person) "
        "WHERE p.age > $`path count` RETURN route"
    )
    assert rendered.parameters == {"path count": 3}
    assert rendered.unbound_parameters == frozenset()
    assert selector.source_text() == "SHORTEST $`path count`"


@pytest.mark.parametrize(
    ("selector", "written"),
    [
        (lambda: shortest(param("k")), "SHORTEST $k"),
        (lambda: shortest(param("k"), groups=True), "SHORTEST $k GROUPS"),
        (lambda: any_paths(param("k")), "ANY $k"),
    ],
)
def test_a_parameterised_selector_reports_the_parameter_as_its_child(
    selector: Callable[[], PathSelector], written: str
) -> None:
    value = selector()

    assert value.children == (value.count,)
    assert value.source_text() == written


def test_a_literal_selector_has_no_children() -> None:
    assert shortest(2).children == ()


def test_a_literal_selector_formats_its_integer_value_not_its_display_text() -> None:
    chain = PERSON.relationship_to(node("Person"), "KNOWS")
    phrase = path_phrase(chain, variable=name("route"), selector=shortest(_LabelledCount(2)))

    assert RENDERER.render(match(phrase).returning("route")).cypher == (
        "MATCH route = SHORTEST 2 (p:Person)-[:KNOWS]->(:Person) RETURN route"
    )


def test_a_quantified_relationship_name_is_a_list_in_the_projection() -> None:
    chain = PERSON.relationship_to(node("Person", name="c"), "KNOWS", name="k", quantifier=Quantifier.one_or_more())

    assert RENDERER.render(match(chain).returning("p", "k")).cypher == (
        "MATCH (p:Person)-[k:KNOWS]->+(c:Person) RETURN p, k"
    )


def test_a_quantified_path_pattern_filter_sees_single_nodes() -> None:
    source = node("Station", name="s")
    target = node("Station", name="t")
    route = source.relationship_to(target, "LINK").quantified(
        Quantifier.one_or_more(), where=source["departs"] < target["departs"]
    )

    assert RENDERER.render(match(route).returning("s", "t")).cypher == (
        "MATCH ((s:Station)-[:LINK]->(t:Station) WHERE s.departs < t.departs)+ RETURN s, t"
    )


def test_a_path_phrase_joins_simple_and_quantified_segments() -> None:
    source = node("Station", name="s")
    target = node("Station", name="t")
    route = source.relationship_to(target, "LINK").quantified(Quantifier.between(1, 3))
    phrase = path_phrase(node("Station", name="x"), route, node("Station", name="z"))

    assert RENDERER.render(match(phrase).returning("x", "z")).cypher == (
        "MATCH (x:Station) ((s:Station)-[:LINK]->(t:Station)){1,3} (z:Station) RETURN x, z"
    )


def test_a_masked_quantified_name_is_rejected_by_its_filter() -> None:
    source = node("Station", name="s")
    target = node("Station", name="t")
    route = source.relationship_to(target, "LINK").quantified(Quantifier.one_or_more())
    uses_singleton = path_pattern(node("Station", name="s").relationship_to(node("Station"), "HOP"))

    distinct = match(route).with_(lit(1).alias("one")).distinct().where(uses_singleton).returning("one")
    with pytest.raises(DslError, match="masked"):
        distinct.build()


def test_quantifiers_keep_the_spelling_their_factory_chose() -> None:
    def rendered(quantifier: Quantifier) -> str:
        chain = PERSON.relationship_to(node("Person"), "KNOWS", quantifier=quantifier)
        return RENDERER.render(match(chain).returning("p")).cypher

    assert rendered(Quantifier.exactly(2)) == "MATCH (p:Person)-[:KNOWS]->{2}(:Person) RETURN p"
    assert rendered(Quantifier.between(2, 2)) == "MATCH (p:Person)-[:KNOWS]->{2,2}(:Person) RETURN p"
    assert rendered(Quantifier.at_most(4)) == "MATCH (p:Person)-[:KNOWS]->{,4}(:Person) RETURN p"
    assert rendered(Quantifier.at_least(2)) == "MATCH (p:Person)-[:KNOWS]->{2,}(:Person) RETURN p"
    assert rendered(Quantifier.zero_or_more()) == "MATCH (p:Person)-[:KNOWS]->*(:Person) RETURN p"
    assert rendered(Quantifier.one_or_more()) == "MATCH (p:Person)-[:KNOWS]->+(:Person) RETURN p"


def test_a_direct_quantifier_renders_the_canonical_range() -> None:
    chain = PERSON.relationship_to(node("Person"), "KNOWS", quantifier=Quantifier(1, 3))
    assert RENDERER.render(match(chain).returning("p")).cypher == "MATCH (p:Person)-[:KNOWS]->{1,3}(:Person) RETURN p"


def test_a_path_pattern_expression_checks_the_names_it_reads() -> None:
    chain = PERSON.relationship_to(node("Person"), "KNOWS")
    statement = match(PERSON).where(path_pattern(chain)).returning("p")

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) WHERE (p:Person)-[:KNOWS]->(:Person) RETURN p")

    with pytest.raises(DslError, match="not bound"):
        (
            match(PERSON)
            .where(path_pattern(node("Person", name="ghost").relationship_to(node("Person"))))
            .returning("p")
            .build()
        )

    assert RENDERER.render(match(PERSON).where(path_pattern(PERSON)).returning("p")).cypher == (
        "MATCH (p:Person) WHERE (p:Person) RETURN p"
    )


def test_a_builder_body_is_not_built_at_attachment_and_is_visited_once_per_walk() -> None:
    counted = CountingExpression()
    body = match(DOG).returning(counted.alias("one"))
    expression = exists(body)

    assert counted.visits == 0

    statement = match(PERSON).where(expression).returning("p").build()
    assert counted.visits == 1

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) WHERE EXISTS { MATCH (d:Dog) RETURN 1 AS one } RETURN p"
    )
    assert counted.visits == 2


def test_each_attached_nested_occurrence_is_visited_once_per_walk() -> None:
    counted = CountingExpression()
    body = match(DOG).returning(counted.alias("one"))
    statement = match(PERSON).where(exists(body)).where(exists(body)).returning("p").build()

    assert counted.visits == 2
    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) "
        "WHERE EXISTS { MATCH (d:Dog) RETURN 1 AS one } "
        "AND EXISTS { MATCH (d:Dog) RETURN 1 AS one } "
        "RETURN p"
    )
    assert counted.visits == 4


def test_an_exists_body_reads_the_enclosing_scope() -> None:
    body = match(DOG).where(DOG["city"] == PERSON["city"]).returning("d")
    statement = match(PERSON).where(exists(body)).returning("p")

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) WHERE EXISTS { MATCH (d:Dog) WHERE d.city = p.city RETURN d } RETURN p"
    )

    bare = exists(node(name="p").relationship_to(node("Dog"), "HAS_DOG"))
    assert RENDERER.render(match(PERSON).where(bare).returning("p")).cypher == (
        "MATCH (p:Person) WHERE EXISTS { MATCH (p)-[:HAS_DOG]->(:Dog) } RETURN p"
    )


def test_an_overflowing_exists_body_indents_its_clauses_one_level() -> None:
    body = (
        match(node(name="p").relationship_to(DOG, "HAS_DOG"))
        .where(DOG["kennel_name"] == param("dog_kennel_name"))
        .where(DOG["breed"] == param("breed"))
        .where(DOG["microchip"] == param("microchip"))
    )
    statement = match(PERSON).where(exists(body)).returning(PERSON["name"])
    renderer = Renderer.get(Configuration(server_version="5.26", pretty_print=True))

    assert renderer.render(statement).cypher == (
        "MATCH (p:Person)\n"
        "  WHERE EXISTS {\n"
        "    MATCH (p)-[:HAS_DOG]->(d:Dog)\n"
        "      WHERE d.kennel_name = $dog_kennel_name AND d.breed = $breed AND d.microchip = $microchip\n"
        "  }\n"
        "RETURN p.`name`"
    )


def test_two_optional_exists_filters_with_the_same_local_name_stay_independent() -> None:
    first = exists(match(node("Place", name="place", properties={"city": param("first", "Paris")})))
    second = exists(match(node("Place", name="place", properties={"city": param("second", "Rome")})))
    statement = match(PERSON).where(first).where(second).returning("p")

    rendered = RENDERER.render(statement)
    assert rendered.cypher == (
        "MATCH (p:Person) "
        "WHERE EXISTS { MATCH (place:Place {city: $first}) } "
        "AND EXISTS { MATCH (place:Place {city: $second}) } "
        "RETURN p"
    )
    assert rendered.parameters == {"first": "Paris", "second": "Rome"}

    with pytest.raises(DslError, match="not bound"):
        match(PERSON).where(first).where(second).returning("place").build()


def test_optional_filters_keep_the_base_or_and_ignore_an_omitted_filter() -> None:
    base = (PERSON["rating"] > param("min", 3)) | (PERSON["rank"] < param("top", 10))
    first = exists(match(node("Place", name="place", properties={"city": param("place1", "Paris")})))
    second = exists(match(node("Place", name="place", properties={"city": param("place2", "Rome")})))
    omitted = PERSON["note"] == param("note", "ignored")
    include_note = False

    builder = match(PERSON).where(base)
    for optional_filter in (first, omitted if include_note else None, second):
        if optional_filter is not None:
            builder = builder.where(optional_filter)
    statement = builder.returning("p")

    rendered = RENDERER.render(statement)
    assert rendered.cypher == (
        "MATCH (p:Person) "
        "WHERE (p.rating > $min OR p.rank < $top) "
        "AND EXISTS { MATCH (place:Place {city: $place1}) } "
        "AND EXISTS { MATCH (place:Place {city: $place2}) } "
        "RETURN p"
    )
    assert rendered.parameters == {"min": 3, "top": 10, "place1": "Paris", "place2": "Rome"}
    assert "note" not in rendered.parameters


def test_a_finalised_body_contributes_its_syntax_to_the_attached_occurrence() -> None:
    body = match(DOG).where(DOG["city"] == param("city", "Rex")).returning(name("d").alias("dog")).build()
    statement = match(PERSON).where(exists(body)).returning("p")

    rendered = RENDERER.render(statement)
    assert rendered.cypher == (
        "MATCH (p:Person) WHERE EXISTS { MATCH (d:Dog) WHERE d.city = $city RETURN d AS dog } RETURN p"
    )
    assert rendered.parameters == {"city": "Rex"}


def test_a_call_body_is_isolated_and_imports_named_variable_or_all() -> None:
    reading = match(DOG).where(DOG["city"] == PERSON["city"]).returning("d")

    with pytest.raises(DslError, match="not bound"):
        match(PERSON).call(reading).returning("p").build()

    named = match(PERSON).call(reading, imports=("p",)).returning("p")
    imported_all = match(PERSON).call(reading, import_all=True).returning("p")

    assert RENDERER.render(named).cypher == (
        "MATCH (p:Person) CALL (p) { MATCH (d:Dog) WHERE d.city = p.city RETURN d } RETURN p"
    )
    assert RENDERER.render(imported_all).cypher == (
        "MATCH (p:Person) CALL (*) { MATCH (d:Dog) WHERE d.city = p.city RETURN d } RETURN p"
    )


def test_call_exports_only_the_names_its_body_projects() -> None:
    exported = match(DOG).returning(name("d").alias("dog"))

    assert RENDERER.render(match(PERSON).call(exported, imports=("p",)).returning("dog")).cypher == (
        "MATCH (p:Person) CALL (p) { MATCH (d:Dog) RETURN d AS dog } RETURN dog"
    )

    with pytest.raises(DslError, match="not bound"):
        match(PERSON).call(exported, imports=("p",)).returning("d").build()


def test_optional_call_renders_the_modifier() -> None:
    body = match(DOG).returning(name("d").alias("dog"))
    statement = match(PERSON).optional_call(body, imports=("p",)).returning("dog")

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) OPTIONAL CALL (p) { MATCH (d:Dog) RETURN d AS dog } RETURN dog"
    )

    started = optional_call(match(DOG).returning(name("d").alias("dog"))).returning("dog")
    assert RENDERER.render(started).cypher == ("OPTIONAL CALL () { MATCH (d:Dog) RETURN d AS dog } RETURN dog")


def test_a_call_body_union_exports_the_agreed_column_name() -> None:
    body = union(
        match(DOG).returning(name("d").alias("pet")),
        match(CAT).returning(name("c").alias("pet")),
    )
    statement = match(PERSON).call(body, imports=("p",)).returning("pet")

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) CALL (p) { MATCH (d:Dog) RETURN d AS pet UNION MATCH (c:Cat) RETURN c AS pet } RETURN pet"
    )


def test_union_branches_are_lexically_independent() -> None:
    left = match(node("Person", name="p")).returning("p")
    right = match(node("Movie", name="p")).returning("p")

    assert RENDERER.render(union(left, right)).cypher == ("MATCH (p:Person) RETURN p UNION MATCH (p:Movie) RETURN p")

    reading = match(node("Movie", name="m")).where(name("p")["title"] == "The Matrix").returning(name("m").alias("p"))
    with pytest.raises(DslError, match="not bound"):
        RENDERER.render(union(left, reading))


def test_union_all_and_branch_shape() -> None:
    left = match(node("Person", name="p")).returning("p")
    right = match(node("Movie", name="m")).returning(name("m").alias("p"))

    assert RENDERER.render(union(left, right, all=True)).cypher == (
        "MATCH (p:Person) RETURN p UNION ALL MATCH (m:Movie) RETURN m AS p"
    )

    with pytest.raises(DslError, match="mix"):
        union(match(DOG), match(CAT).returning("c"))

    with pytest.raises(DslError, match="standalone UNION"):
        RENDERER.render(union(match(DOG), match(CAT)))


def test_a_union_agrees_on_explicit_names_not_column_position() -> None:
    root = union(
        returning(lit(1).alias("x"), lit(2).alias("y")),
        returning(lit(3).alias("y"), lit(4).alias("x")),
        all=True,
    )
    assert RENDERER.render(root).cypher == "RETURN 1 AS x, 2 AS y UNION ALL RETURN 3 AS y, 4 AS x"

    body = union(
        match(DOG).returning(name("d").alias("x"), name("d")["city"].alias("y")),
        match(CAT).returning(name("c")["city"].alias("y"), name("c").alias("x")),
        all=True,
    )
    statement = match(PERSON).call(body, imports=("p",)).returning("x", "y")
    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) CALL (p) { "
        "MATCH (d:Dog) RETURN d AS x, d.city AS y "
        "UNION ALL MATCH (c:Cat) RETURN c.city AS y, c AS x "
        "} RETURN x, y"
    )


def test_a_union_agrees_on_partially_named_columns_in_both_orders() -> None:
    implicit_first = union(
        match(DOG).returning(name("d")["city"]),
        match(CAT).returning(name("c")["city"].alias("d.city")),
    )
    assert RENDERER.render(implicit_first).cypher == (
        "MATCH (d:Dog) RETURN d.city UNION MATCH (c:Cat) RETURN c.city AS `d.city`"
    )

    explicit_first = union(
        match(CAT).returning(name("c")["city"].alias("d.city")),
        match(DOG).returning(name("d")["city"]),
    )
    assert RENDERER.render(explicit_first).cypher == (
        "MATCH (c:Cat) RETURN c.city AS `d.city` UNION MATCH (d:Dog) RETURN d.city"
    )


def test_a_terminal_return_may_read_a_fixed_name() -> None:
    direct = match(DOG).returning(name("p"))
    assert RENDERER.render(match(PERSON).where(exists(direct)).returning("p")).cypher == (
        "MATCH (p:Person) WHERE EXISTS { MATCH (d:Dog) RETURN p } RETURN p"
    )


def test_union_bodies_compose_in_exists_count_and_collect() -> None:
    dogs = match(node(name="p").relationship_to(node("Dog"), "HAS_DOG"))
    cats = match(node(name="p").relationship_to(node("Cat"), "HAS_CAT"))
    open_body = union(dogs, cats)
    count_body = union(dogs, cats, all=True)
    returning_body = union(
        match(DOG).returning(name("d")),
        match(CAT).returning(name("c").alias("d")),
    )

    exists_statement = match(PERSON).where(exists(open_body)).returning("p")
    count_statement = match(PERSON).where(count_subquery(count_body) > 1).returning("p")
    collect_statement = match(PERSON).returning(collect_subquery(returning_body).alias("pets"))

    assert RENDERER.render(exists_statement).cypher == (
        "MATCH (p:Person) WHERE EXISTS { MATCH (p)-[:HAS_DOG]->(:Dog) UNION MATCH (p)-[:HAS_CAT]->(:Cat) } RETURN p"
    )
    assert RENDERER.render(count_statement).cypher == (
        "MATCH (p:Person) WHERE COUNT { "
        "MATCH (p)-[:HAS_DOG]->(:Dog) UNION ALL MATCH (p)-[:HAS_CAT]->(:Cat) "
        "} > 1 RETURN p"
    )
    assert RENDERER.render(collect_statement).cypher == (
        "MATCH (p:Person) RETURN COLLECT { MATCH (d:Dog) RETURN d UNION MATCH (c:Cat) RETURN c AS d } AS pets"
    )

    with pytest.raises(DslError, match="UNION ALL"):
        count_subquery(open_body)


def test_count_and_collect_body_shapes() -> None:
    counted = match(PERSON.relationship_to(node("Dog"), "HAS_DOG"))
    collected = match(DOG).returning(name("d"))

    assert RENDERER.render(returning(count_subquery(counted).alias("dogs"))).cypher == (
        "RETURN COUNT { MATCH (p:Person)-[:HAS_DOG]->(:Dog) } AS dogs"
    )
    assert RENDERER.render(returning(collect_subquery(collected).alias("pets"))).cypher == (
        "RETURN COLLECT { MATCH (d:Dog) RETURN d } AS pets"
    )

    with pytest.raises(DslError, match="ends in RETURN"):
        collect_subquery(counted)
    with pytest.raises(DslError, match="exactly one column"):
        collect_subquery(match(DOG).returning("d", "d.city"))


def test_nested_body_parameters_are_collected_once_per_occurrence() -> None:
    dogs = match(DOG).where(DOG["city"] == param("dog", "Rex"))
    cats = match(CAT).where(CAT["city"] == param("cat"))
    statement = match(PERSON).where(exists(dogs)).where(exists(cats)).returning("p")

    rendered = RENDERER.render(statement)
    assert rendered.parameters == {"dog": "Rex"}
    assert rendered.unbound_parameters == frozenset({"cat"})


def test_requirements_from_a_nested_body_are_checked_by_the_renderer() -> None:
    body = returning(RequiringExpression("test.nested", (5, 27)).alias("value"))
    statement = match(PERSON).where(exists(body)).returning("p").build()

    with pytest.raises(UnsupportedFeatureError, match=r"test\.nested"):
        RENDERER.render(statement)


def test_a_subquery_body_must_be_query_syntax() -> None:
    with pytest.raises(DslError, match="EXISTS accepts"):
        exists("MATCH (n)")
    with pytest.raises(DslError, match="at least one clause"):
        exists(Builder())


def test_a_call_import_survives_an_inner_with() -> None:
    body = (
        match(DOG).where(DOG["city"] == PERSON["city"]).with_(lit(1).alias("one")).returning(name("p").alias("person"))
    )
    statement = match(PERSON).call(body, imports=("p",)).returning("person")

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) CALL (p) { "
        "MATCH (d:Dog) WHERE d.city = p.city WITH 1 AS one RETURN p AS person "
        "} RETURN person"
    )


def test_a_fixed_binding_passes_through_with_unchanged() -> None:
    body = match(DOG).with_(name("p")).with_(name("p").alias("p")).returning(name("p").alias("person"))
    statement = match(PERSON).call(body, imports=("p",)).returning("person")

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) CALL (p) { MATCH (d:Dog) WITH p WITH p AS p RETURN p AS person } RETURN person"
    )


def test_expression_correlations_survive_an_inner_with() -> None:
    correlated = (
        match(DOG)
        .with_(lit(1).alias("one"))
        .match(node("Cat", name="c"))
        .where(name("c")["city"] == PERSON["city"])
        .returning(name("c").alias("seen"))
    )
    route = "MATCH (d:Dog) WITH 1 AS one MATCH (c:Cat) WHERE c.city = p.city RETURN c AS seen"

    exists_statement = match(PERSON).where(exists(correlated)).returning("p")
    count_statement = match(PERSON).where(count_subquery(correlated) > 1).returning("p")
    collect_statement = match(PERSON).returning(collect_subquery(correlated).alias("pets"))

    assert RENDERER.render(exists_statement).cypher == (f"MATCH (p:Person) WHERE EXISTS {{ {route} }} RETURN p")
    assert RENDERER.render(count_statement).cypher == (f"MATCH (p:Person) WHERE COUNT {{ {route} }} > 1 RETURN p")
    assert RENDERER.render(collect_statement).cypher == (f"MATCH (p:Person) RETURN COLLECT {{ {route} }} AS pets")

    projected = match(DOG).with_(lit(1).alias("one")).returning(name("p").alias("person"))
    assert RENDERER.render(match(PERSON).where(exists(projected)).returning("p")).cypher == (
        "MATCH (p:Person) WHERE EXISTS { MATCH (d:Dog) WITH 1 AS one RETURN p AS person } RETURN p"
    )


def test_a_masked_name_is_not_imported_into_a_nested_body() -> None:
    dropped = match(PERSON).with_(lit(1).alias("only")).distinct()
    body = returning(name("p"))

    with pytest.raises(DslError, match="not bound"):
        dropped.call(body, import_all=True).returning("only").build()
    with pytest.raises(DslError, match="not bound"):
        dropped.call(body, imports=("p",)).returning("only").build()

    correlated = match(PERSON, node("Person", name="x"))
    filter_with_body = (
        correlated.with_(lit(1).alias("only")).distinct().where(exists(returning(name("x")))).returning("only")
    )
    with pytest.raises(DslError, match="masked"):
        filter_with_body.build()


def test_a_quantified_path_predicate_is_a_singleton_inside() -> None:
    source = node("Station", name="s")
    target = node("Station", name="t")
    predicate = path_pattern(source.relationship_to(node("Station"), "HOP"))
    route = source.relationship_to(target, "LINK").quantified(Quantifier.one_or_more(), where=predicate)

    assert RENDERER.render(match(route).returning("s", "t")).cypher == (
        "MATCH ((s:Station)-[:LINK]->(t:Station) WHERE (s:Station)-[:HOP]->(:Station))+ RETURN s, t"
    )


def test_a_wildcard_projects_only_the_local_query_part() -> None:
    """An import retained for reads is not a wildcard column after a WITH omits it."""
    body = with_((name("p") + 1).alias("item")).returning(asterisk())
    statement = with_(lit(1).alias("p")).call(body, imports=("p",)).returning(name("p"), name("item"))

    assert RENDERER.render(statement).cypher == ("WITH 1 AS p CALL (p) { WITH p + 1 AS item RETURN * } RETURN p, item")


def test_an_unused_import_is_not_a_wildcard_column() -> None:
    """A wildcard does not turn an import the body never uses into an export."""
    body = unwind([1], name("item")).returning(asterisk())
    statement = with_(lit(1).alias("p")).call(body, imports=("p",)).returning(name("item"))

    assert RENDERER.render(statement).cypher == "WITH 1 AS p CALL (p) { UNWIND [1] AS item RETURN * } RETURN item"


def test_a_direct_read_of_an_omitted_import_is_local_to_the_body() -> None:
    """Reading an omitted import in a clause brings it into the current query part."""
    body = with_((name("p") + 1).alias("item")).unwind(list_(name("p")), name("x")).returning(asterisk())
    statement = with_(lit(1).alias("p")).call(body, imports=("p",)).returning(name("x"))

    assert RENDERER.render(statement).cypher == (
        "WITH 1 AS p CALL (p) { WITH p + 1 AS item UNWIND [p] AS x RETURN * } RETURN x"
    )


def test_a_later_projection_omits_the_read_name_again() -> None:
    """A WITH after the read drops it again, so the wildcard no longer projects it."""
    body = (
        with_((name("p") + 1).alias("item")).unwind(list_(name("p")), name("x")).with_(name("x")).returning(asterisk())
    )
    statement = with_(lit(1).alias("p")).call(body, imports=("p",)).returning(name("x"))

    assert RENDERER.render(statement).cypher == (
        "WITH 1 AS p CALL (p) { WITH p + 1 AS item UNWIND [p] AS x WITH x RETURN * } RETURN x"
    )


def test_a_contained_read_does_not_become_a_wildcard_column() -> None:
    """A WITH filter, an expression subquery and a comprehension body are not local contributions."""
    filtered = with_((name("p") + 1).alias("item")).where(name("p") > 0).returning(asterisk())
    asserted = with_((name("p") + 1).alias("item")).returning(asterisk(), exists(returning(name("p"))).alias("seen"))
    comprehended = with_((name("p") + 1).alias("item")).returning(
        asterisk(), list_comprehension(name("x"), [1], where=name("p") > 0).alias("ys")
    )
    nested = (
        with_((name("p") + 1).alias("item"))
        .call(create(node("X", properties={"uid": name("p")})), imports=("p",))
        .returning(asterisk())
    )

    for body, suffix in (
        (filtered, "WITH p + 1 AS item WHERE p > 0 RETURN *"),
        (asserted, "WITH p + 1 AS item RETURN *, EXISTS { RETURN p } AS seen"),
        (comprehended, "WITH p + 1 AS item RETURN *, [x IN [1] WHERE p > 0] AS ys"),
        (nested, "WITH p + 1 AS item CALL (p) { CREATE (:X {uid: p}) } RETURN *"),
    ):
        statement = with_(lit(1).alias("p")).call(body, imports=("p",)).returning(name("item"))
        assert RENDERER.render(statement).cypher == f"WITH 1 AS p CALL (p) {{ {suffix} }} RETURN item"


def test_a_comprehension_source_read_is_local_to_the_body() -> None:
    """A comprehension source read is in the clause itself, so it contributes a wildcard column."""
    body = with_((name("p") + 1).alias("item")).returning(
        asterisk(), list_comprehension(name("x"), list_(name("p")), result=name("x")).alias("ys")
    )
    statement = with_(lit(1).alias("p")).call(body, imports=("p",)).returning(name("item"))

    assert RENDERER.render(statement).cypher == (
        "WITH 1 AS p CALL (p) { WITH p + 1 AS item RETURN *, [x IN [p] | x] AS ys } RETURN item"
    )


def test_return_item_reads_count_but_projection_modifiers_do_not() -> None:
    """A read beside a wildcard contributes the name; a read in ORDER BY does not."""
    item_read = with_((name("p") + 1).alias("item")).returning(asterisk(), (name("p") + 1).alias("x"))
    modifier_read = with_((name("p") + 1).alias("item")).returning(asterisk()).order_by(name("p"))

    item_statement = with_(lit(1).alias("p")).call(item_read, imports=("p",)).returning(name("item"))
    assert RENDERER.render(item_statement).cypher == (
        "WITH 1 AS p CALL (p) { WITH p + 1 AS item RETURN *, p + 1 AS x } RETURN item"
    )

    statement = with_(lit(1).alias("p")).call(modifier_read, imports=("p",)).returning(name("item"))
    assert RENDERER.render(statement).cypher == (
        "WITH 1 AS p CALL (p) { WITH p + 1 AS item RETURN * ORDER BY p } RETURN item"
    )


def test_a_quantified_predicate_read_does_not_become_a_wildcard_column() -> None:
    """A quantified path and its predicate are a lexical child, so their reads stay inside it."""
    route = (
        node("Station", name="s")
        .relationship_to(node("Station", name="t"), "LINK")
        .quantified(Quantifier.one_or_more(), where=name("p") > 0)
    )
    body = with_(lit(1).alias("one")).match(route).returning(asterisk())
    statement = with_(lit(1).alias("p")).call(body, imports=("p",)).returning(name("s"))

    assert RENDERER.render(statement).cypher == (
        "WITH 1 AS p CALL (p) { WITH 1 AS one MATCH ((s:Station)-[:LINK]->(t:Station) WHERE p > 0)+ RETURN * } RETURN s"
    )


def test_a_top_level_pattern_and_filter_read_render_with_the_import() -> None:
    """A MATCH pattern reference and a MATCH filter read are in the clause itself."""
    pattern_read = (
        with_(PERSON["uid"].alias("item"))
        .match(node(name="p").relationship_to(node("Node", name="m"), "R"))
        .returning(asterisk())
    )
    filter_read = (
        with_(PERSON["uid"].alias("item")).match(node("Node", name="m")).where(PERSON["uid"] > 0).returning(asterisk())
    )

    pattern_statement = match(PERSON).call(pattern_read, imports=("p",)).returning(name("item"))
    assert RENDERER.render(pattern_statement).cypher == (
        "MATCH (p:Person) CALL (p) { WITH p.uid AS item MATCH (p)-[:R]->(m:`Node`) RETURN * } RETURN item"
    )

    filter_statement = match(PERSON).call(filter_read, imports=("p",)).returning(name("item"))
    assert RENDERER.render(filter_statement).cypher == (
        "MATCH (p:Person) CALL (p) { WITH p.uid AS item MATCH (m:`Node`) WHERE p.uid > 0 RETURN * } RETURN item"
    )


def test_the_scope_constructor_keeps_the_unknown_position() -> None:
    """A positional argument still sets unknown, not the newer read-only field."""
    scope = Scope((), frozenset(), frozenset(), frozenset(), frozenset(), True)

    assert scope.unknown is True
    assert scope.read_only_outer == frozenset()
    assert scope.with_bound(("p",)).names == ("p",)


def test_scope_membership_methods_consume_their_input_once() -> None:
    """A one-shot iterable is enough for a membership update."""
    scope = Scope(names=("p",), outer=frozenset({"p"}), read_only_outer=frozenset({"p"}))

    bound = scope.with_bound(iter(("p",)))
    masked = scope.with_masked(iter(("p",)))
    local = scope.with_local(iter(("p",)))

    assert bound.read_only_outer == frozenset()
    assert masked.read_only_outer == frozenset()
    assert "p" in masked.masked
    assert local.read_only_outer == frozenset()


def test_a_returning_wildcard_body_exports_its_columns() -> None:
    """A wildcard exports the columns it projects."""
    chain = PERSON.relationship_to(node("Person", name="c"), "KNOWS", name="k", quantifier=Quantifier.one_or_more())
    body = match(chain).returning(asterisk()).as_draft()

    scope = build_body(body, Scope.root(), CypherWriter())

    assert scope.names == ("p", "c", "k")

    grouped = call(body).returning(name("p"), name("k"))

    assert RENDERER.render(grouped).cypher == (
        "CALL () { MATCH (p:Person)-[k:KNOWS]->+(c:Person) RETURN * } RETURN p, k"
    )


def test_an_imported_name_the_body_does_not_project_is_not_an_export() -> None:
    """The terminal RETURN reports its columns, not the imports it received for its own read."""
    body = match(node("Movie", name="m")).returning(name("m")).as_draft()
    # The seed a call builds for its body: the import is readable and reserved, and fixed
    # by the enclosing query.
    seed = Scope(names=("p",), reserved=frozenset({"p"}), outer=frozenset({"p"}))

    scope = build_body(body, seed, CypherWriter())

    assert scope.names == ("m",)

    statement = (
        match(PERSON).call(match(node("Movie", name="m")).returning(name("m")), imports=("p",)).returning(name("m"))
    )
    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) CALL (p) { MATCH (m:Movie) RETURN m } RETURN m")


def test_a_returning_body_is_not_a_unit_subquery() -> None:
    """Finalisation follows the body shape, so RETURN, including a wildcard, needs a clause after it."""
    for body in (returning(asterisk()), returning(lit(1)), union(returning(asterisk()), returning(asterisk()))):
        with pytest.raises(DslError, match="does not finalise"):
            call(body).build()

    unit = call(create(node("Clone"))).build()
    unit_union = call(union(create(node("Clone")), create(node("Clone")))).build()

    assert isinstance(unit, Statement)
    assert isinstance(unit_union, Statement)


def test_call_rejects_a_malformed_body_and_a_non_tuple_import_list() -> None:
    with pytest.raises(DslError, match="at least one clause"):
        match(PERSON).call(Builder())
    with pytest.raises(DslError, match="ends in RETURN"):
        match(PERSON).call(match(DOG))
    with pytest.raises(DslError, match="tuple"):
        match(PERSON).call(returning(lit(1).alias("one")), imports="person")
    with pytest.raises(DslError, match="tuple"):
        match(PERSON).call(returning(lit(1).alias("one")), imports=None)

    # The DSL renders the subquery without checking its RETURN column names.
    rendered = RENDERER.render(match(PERSON).call(returning(lit(1).alias("one"))).returning("p"))
    assert rendered.cypher == "MATCH (p:Person) CALL () { RETURN 1 AS one } RETURN p"


def test_a_union_draft_keeps_syntax_until_finalised() -> None:
    counted = CountingExpression()
    draft = union(
        match(DOG)
        .where(DOG["city"] == param("bound", "Rex"))
        .returning(counted.alias("one"), RequiringExpression("test.union", (5, 26)).alias("needs")),
        match(CAT).where(CAT["city"] == param("free")).returning(name("c").alias("one"), lit(1).alias("needs")),
    )
    assert counted.visits == 0

    statement = draft.build()
    assert counted.visits == 1
    assert statement.parameters == {"bound": "Rex"}
    assert statement.unbound_parameters == frozenset({"free"})
    assert [(requirement.capability, requirement.minimum_version) for requirement in statement.requirements] == [
        ("test.union", (5, 26))
    ]

    first = RENDERER.render(statement)
    assert counted.visits == 2
    second = RENDERER.render(statement)
    assert counted.visits == 3
    assert (
        first.cypher
        == second.cypher
        == (
            "MATCH (d:Dog) WHERE d.city = $bound RETURN 1 AS one, 1 AS needs "
            "UNION MATCH (c:Cat) WHERE c.city = $free RETURN c AS one, 1 AS needs"
        )
    )
    assert first.parameters == {"bound": "Rex"}
    assert first.unbound_parameters == frozenset({"free"})


def test_a_union_draft_stays_contextual_inside_call() -> None:
    counted = CountingExpression()
    body = union(returning(counted.alias("one")), returning(lit(1).alias("one")))
    statement = match(PERSON).call(body).returning("one")

    assert counted.visits == 0
    outer = statement.build()
    assert counted.visits == 1
    assert RENDERER.render(outer).cypher == (
        "MATCH (p:Person) CALL () { RETURN 1 AS one UNION RETURN 1 AS one } RETURN one"
    )
    assert counted.visits == 2


def test_a_finalised_union_is_walked_again_when_attached() -> None:
    counted = CountingExpression()
    body = union(returning(counted.alias("one")), returning(lit(1).alias("one"))).build()
    assert counted.visits == 1

    statement = match(PERSON).call(body).returning("one")
    outer = statement.build()
    assert counted.visits == 2
    assert RENDERER.render(outer).cypher == (
        "MATCH (p:Person) CALL () { RETURN 1 AS one UNION RETURN 1 AS one } RETURN one"
    )
    assert counted.visits == 3


def test_a_union_rejects_mutable_branch_storage() -> None:
    with pytest.raises(DslError, match="tuple"):
        UnionStatement([match(DOG).returning("d"), match(CAT).returning("c")])
