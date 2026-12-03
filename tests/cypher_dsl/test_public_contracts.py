"""Public rules ported from the legacy suite during the facade flip.

Each section names the old module it came from. The assertions are expressed through the
current public API, so they pin the rule rather than the deleted implementation.
"""

from __future__ import annotations

import typing
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import pytest

import cypher_dsl
import cypher_dsl.api
from cypher_dsl import (
    Builder,
    Case,
    CaseWhen,
    CompiledQuery,
    Configuration,
    CreateClause,
    Expression,
    FunctionInvocation,
    GraphPattern,
    InTransactions,
    LabelName,
    Language,
    Literal,
    MapExpression,
    MapProjection,
    MatchClause,
    NodePattern,
    Parameter,
    PatternProperties,
    ProcedureCallClause,
    Quantifier,
    Renderer,
    RenderInput,
    Requirement,
    ReturnClause,
    SetClause,
    Statement,
    StatementBuilder,
    SymbolicName,
    Variable,
    WithClause,
    all_paths,
    any_,
    asc,
    assign,
    asterisk,
    call,
    case,
    case_when,
    collect_subquery,
    condition,
    count,
    count_subquery,
    create,
    desc,
    dynamic_label,
    exists,
    fn,
    has_label,
    is_labeled,
    is_not_type,
    is_type,
    label,
    list_,
    list_comprehension,
    lit,
    map_,
    map_projection,
    match,
    merge,
    name,
    node,
    param,
    path_pattern,
    path_phrase,
    reduce,
    returning,
    shortest,
    union,
    unwind,
    with_,
)
from cypher_dsl.errors import (
    ConflictingParameterError,
    DslError,
    InvalidClauseOrderError,
    InvalidIdentifierError,
    UnsupportedFeatureError,
)

RENDERER = Renderer.get(Configuration(server_version="5.26"))
PERSON = node("Person", name="p")
MOVIE = node("Movie", name="m")


# Ported from test_parameters.py: one name bound once and read in another occurrence.
def test_a_later_bound_occurrence_resolves_an_earlier_unbound_one() -> None:
    rendered = RENDERER.render(returning(param("p").alias("alpha"), param("p", 1).alias("beta")))

    assert rendered.cypher == "RETURN $p AS alpha, $p AS beta"
    assert rendered.parameters == {"p": 1}
    assert rendered.unbound_parameters == frozenset()


# Ported from test_parameters.py: the same rule with the occurrences in the other order.
def test_an_earlier_bound_occurrence_resolves_a_later_unbound_one() -> None:
    rendered = RENDERER.render(returning(param("p", 1).alias("alpha"), param("p").alias("beta")))

    assert rendered.parameters == {"p": 1}
    assert rendered.unbound_parameters == frozenset()


# Ported from test_parameters.py: unbound occurrences collapse to one name.
def test_repeated_unbound_occurrences_collapse_to_one_name() -> None:
    rendered = RENDERER.render(
        returning(param("p").alias("alpha"), param("p").alias("beta"), param("q").alias("gamma"))
    )

    assert rendered.cypher == "RETURN $p AS alpha, $p AS beta, $q AS gamma"
    assert rendered.unbound_parameters == frozenset({"p", "q"})


# Ported from test_parameters.py: equal bindings produce one parameter value.
def test_repeated_equal_bindings_produce_one_parameter() -> None:
    rendered = RENDERER.render(
        returning(param("p", [1, {"a": 2}]).alias("alpha"), param("p", [1, {"a": 2}]).alias("beta"))
    )

    assert rendered.parameters == {"p": [1, {"a": 2}]}


@pytest.mark.parametrize(
    ("left", "right"),
    [
        (True, 1),
        (1, 1.0),
        (1, "1"),
        (None, 0),
        ("a", "b"),
        ([1], [2]),
        ({"a": 1}, {"a": 2}),
        ({"a": 1}, {"a": 1, "b": 2}),
    ],
)
# Ported from test_parameters.py: bindings compare by type as well as by value.
def test_type_aware_bindings_conflict(left: object, right: object) -> None:
    with pytest.raises(ConflictingParameterError, match="Conflicting bindings for"):
        RENDERER.render(returning(param("p", left), param("p", right)))


@pytest.mark.parametrize("bound_first", [True, False])
# Ported from test_parameters.py: a bound null resolves an unbound occurrence.
def test_unbound_and_null_are_resolved_by_the_bound_occurrence(bound_first: bool) -> None:
    occurrences = (
        (param("p", None).alias("alpha"), param("p").alias("beta"))
        if bound_first
        else (param("p").alias("alpha"), param("p", None).alias("beta"))
    )

    rendered = RENDERER.render(returning(*occurrences))

    assert rendered.parameters == {"p": None}
    assert rendered.unbound_parameters == frozenset()


# Ported from test_parameters.py: a conflict inside one nested expression is still refused.
def test_a_binding_conflict_crosses_a_nested_syntax_boundary() -> None:
    dog = node("Dog", name="d")
    counted = match(dog).where(dog["name"] == param("p", "Rex"))
    statement = match(PERSON).returning(count_subquery(counted).alias("count"), param("p", "other"))

    with pytest.raises(ConflictingParameterError, match="Conflicting bindings for"):
        RENDERER.render(statement)


class _ExplodingEquality(bytearray):
    """
    A Bolt-encodable value whose equality must never be consulted while comparing bindings.

    The audit sends every recorded binding to Neo4j, so the value has to be one the driver can
    pack. A bytearray is packed as a byte string; the DSL still treats it as an opaque value.
    """

    def __eq__(self, other: object) -> bool:
        raise AssertionError("third-party equality called")

    __hash__ = object.__hash__  # type: ignore[assignment]


# Ported from test_parameters.py: object identity decides, not third-party equality.
def test_conflicting_opaque_values_never_call_their_equality() -> None:
    with pytest.raises(ConflictingParameterError):
        RENDERER.render(returning(param("p", _ExplodingEquality()), param("p", _ExplodingEquality())))


# Ported from test_parameters.py: the same opaque object twice is one binding.
def test_the_same_opaque_object_twice_is_one_binding() -> None:
    value = _ExplodingEquality()

    rendered = RENDERER.render(returning(param("p", value).alias("alpha"), param("p", value).alias("beta")))

    assert rendered.parameters["p"] is value


# Ported from test_parameters.py: a parameter name is quoted structurally, never interpolated.
def test_parameter_names_are_quoted_structurally() -> None:
    default = RENDERER.render(match(PERSON).returning(param("request value", 1)))
    injected = RENDERER.render(returning(param("p OR true OR $q")))
    forced = Renderer.get(Configuration(server_version="5.26", always_escape_names=True)).render(
        returning(param("value", 1))
    )

    assert default.cypher == "MATCH (p:Person) RETURN $`request value`"
    assert injected.cypher == "RETURN $`p OR true OR $q`"
    assert forced.cypher == "RETURN $`value`"


# Ported from test_parameters.py: a reserved word stays unquoted after the dollar sign.
def test_reserved_parameter_names_stay_unquoted_after_the_dollar() -> None:
    assert RENDERER.render(returning(param("true", 1))).cypher == "RETURN $true"


# Ported from test_target_selection.py: the release is required and must be supported.
def test_configuration_requires_a_release() -> None:
    with pytest.raises(TypeError, match="server_version"):
        Configuration()  # type: ignore[call-arg]


# Ported from test_target_selection.py: an explicit missing release is refused by name.
def test_configuration_rejects_an_explicit_missing_release() -> None:
    with pytest.raises(UnsupportedFeatureError, match="server_version is required"):
        Configuration(server_version=None)  # type: ignore[arg-type]


@pytest.mark.parametrize("server_version", ["4.4", "5.0", "5.25"])
# Ported from test_target_selection.py: releases below the LTS are refused.
def test_releases_below_the_supported_minimum_are_refused(server_version: str) -> None:
    with pytest.raises(UnsupportedFeatureError, match=r"releases before 5\.26 are not supported"):
        Configuration(server_version=server_version)


@pytest.mark.parametrize("raw", ["", "5", "5.x", "-1.2", "5.26.1.2", "5. 26", " 5.26"])
# Ported from test_capability_floors.py and test_target_selection.py: malformed spellings are refused.
def test_malformed_release_spellings_are_refused(raw: str) -> None:
    with pytest.raises(DslError, match="dotted release number"):
        Configuration(server_version=raw)


# Ported from test_capability_floors.py: an unrepresentable release stays on the DSL boundary.
def test_an_unrepresentable_release_is_a_dsl_error() -> None:
    with pytest.raises(UnsupportedFeatureError, match="representable release number"):
        Configuration(server_version="5." + "9" * 5000)


# Ported from test_target_selection.py: the minimum release renders without a prefix.
def test_the_minimum_supported_release_renders_without_a_prefix() -> None:
    renderer = Renderer.get(Configuration(server_version="5.26"))

    assert renderer.render(returning(lit(1))).cypher == "RETURN 1"


# Ported from test_targets.py: an applicable later floor is checked after an earlier satisfied one.
def test_a_later_requirement_still_checks_its_release_floor() -> None:
    person = node(dynamic_label(param("label", "Person")), name="p")
    statement = match(person).where(is_labeled(person, "Manager")).returning(person).build()

    capabilities = [requirement.capability for requirement in statement.requirements]
    assert "DYNAMIC LABELS" in capabilities

    with pytest.raises(UnsupportedFeatureError, match=r"IS LABELED requires Neo4j 2026\.04 or later"):
        Renderer.get(Configuration(server_version="2026.03")).render(statement)
    assert Renderer.get(Configuration(server_version="2026.04")).render(statement).cypher.startswith("CYPHER 25 ")


# Ported from test_capability_floors.py: a three-component release is compared by patch level.
class _RequirementCarrier(CompiledQuery):
    """A compiled query that states one explicit requirement for the target check."""

    __slots__ = ("_requirement", "_statement")

    def __init__(self, statement: Statement, requirement: Requirement) -> None:
        self._statement = statement
        self._requirement = requirement

    def build_cypher(self, scope, writer):
        return self._statement.build_cypher(scope, writer)

    @property
    def requirements(self) -> tuple[Requirement, ...]:
        return (self._requirement,)

    @property
    def parameters(self) -> dict[str, object]:
        return self._statement.parameters

    @property
    def unbound_parameters(self) -> frozenset[str]:
        return self._statement.unbound_parameters


def test_a_patch_level_floor_is_compared_by_patch_component() -> None:
    """
    No shipping requirement carries a non-zero patch floor, so this test states one directly.

    The carrier is a public ``CompiledQuery`` implementation and ``Renderer.render`` reads
    its requirements. Both releases name 2026.10, so only the patch component can decide
    between acceptance and refusal.
    """
    statement = returning(lit(1)).build()
    query = _RequirementCarrier(statement, Requirement("SYNTHETIC PATCH FLOOR", (2026, 10, 1), None))

    with pytest.raises(UnsupportedFeatureError, match=r"SYNTHETIC PATCH FLOOR requires Neo4j 2026\.10\.1 or later"):
        Renderer.get(Configuration(server_version="2026.10.0")).render(query)
    assert Renderer.get(Configuration(server_version="2026.10.1")).render(query).cypher == "RETURN 1"


# Ported from test_clause_order_parity.py: a second RETURN is refused on both entry paths.
def test_return_twice_is_refused_on_both_entry_paths() -> None:
    with pytest.raises(InvalidClauseOrderError) as fluent:
        match(MOVIE).returning(MOVIE).returning(MOVIE)
    with pytest.raises(InvalidClauseOrderError) as direct:
        Statement(
            (
                match(MOVIE).clauses[0],
                ReturnClause((MOVIE.as_expression(),)),
                ReturnClause((MOVIE.as_expression(),)),
            )
        )

    assert "RETURN" in str(fluent.value)
    assert "RETURN" in str(direct.value)


# Ported from test_statement_validation.py: attached bodies share the clause-sequence rule.
def test_attached_bodies_apply_the_clause_sequence_rule() -> None:
    two_returns = Builder((ReturnClause((lit(1),)), ReturnClause((lit(2),))))
    early_return = Builder((ReturnClause((lit(1),)), match(PERSON).clauses[0]))

    with pytest.raises(InvalidClauseOrderError, match="RETURN"):
        match(PERSON).call(two_returns, imports=("p",))
    with pytest.raises(InvalidClauseOrderError, match="RETURN"):
        RENDERER.render(returning(exists(two_returns)))
    with pytest.raises(InvalidClauseOrderError, match="RETURN"):
        union(two_returns, returning(lit(3)))
    with pytest.raises(InvalidClauseOrderError, match="RETURN"):
        match(PERSON).call(early_return, imports=("p",))


# Ported from test_calls.py: a nested body with one final RETURN still renders.
def test_a_nested_call_body_with_one_return_still_renders() -> None:
    body = match(node("Movie", name="m")).returning(name("m")).build()
    statement = match(PERSON).call(body, imports=("p",)).returning(name("m"))

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) CALL (p) { MATCH (m:Movie) RETURN m } RETURN m")


# Ported from test_projection.py: each pagination modifier has one position.
def test_duplicate_skip_and_limit_are_refused() -> None:
    with pytest.raises(DslError, match="SKIP"):
        match(MOVIE).returning(MOVIE).skip(1).skip(2)
    with pytest.raises(DslError, match="LIMIT"):
        match(MOVIE).returning(MOVIE).limit(1).limit(2)


# Ported from test_writes.py: CREATE requires at least one pattern.
def test_empty_create_is_refused() -> None:
    with pytest.raises(DslError, match="at least one pattern"):
        create()
    with pytest.raises(DslError, match="at least one pattern"):
        StatementBuilder().create()


# Ported from test_match.py: MATCH requires at least one pattern.
def test_empty_match_is_refused() -> None:
    with pytest.raises(DslError, match="at least one pattern"):
        match()


# Ported from test_match.py: consecutive filters combine into one attached predicate.
def test_consecutive_filters_combine_into_one_attached_predicate() -> None:
    statement = match(MOVIE).where(MOVIE["released"] > 1990).where(MOVIE["released"] < 2000).returning(MOVIE)

    rendered = RENDERER.render(statement)

    assert rendered.cypher == "MATCH (m:Movie) WHERE m.released > 1990 AND m.released < 2000 RETURN m"
    assert rendered.cypher.count("WHERE") == 1


# Ported from test_match.py: a selective selector must be the only pattern of its clause.
def test_a_selective_path_selector_must_be_alone_in_its_match() -> None:
    acted = PERSON.relationship_to(MOVIE, "ACTED_IN")

    with pytest.raises(DslError, match="only pattern of its MATCH clause"):
        match(path_phrase(acted, selector=shortest(2)), node("Movie", name="m"))
    accepted = match(path_phrase(acted, selector=all_paths(), variable=name("route")), node(name="m"))
    assert RENDERER.render(accepted.returning(name("route"))).cypher == (
        "MATCH route = ALL (p:Person)-[:ACTED_IN]->(m:Movie), (m) RETURN route"
    )


# Ported from test_merge_actions.py: the caller's action order is preserved.
def test_merge_action_order_is_preserved() -> None:
    query = merge(PERSON).on_match(assign(PERSON["seen"], True)).on_create(assign(PERSON["created"], True))

    assert RENDERER.render(query).cypher == (
        "MERGE (p:Person) ON MATCH SET p.seen = true ON CREATE SET p.created = true"
    )


# Ported from test_merge_actions.py: an action without an assignment is refused.
def test_a_merge_action_requires_at_least_one_update() -> None:
    with pytest.raises(DslError, match="ON CREATE requires at least one update"):
        merge(PERSON).on_create()
    with pytest.raises(DslError, match="ON MATCH requires at least one update"):
        merge(PERSON).on_match()


# Ported from test_writes.py: a name bound before the write is a reference occurrence.
def test_a_bound_endpoint_renders_as_a_bare_reference() -> None:
    router = node("Router", name="a")
    link = node("Router", name="b")

    assert RENDERER.render(match(router).create(router.relationship_to(link, "LINK")).returning(router)).cypher == (
        "MATCH (a:Router) CREATE (a)-[:LINK]->(b:Router) RETURN a"
    )


# Ported from test_writes.py: a WITH that drops the name makes the write declare it again.
def test_a_write_after_a_dropping_with_declares_the_name_again() -> None:
    router = node("Router", name="a")
    link = node("Router", name="b")

    statement = match(router).with_(lit(1).alias("one")).create(router.relationship_to(link, "LINK")).returning(router)

    assert RENDERER.render(statement).cypher == (
        "MATCH (a:Router) WITH 1 AS one CREATE (a:Router)-[:LINK]->(b:Router) RETURN a"
    )


# Adapted from test_patterns.py: a later read occurrence is a reference, so it carries no label.
def test_a_later_read_occurrence_is_a_reference_without_a_label() -> None:
    statement = match(node("A", name="p"), node(name="p")).returning(name("p"))

    assert RENDERER.render(statement).cypher == "MATCH (p:A), (p) RETURN p"


# Ported from test_writes.py: within one write pattern the first occurrence declares.
@pytest.mark.parametrize(("factory", "keyword"), [(create, "CREATE"), (merge, "MERGE")])
def test_a_repeat_inside_one_write_declares_then_refers(factory: Callable[..., Builder], keyword: str) -> None:
    router = node("Router", name="a", properties={"uid": param("uid", 1)})
    switch = node("Switch", name="a", properties={"uid": param("uid", 2)})

    rendered = RENDERER.render(factory(router.relationship_to(switch, "LINK")))

    assert rendered.cypher == f"{keyword} (a:Router {{uid: $uid}})-[:LINK]->(a)"
    assert rendered.parameters == {"uid": 1}


# Ported from test_writes.py: a bound occurrence keeps rendering bare whatever its syntax says.
def test_a_bound_reference_with_other_labels_and_properties_stays_bare() -> None:
    router = node("Router", name="a")
    conflicting_syntax = node("Switch", name="a", properties={"uid": 1})
    link = node("Router", name="b")

    statement = match(router).create(conflicting_syntax.relationship_to(link, "LINK")).returning(router)

    assert RENDERER.render(statement).cypher == "MATCH (a:Router) CREATE (a)-[:LINK]->(b:Router) RETURN a"


# Ported from test_statement_validation.py: a branch does not mutate the shared prefix.
def test_branching_does_not_mutate_a_shared_prefix() -> None:
    base = match(MOVIE)
    titles = base.returning(MOVIE["title"]).limit(5)
    years = base.returning(MOVIE["released"]).order_by(MOVIE["released"])

    assert RENDERER.render(titles).cypher == "MATCH (m:Movie) RETURN m.title LIMIT 5"
    assert RENDERER.render(years).cypher == "MATCH (m:Movie) RETURN m.released ORDER BY m.released"


# Ported from test_statement_validation.py: a direct statement checks completeness and scope.
def test_direct_statement_rejections() -> None:
    with pytest.raises(DslError, match="does not finalise"):
        Statement((*match(MOVIE).clauses, WithClause((MOVIE.as_expression(),))))
    with pytest.raises(DslError, match="not bound"):
        Statement((WithClause((lit(1).alias("one"),)), ReturnClause((Variable(SymbolicName("m")),))))


# Ported from test_projection.py: an empty WITH is refused.
def test_empty_with_is_refused() -> None:
    with pytest.raises(DslError, match="WITH"):
        with_()


# Ported from test_collections.py: duplicate and invalid map keys are refused.
def test_a_map_rejects_duplicate_and_invalid_keys() -> None:
    with pytest.raises(DslError, match="Duplicate"):
        MapExpression(((SymbolicName("a"), lit(1)), (SymbolicName("a"), lit(2))))
    with pytest.raises(InvalidIdentifierError):
        map_({"": 1})
    with pytest.raises(DslError, match="keys must be strings"):
        map_({1: 2})


# Ported from test_collections.py: a collection snapshots caller-owned input.
def test_collections_snapshot_caller_owned_input() -> None:
    data = {"uid": "p1"}
    expression = map_(data)
    data["uid"] = "changed"
    items = [lit(1)]
    listed = list_(*items)
    items.append(lit(2))

    assert RENDERER.render(returning(expression)).cypher == "RETURN {uid: 'p1'}"
    assert RENDERER.render(returning(listed)).cypher == "RETURN [1]"


# Ported from test_collections.py: collection fields reject an alias.
def test_collections_reject_aliases() -> None:
    with pytest.raises(DslError, match="alias"):
        list_(lit(1).alias("x"))
    with pytest.raises(DslError, match="alias"):
        map_({"a": lit(1).alias("x")})


# Ported from test_map_projection.py: duplicate selectors and collisions are refused.
def test_map_projection_rejects_duplicate_and_colliding_keys() -> None:
    with pytest.raises(DslError, match="Duplicate key 'uid'"):
        map_projection(PERSON, properties=("uid", "uid"))
    with pytest.raises(DslError, match="Duplicate key 'uid'"):
        map_projection(PERSON, properties=("uid",), entries={"uid": PERSON["uid"]})
    with pytest.raises(DslError, match="Duplicate key 'uid'"):
        MapProjection(
            name("p"),
            entries=(
                (SymbolicName("uid"), name("p")["uid"]),
                (SymbolicName("uid"), name("p")["kind"]),
            ),
        )
    with pytest.raises(DslError, match="at least one selector"):
        map_projection(PERSON)


# Ported from test_map_projection.py: the property sequence is snapshotted and entries are rendered.
def test_map_projection_snapshots_input_and_renders_entry_parameters() -> None:
    selected = ["uid"]
    projection = map_projection(PERSON, properties=selected)
    selected.append("kind")
    entries = map_projection(PERSON, entries={"a": param("a", 1), "b": PERSON[param("key", "b")]})

    assert RENDERER.render(match(PERSON).returning(projection)).cypher == "MATCH (p:Person) RETURN p{.uid}"
    rendered = RENDERER.render(match(PERSON).returning(entries))
    assert rendered.cypher == "MATCH (p:Person) RETURN p{a: $a, b: p[$key]}"
    assert rendered.parameters == {"a": 1, "key": "b"}


# Ported from test_label_expressions.py: with_labels deduplicates and refuses a compound base.
def test_with_labels_deduplicates_and_refuses_a_compound_expression() -> None:
    extended = node("Person").with_labels("Actor", "Director", "Actor")

    assert [term.name.value for term in extended.label_expression.terms] == ["Person", "Actor", "Director"]
    with pytest.raises(DslError, match="Combine"):
        node(label("A") | label("B")).with_labels("C")
    assert isinstance(node("Person", name="p").with_labels("Person").label_expression.name, SymbolicName)


# Ported from test_label_predicates.py: an alias operand and a suppressed prefix are refused.
def test_label_predicates_reject_an_alias_and_check_the_floor_without_a_prefix() -> None:
    with pytest.raises(DslError, match="alias"):
        has_label(PERSON["uid"].alias("uid"), "Manager")

    statement = match(PERSON).where(is_labeled(PERSON, "Manager")).returning(PERSON)
    with pytest.raises(UnsupportedFeatureError, match=r"IS LABELED requires Neo4j 2026\.04 or later"):
        Renderer.get(Configuration(server_version="2026.03", language=Language.NONE)).render(statement)


# Ported from test_type_predicates.py: the documented names, synonyms and not_null rule.
_DOCUMENTED_TYPE_NAMES = frozenset(
    {
        "ANY",
        "ANY EDGE",
        "ANY MAP",
        "ANY NODE",
        "ANY PROPERTY VALUE",
        "ANY RELATIONSHIP",
        "ANY VALUE",
        "ANY VERTEX",
        "BOOL",
        "BOOLEAN",
        "DATE",
        "DURATION",
        "EDGE",
        "FLOAT",
        "INT",
        "INTEGER",
        "LOCAL DATETIME",
        "LOCAL TIME",
        "MAP",
        "NODE",
        "NOTHING",
        "NULL",
        "PATH",
        "PATHS",
        "POINT",
        "PROPERTY VALUE",
        "RELATIONSHIP",
        "SIGNED INTEGER",
        "STRING",
        "TIME WITH TIME ZONE",
        "TIME WITH TIMEZONE",
        "TIME WITHOUT TIME ZONE",
        "TIME WITHOUT TIMEZONE",
        "TIMESTAMP WITH TIME ZONE",
        "TIMESTAMP WITH TIMEZONE",
        "TIMESTAMP WITHOUT TIME ZONE",
        "TIMESTAMP WITHOUT TIMEZONE",
        "VARCHAR",
        "VERTEX",
        "ZONED DATETIME",
        "ZONED TIME",
    }
)


def test_every_documented_type_name_is_accepted() -> None:
    for type_name in sorted(_DOCUMENTED_TYPE_NAMES):
        statement = match(PERSON).returning(is_type(PERSON["uid"], type_name))

        assert RENDERER.render(statement).cypher == f"MATCH (p:Person) RETURN p.uid IS :: {type_name}"


# Ported from test_type_predicates.py: caller spelling is kept and not_null must be a bool.
def test_a_type_predicate_keeps_the_callers_spelling_and_checks_not_null() -> None:
    assert RENDERER.render(match(PERSON).returning(is_type(PERSON["age"], "integer"))).cypher == (
        "MATCH (p:Person) RETURN p.age IS :: integer"
    )
    assert RENDERER.render(match(PERSON).returning(is_not_type(PERSON["born"], "DATE", not_null=True))).cypher == (
        "MATCH (p:Person) RETURN p.born IS NOT :: DATE NOT NULL"
    )
    with pytest.raises(DslError, match="not_null must be a boolean"):
        is_type(PERSON["age"], "INTEGER", not_null="yes")  # type: ignore[arg-type]


# Ported from test_list_predicates.py: bound and unbound parameters and forced quoting.
def test_list_predicates_keep_bindings_and_quote_a_local_name() -> None:
    element = name("order")
    rendered = RENDERER.render(returning(any_(element, param("items", [1, 2]), element > param("threshold"))))
    forced = Renderer.get(Configuration(server_version="5.26", always_escape_names=True)).render(
        returning(any_(name("x"), [True], condition(name("x"))))
    )

    assert rendered.cypher == "RETURN any(`order` IN $items WHERE `order` > $threshold)"
    assert rendered.parameters == {"items": [1, 2]}
    assert rendered.unbound_parameters == frozenset({"threshold"})
    assert forced.cypher == "RETURN any(`x` IN [true] WHERE `x`)"


# Ported from test_calls.py: a body and the row count share one query-global parameter namespace.
@pytest.mark.parametrize(("body_value", "first_rows", "second_rows"), [(1, 2, 1), (1, 1, 2), (2, 1, 1)])
def test_nested_body_and_row_count_conflicts_are_query_global(
    body_value: int, first_rows: int, second_rows: int
) -> None:
    leaf = create(node("Clone", properties={"uid": param("batch", body_value)})).build()
    body = call(leaf).build()
    query = call(body, in_transactions=InTransactions(rows=param("batch", first_rows))).call(
        body, in_transactions=InTransactions(rows=param("batch", second_rows))
    )

    with pytest.raises(ConflictingParameterError):
        RENDERER.render(query)


# Ported from test_calls.py: procedure arguments and yields are validated where they are built.
def test_procedure_call_validates_arguments_and_yields() -> None:
    with pytest.raises(DslError, match="arguments need expressions"):
        ProcedureCallClause(("db", "labels"), ("Person",), False)
    with pytest.raises(DslError, match="alias is a projection"):
        ProcedureCallClause(("db", "labels"), (name("a").alias("b"),), False)
    with pytest.raises(DslError, match="variable or an aliased variable"):
        ProcedureCallClause(("db", "labels"), (), False, (lit("a"),))
    with pytest.raises(DslError, match="already binds"):
        ProcedureCallClause(("db", "labels"), (), False, (name("a"), name("a")))
    with pytest.raises(DslError, match="filters YIELD output"):
        ProcedureCallClause(("db", "labels"), (), False, predicate=name("a") == 1)
    with pytest.raises(DslError, match="boolean choice"):
        ProcedureCallClause(("db", "labels"), (), "yes")  # type: ignore[arg-type]


# Ported from test_calls.py: a procedure clause states its children in rendered order.
def test_procedure_call_children_follow_rendered_order() -> None:
    first_argument = lit("db")
    second_argument = lit("labels")
    first_yield = name("label")
    second_yield = name("other").alias("name")
    predicate = name("label") == lit("Person")
    clause = ProcedureCallClause(
        ("db", "labels"),
        (first_argument, second_argument),
        False,
        (first_yield, second_yield),
        predicate,
    )

    assert clause.children == (first_argument, second_argument, first_yield, second_yield, predicate)


# Ported from test_count_collect.py: unsupported input is refused and body parameters reach the query.
def test_count_and_collect_refuse_unsupported_input_and_keep_body_parameters() -> None:
    with pytest.raises(DslError, match="COUNT accepts"):
        count_subquery("db.labels")
    with pytest.raises(DslError, match="COLLECT accepts"):
        collect_subquery("db.labels")

    dog = node("Dog", name="d")
    cat = node("Cat", name="c")
    bound = node(name="p")
    counted = match(bound.relationship_to(dog, "HAS_DOG")).where(dog["name"] == param("dog_name", "Rex"))
    collected = (
        match(bound.relationship_to(cat, "HAS_CAT"))
        .where(PERSON["nickname"] == param("cat_name"))
        .returning(PERSON["nickname"])
    )
    statement = match(PERSON).returning(
        PERSON["name"],
        count_subquery(counted).alias("dog_count"),
        collect_subquery(collected).alias("cat_names"),
    )

    rendered = RENDERER.render(statement)

    assert rendered.parameters == {"dog_name": "Rex"}
    assert rendered.unbound_parameters == frozenset({"cat_name"})


# Ported from test_dynamic_labels.py: binding state follows the dynamic label's parameter.
def test_dynamic_label_parameters_are_collected_by_binding_state() -> None:
    unbound = RENDERER.render(match(node(dynamic_label(param("label")), name="n")).returning(name("n")))
    bound = RENDERER.render(match(node(dynamic_label(param("label", "Person")), name="n")).returning(name("n")))

    assert unbound.parameters == {}
    assert unbound.unbound_parameters == frozenset({"label"})
    assert bound.parameters == {"label": "Person"}
    assert bound.unbound_parameters == frozenset()


# Ported from test_comprehensions.py: parameters inside a comprehension and REDUCE are collected.
def test_comprehension_and_reduce_collect_their_parameters() -> None:
    element = name("x")
    comprehension = list_comprehension(
        element,
        param("items", [1, 2]),
        where=element["rank"] > param("min_rank", 0),
        result=element["uid"],
    )
    folded = reduce(name("acc"), lit(0), element, param("values", [1, 2]), name("acc") + element)

    rendered = RENDERER.render(returning(comprehension))
    folded_rendered = RENDERER.render(returning(folded))

    assert rendered.cypher == "RETURN [x IN $items WHERE x.rank > $min_rank | x.uid]"
    assert rendered.parameters == {"items": [1, 2], "min_rank": 0}
    assert folded_rendered.cypher == "RETURN reduce(acc = 0, x IN $values | acc + x)"
    assert folded_rendered.parameters == {"values": [1, 2]}


# Ported from test_conditionals.py: a parameter in a branch value is collected.
def test_a_parameter_in_a_case_branch_is_collected() -> None:
    statement = match(PERSON).returning(
        case(case_when(PERSON["age"] < 18, param("minor", "minor")), else_=param("adult", "adult")).alias("band")
    )

    rendered = RENDERER.render(statement)

    assert rendered.cypher == "MATCH (p:Person) RETURN CASE WHEN p.age < 18 THEN $minor ELSE $adult END AS band"
    assert rendered.parameters == {"minor": "minor", "adult": "adult"}


# Ported from test_conditionals.py: direct construction applies the same branch and fallback guards.
def test_direct_case_construction_applies_the_branch_and_fallback_guards() -> None:
    with pytest.raises(DslError, match="predicate"):
        CaseWhen(PERSON["age"], lit(1))  # type: ignore[arg-type]
    with pytest.raises(DslError, match="fallback"):
        Case((case_when(PERSON["age"] > 18, "adult"),), else_=3)  # type: ignore[arg-type]
    with pytest.raises(DslError, match="alias"):
        case_when(PERSON["age"] > 18, PERSON["uid"].alias("uid"))


@pytest.mark.parametrize("function_name", ["", ".", ".point", "point.", "point..distance"])
# Ported from test_functions.py: a function name needs non-empty segments.
def test_empty_function_name_segments_are_refused(function_name: str) -> None:
    with pytest.raises(InvalidIdentifierError, match="segment"):
        fn(function_name)


# Ported from test_functions.py: unusual segments are quoted; forced escaping skips function names.
def test_forced_escaping_excepts_function_names() -> None:
    person = node("Person", name="a")
    other = node("Person", name="b")
    forced = Renderer.get(Configuration(server_version="5.26", always_escape_names=True))

    assert RENDERER.render(match(person).returning(fn("count", name("a")))).cypher == (
        "MATCH (a:Person) RETURN count(a)"
    )
    assert forced.render(match(person, other).returning(fn("point.distance", name("a"), name("b")))).cypher == (
        "MATCH (`a`:`Person`), (`b`:`Person`) RETURN point.distance(`a`, `b`)"
    )
    assert forced.render(match(person).returning(count(asterisk()))).cypher == ("MATCH (`a`:`Person`) RETURN count(*)")


# Ported from test_group_by.py: keys and pagination keep parameters; asterisk and alias keys are refused.
def test_grouping_keeps_parameters_and_refuses_asterisk_and_alias_keys() -> None:
    newest = Renderer.get(Configuration(server_version="2026.10", language=Language.CYPHER_25))
    statement = (
        match(MOVIE)
        .returning(count(MOVIE).alias("films"))
        .group_by(param("key", "genre"), param("unbound"))
        .skip(param("offset", 1))
    )

    rendered = newest.render(statement)

    assert rendered.cypher == "CYPHER 25 MATCH (m:Movie) RETURN count(m) AS films GROUP BY $key, $unbound SKIP $offset"
    assert rendered.parameters == {"key": "genre", "offset": 1}
    assert rendered.unbound_parameters == frozenset({"unbound"})
    with pytest.raises(DslError, match=r"GROUP BY \* is not a grouping key"):
        match(MOVIE).returning(count(MOVIE).alias("films")).group_by(asterisk())
    with pytest.raises(DslError, match="alias is a projection"):
        match(MOVIE).returning(MOVIE["year"].alias("year")).group_by(MOVIE["year"].alias("year"))


# Ported from test_operators.py: Python truth evaluation, reflected order and null comparison.
def test_operator_truth_value_refusal_reflected_order_and_null_comparison() -> None:
    def compare(value: object) -> bool:
        return 1 < value < 3  # type: ignore[operator]

    with pytest.raises(TypeError, match="boolean"):
        bool(name("x"))
    with pytest.raises(TypeError, match="boolean"):
        compare(name("x"))

    reflected = with_(lit(10).alias("x"), lit(3).alias("y")).returning((10 - name("x")) * (name("y") + 2))
    nulls = match(node("Person", name="x")).returning(
        (name("x") == None).alias("missing"),  # noqa: E711
        (name("x") != None).alias("present"),  # noqa: E711
    )

    assert RENDERER.render(reflected).cypher == "WITH 10 AS x, 3 AS y RETURN (10 - x) * (y + 2)"
    assert RENDERER.render(nulls).cypher == ("MATCH (x:Person) RETURN x IS NULL AS missing, x IS NOT NULL AS present")


# Ported from test_path_patterns.py: an untyped relationship and forced escaping render as written.
def test_path_patterns_render_untyped_relationships_and_forced_escaping() -> None:
    untyped = match(PERSON).where(path_pattern(PERSON.relationship_to(node("Person")))).returning(PERSON["uid"])
    escaped = Renderer.get(Configuration(server_version="5.26", always_escape_names=True))
    works_for = PERSON.relationship_to(node("Person", properties={"uid": lit("p1")}), "WORKS_FOR")
    statement = match(PERSON).where(path_pattern(works_for)).returning(PERSON["uid"])

    assert RENDERER.render(untyped).cypher == "MATCH (p:Person) WHERE (p:Person)-->(:Person) RETURN p.uid"
    assert escaped.render(statement).cypher == (
        "MATCH (`p`:`Person`) WHERE (`p`:`Person`)-[:`WORKS_FOR`]->(:`Person` {`uid`: 'p1'}) RETURN `p`.`uid`"
    )


# Ported from test_patterns.py: adjacent endpoints must be one object, and properties are snapshotted.
def test_pattern_identity_guard_and_property_snapshot() -> None:
    first = node("Person", name="p").relationship_to(node("Movie", name="m"), "ACTED_IN")
    disagreeing = node("Movie", name="m").relationship_to(node("Studio", name="s"), "PRODUCED_BY")
    with pytest.raises(DslError, match="endpoint"):
        type(first)((first.relationships[0], disagreeing.relationships[0]))

    properties = {"title": "The Matrix"}
    movie = node("Movie", name="m", properties=properties)
    properties["title"] = "Changed"

    assert RENDERER.render(match(movie).returning(movie)).cypher == "MATCH (m:Movie {title: 'The Matrix'}) RETURN m"


# Ported from test_pretty.py: an overflowing CALL body breaks clauses and closes its brace.
def test_an_overflowing_call_body_renders_clause_per_line() -> None:
    relationship = node(name="p").relationship_to(MOVIE, "ACTED_IN", name="r")
    body = (
        match(relationship)
        .where(MOVIE["released"] > param("since"))
        .returning(
            PERSON["display_name"].alias("actor"),
            MOVIE["title"].alias("title"),
            PERSON["rating"].alias("rating"),
            MOVIE["released"].alias("released"),
        )
        .build()
    )
    statement = match(PERSON).call(body, imports=("p",)).returning(name("actor"))
    renderer = Renderer.get(Configuration(server_version="5.26", pretty_print=True))

    assert renderer.render(statement).cypher == (
        "MATCH (p:Person)\n"
        "CALL (p) {\n"
        "  MATCH (p)-[r:ACTED_IN]->(m:Movie)\n"
        "    WHERE m.released > $since\n"
        "  RETURN p.display_name AS actor, m.title AS title, p.rating AS rating, m.released AS released\n"
        "}\n"
        "RETURN actor"
    )


# Ported from test_quantified_patterns.py: the numeric boundaries and the zero-only refusals.
def test_quantifier_boundaries() -> None:
    with pytest.raises(DslError, match="upper bound must be positive"):
        Quantifier.exactly(0)
    with pytest.raises(DslError, match="upper bound must be positive"):
        Quantifier.at_most(0)
    with pytest.raises(DslError, match="upper bound must be positive"):
        Quantifier.between(0, 0)
    with pytest.raises(DslError, match="upper bound must be positive"):
        Quantifier(0, 0)
    with pytest.raises(DslError, match="fit a Cypher integer"):
        Quantifier.exactly(2**63)
    with pytest.raises(DslError, match="fit a Cypher integer"):
        Quantifier.at_least(2**63)
    with pytest.raises(DslError, match="fit a Cypher integer"):
        Quantifier.between(1, 2**63)
    with pytest.raises(DslError, match="fit a Cypher integer"):
        Quantifier(2**63, None)

    friend = node("Person", name="f")
    largest = PERSON.relationship_to(friend, "KNOWS", quantifier=Quantifier.exactly(2**63 - 1))
    zero_lower = PERSON.relationship_to(friend, "KNOWS", quantifier=Quantifier.between(0, 4))

    assert RENDERER.render(match(largest).returning(PERSON)).cypher == (
        "MATCH (p:Person)-[:KNOWS]->{9223372036854775807}(f:Person) RETURN p"
    )
    assert RENDERER.render(match(zero_lower).returning(PERSON)).cypher == (
        "MATCH (p:Person)-[:KNOWS]->{0,4}(f:Person) RETURN p"
    )


# Ported from test_rendering.py: falsey values are bound; an alias cannot nest; UNION needs two parts.
def test_falsey_bindings_nested_alias_and_minimum_union_arity() -> None:
    for value in (None, False, 0, "", [], {}):
        rendered = RENDERER.render(returning(param("value", value)))
        assert rendered.parameters == {"value": value}
        assert rendered.unbound_parameters == frozenset()

    with pytest.raises(DslError, match="alias"):
        lit(1).alias("x").alias("y")
    with pytest.raises(DslError, match="at least two"):
        union(returning(lit(1).alias("x")))


# Ported from test_composition.py: a UNION states its language prefix once.
def test_a_union_states_its_language_prefix_once() -> None:
    bike = node("Bike", name="b")
    parts = [
        match(bike).where(bike[key] == value).returning(bike) for key, value in (("a", "A"), ("b", "B"), ("c", "C"))
    ]
    configuration = Configuration(server_version="5.26", language=Language.CYPHER_5)

    assert Renderer.get(configuration).render(union(*parts)).cypher == (
        "CYPHER 5 MATCH (b:Bike) WHERE b.a = 'A' RETURN b "
        "UNION MATCH (b:Bike) WHERE b.b = 'B' RETURN b "
        "UNION MATCH (b:Bike) WHERE b.c = 'C' RETURN b"
    )


# Ported from test_renderer_pipeline.py: a conflict fails before text is returned.
def test_a_renderer_binding_conflict_fails_before_text_is_returned() -> None:
    with pytest.raises(ConflictingParameterError):
        RENDERER.render(returning(param("value", True), param("value", 1)))


# Ported from test_renderer_pipeline.py and test_parameters.py: a shared renderer isolates renders.
def test_one_renderer_isolates_concurrent_and_repeated_renders() -> None:
    renderer = Renderer.get(Configuration(server_version="5.26"))
    repeated = [renderer.render(returning(param("value", 1))) for _ in range(20)]
    repeated[0].parameters["value"] = 99

    assert all(rendered.parameters == {"value": 1} for rendered in repeated[1:])

    statements = [(index, returning(param("value", index))) for index in range(8)]

    def render(item: tuple[int, StatementBuilder]) -> tuple[int, object]:
        index, statement = item
        return index, renderer.render(statement)

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(render, statements))

    for index, rendered in results:
        assert rendered.parameters == {"value": index}
        assert rendered.unbound_parameters == frozenset()


# Ported from test_consumer_shapes.py: one rows parameter drives a bulk write.
def test_a_bulk_write_reads_one_rows_parameter() -> None:
    rows = [{"uid": "p1", "given": "Ada"}, {"uid": "p2", "given": "Grace"}]
    row = name("row")
    person = node("Person", name="p", properties={"uid": row["uid"], "given": row["given"]})
    query = unwind(param("rows", rows), row).create(person).returning(person["uid"])

    rendered = RENDERER.render(query)

    assert rendered.cypher == (
        "UNWIND $rows AS `row` CREATE (p:Person {uid: `row`.uid, given: `row`.given}) RETURN p.uid"
    )
    assert rendered.parameters == {"rows": [{"uid": "p1", "given": "Ada"}, {"uid": "p2", "given": "Grace"}]}


# Ported from test_consumer_shapes.py: an anonymous relationship has no variable to count.
def test_an_anonymous_relationship_cannot_be_counted() -> None:
    with pytest.raises(DslError, match="anonymous relationship"):
        count(PERSON.relationship_to(MOVIE, "ACTED_IN"))


# Ported from test_ast.py: a leaf has no children; expressions refuse booleans and hashing.
def test_ast_leaf_children_and_expression_refusals() -> None:
    assert lit(1).children == ()
    with pytest.raises(TypeError, match="boolean"):
        bool(lit(1))
    with pytest.raises(TypeError):
        hash(lit(1))


# Ported from test_public_surface.py: every current public name resolves and the api facade agrees.
def test_the_public_inventory_and_the_withdrawn_helpers() -> None:
    assert "PathPhrase" in cypher_dsl.api.__all__
    assert [name for name in cypher_dsl.__all__ if not hasattr(cypher_dsl, name)] == []
    assert "same_binding" not in cypher_dsl.__all__


# Ported from test_type_aliases.py: aliases are types, and public annotations resolve.
def test_type_aliases_are_types_and_annotations_resolve() -> None:
    exported = [getattr(cypher_dsl, name) for name in cypher_dsl.__all__]

    for alias in (*exported, RenderInput):
        assert not isinstance(alias, str), f"{alias!r} is a string, not a type"
    for annotated in (lit, asc, desc, Literal, Parameter):
        assert typing.get_type_hints(annotated) != {}

    alias_return = typing.get_type_hints(Expression.alias)["return"]
    assert alias_return is cypher_dsl.AliasedExpression
    render_hints = typing.get_type_hints(Renderer.render)
    assert render_hints["query"] == RenderInput
    assert render_hints["return"] is cypher_dsl.Rendered


# Ported from test_constructor_ownership.py: public constructors reject or deliver caller-owned lists.
def test_public_syntax_collections_reject_caller_owned_lists() -> None:
    clauses = [ReturnClause((lit(1),))]
    for construct in (
        lambda values: StatementBuilder(values),
        lambda values: Statement(values),
        lambda values: ReturnClause(values),
        lambda values: WithClause((name("p"),), order_by=values),
    ):
        with pytest.raises(DslError, match=r"tuple|pair"):
            construct([])

    with pytest.raises(DslError, match="tuple"):
        Statement(clauses)
    statement = Statement(tuple(clauses))
    clauses.append(create(node("Person", name="p")))
    assert RENDERER.render(statement).cypher == "RETURN 1"


# Ported from test_constructor_ownership.py: a finalised statement ignores later list mutation.
def test_a_finalised_statement_is_unchanged_by_later_list_mutation() -> None:
    arguments = [lit(1)]
    with pytest.raises(DslError, match="tuple"):
        FunctionInvocation(("coalesce",), arguments)  # type: ignore[arg-type]
    function = FunctionInvocation(("coalesce",), tuple(arguments))
    statement = Statement((match(PERSON).clauses[0], ReturnClause((function,))))
    arguments.append(lit(2))

    assert RENDERER.render(statement).cypher == "MATCH (p:Person) RETURN coalesce(1)"
    assert len(statement.children) == 2


# Ported from test_constructor_ownership.py: MATCH storage refuses a list and snapshots a tuple.
def test_graph_pattern_ownership_keeps_children_in_step_with_the_clauses() -> None:
    person = node("Person", name="p")
    patterns = [person]
    with pytest.raises(DslError, match=r"tuple|pair"):
        GraphPattern(patterns)  # type: ignore[arg-type]

    graph = GraphPattern(tuple(patterns))
    match_clause = MatchClause(graph)
    statement = Statement((match_clause, ReturnClause((person.as_expression(),))))

    patterns.append(node("Movie", name="m"))

    assert statement.children == (match_clause, statement.clauses[1])
    assert statement.children[0].children == (person,)
    assert statement.children[0].children[0] is person
    assert RENDERER.render(statement).cypher == "MATCH (p:Person) RETURN p"


# Ported from test_constructor_ownership.py: property storage refuses lists at both levels.
def test_pattern_properties_ownership_protects_their_nested_children() -> None:
    with pytest.raises(DslError, match=r"tuple|pair"):
        PatternProperties([])  # type: ignore[arg-type]

    value = lit(1)
    entry = [SymbolicName("uid"), value]
    with pytest.raises(DslError, match=r"tuple|pair"):
        PatternProperties((entry,))  # type: ignore[arg-type]

    properties = PatternProperties((tuple(entry),))
    person = NodePattern(LabelName(SymbolicName("Person")), SymbolicName("p"), properties)
    statement = Statement((CreateClause((person,)), SetClause((assign(person["active"], True),))))
    entry[1] = lit(2)

    assert properties.children == (value,)
    assert properties.children[0] is value
    assert person.properties is properties
    assert RENDERER.render(statement).cypher == "CREATE (p:Person {uid: 1}) SET p.`active` = true"


# Ported from test_collections.py: a binding conflict inside collection syntax is refused.
def test_a_parameter_conflict_inside_collections_and_across_union_branches() -> None:
    with pytest.raises(ConflictingParameterError):
        RENDERER.render(returning(map_({"a": param("p", 1), "b": param("p", 2)})))
    with pytest.raises(ConflictingParameterError):
        RENDERER.render(union(returning(list_(param("p", 1))), returning(list_(param("p", 2)))))
