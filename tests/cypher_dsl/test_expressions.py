"""Rendered forms and construction checks for the expression families."""

from __future__ import annotations

import pytest

from cypher_dsl import (
    Builder,
    Configuration,
    CypherWriter,
    DslError,
    PatternComprehension,
    Renderer,
    ReturnClause,
    Scope,
    Where,
    WithClause,
    all_,
    any_,
    asterisk,
    case,
    case_when,
    coalesce,
    collect_subquery,
    concat,
    condition,
    count,
    count_subquery,
    element_id,
    fn,
    has_label,
    head,
    is_not_type,
    is_type,
    length,
    list_,
    list_comprehension,
    lit,
    map_,
    map_projection,
    match,
    name,
    node,
    nodes,
    none,
    param,
    path_phrase,
    pattern_comprehension,
    properties,
    raw,
    reduce,
    relationships,
    returning,
    single,
    size,
    to_boolean,
    to_boolean_or_null,
    to_float,
    to_float_or_null,
    to_integer,
    to_integer_or_null,
    type_,
    with_,
)

RENDERER = Renderer.get(Configuration(server_version="5.26"))
PRETTY = Renderer.get(Configuration(server_version="5.26", pretty_print=True))
PERSON = node("Person", name="p")


def test_list_and_map_expressions_render_child_syntax() -> None:
    statement = match(PERSON).returning(
        list_(1, PERSON["uid"], param("extra")),
        map_({"a": 1, "b": PERSON["uid"]}),
    )

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) RETURN [1, p.uid, $extra], {a: 1, b: p.uid}")


def test_empty_collections_are_complete_values() -> None:
    assert RENDERER.render(returning(list_(), map_({}))).cypher == "RETURN [], {}"


def test_a_star_is_a_projection_item() -> None:
    assert RENDERER.render(match(PERSON).returning(asterisk())).cypher == "MATCH (p:Person) RETURN *"


def test_map_keys_are_names_quoted_when_reserved() -> None:
    assert RENDERER.render(returning(map_({"name": "Ada"}))).cypher == "RETURN {`name`: 'Ada'}"


def test_function_invocations_render_their_known_signatures() -> None:
    statement = with_(lit(1).alias("a"), lit(2).alias("b")).returning(
        fn("point.distance", param("from"), param("to")),
        count(name("a"), distinct=True),
        count(asterisk()),
        element_id(param("node")),
        nodes(param("path")),
        relationships(param("path")),
        length(param("path")),
    )

    assert RENDERER.render(statement).cypher == (
        "WITH 1 AS a, 2 AS b RETURN point.distance($from, $to), count(DISTINCT a), count(*), "
        "elementId($node), nodes($path), relationships($path), length($path)"
    )


def test_scalar_function_builders_render_their_cypher_names() -> None:
    acted = node("Person", name="p").relationship_to(node("Movie"), "ACTED_IN", name="r")
    statement = match(acted).returning(
        coalesce(PERSON["nickname"], "unknown"),
        head(PERSON["tags"]),
        properties(PERSON),
        size(PERSON["tags"]),
        to_boolean(PERSON["enabled"]),
        to_boolean_or_null(PERSON["enabled"]),
        to_float(PERSON["rating"]),
        to_float_or_null(PERSON["rating"]),
        to_integer(PERSON["age"]),
        to_integer_or_null(PERSON["age"]),
        type_(name("r")),
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person)-[r:ACTED_IN]->(:Movie) RETURN coalesce(p.nickname, 'unknown'), head(p.tags), "
        "properties(p), size(p.tags), toBoolean(p.enabled), toBooleanOrNull(p.enabled), toFloat(p.rating), "
        "toFloatOrNull(p.rating), toInteger(p.age), toIntegerOrNull(p.age), type(r)"
    )


def test_scalar_function_builders_coerce_python_values_to_expressions() -> None:
    statement = match(PERSON).returning(
        coalesce(PERSON["nickname"], "unknown"),
        coalesce(PERSON["nickname"], PERSON["display_name"], "unknown"),
        size(list_(1, 2)),
        to_integer("42"),
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) RETURN coalesce(p.nickname, 'unknown'), "
        "coalesce(p.nickname, p.display_name, 'unknown'), size([1, 2]), toInteger('42')"
    )


@pytest.mark.parametrize(
    "builder",
    [
        coalesce,
        head,
        properties,
        size,
        to_boolean,
        to_boolean_or_null,
        to_float,
        to_float_or_null,
        to_integer,
        to_integer_or_null,
        type_,
    ],
)
def test_a_scalar_function_argument_name_is_resolved(builder) -> None:
    with pytest.raises(DslError, match="not bound"):
        returning(builder(name("missing"))).build()


@pytest.mark.parametrize(
    ("expression", "rendered"),
    [
        (type_(PERSON), "type(p)"),
        (head(PERSON), "head(p)"),
        (properties(1), "properties(1)"),
        (size(PERSON), "size(p)"),
    ],
)
def test_scalar_function_builders_do_not_check_the_value_kind(expression, rendered) -> None:
    scope = Scope.root().with_bound(("p",))
    writer = CypherWriter()
    expression.build_cypher(scope, writer)
    assert writer.finish().render() == rendered


def test_fn_still_renders_an_arity_for_a_scalar_function_name() -> None:
    writer = CypherWriter()
    fn("head", 1, 2).build_cypher(Scope.root(), writer)
    assert writer.finish().render() == "head(1, 2)"


def test_a_qualified_function_renders_each_segment() -> None:
    statement = returning(fn("date.truncate", lit("day"), lit("2020-01-01")))

    assert RENDERER.render(statement).cypher == "RETURN date.truncate('day', '2020-01-01')"


def test_a_function_walks_structured_arguments() -> None:
    statement = returning(size(list_(1, 2)), fn("keys", map_({"k": 3})))

    assert RENDERER.render(statement).cypher == "RETURN size([1, 2]), keys({k: 3})"


def test_an_unknown_function_argument_name_is_resolved() -> None:
    with pytest.raises(DslError, match="not bound"):
        returning(fn("my.udf", name("missing"))).build()


def test_an_unqualified_path_builder_enforces_its_arity_through_fn() -> None:
    with pytest.raises(DslError, match="takes exactly one argument, but none were given"):
        fn("NoDeS")
    with pytest.raises(DslError, match="takes exactly one argument, but 2 were given"):
        fn("relationships", 1, 2)
    with pytest.raises(DslError, match="takes exactly one argument, but 2 were given"):
        fn("LENGTH", 1, 2)

    assert RENDERER.render(returning(fn("NODES", param("path")))).cypher == "RETURN NODES($path)"


def test_a_qualified_lookalike_keeps_its_arguments_without_built_in_arity() -> None:
    invocation = fn("custom.nodes", lit(1), lit(2))

    assert invocation.function_name == ("custom", "nodes")
    assert len(invocation.arguments) == 2
    assert fn("custom.length").arguments == ()


def test_a_star_is_reserved_for_the_count_form() -> None:
    with pytest.raises(DslError, match="asterisk"):
        fn("custom.fn", asterisk())
    with pytest.raises(DslError, match="asterisk"):
        fn("nodes", asterisk())
    with pytest.raises(DslError, match="asterisk"):
        fn("count", asterisk(), 1)
    with pytest.raises(DslError, match="asterisk"):
        element_id(asterisk())

    assert RENDERER.render(returning(count(asterisk()))).cypher == "RETURN count(*)"


def test_a_star_cannot_be_a_counted_distinct_value() -> None:
    with pytest.raises(DslError, match="DISTINCT"):
        count(asterisk(), distinct=True)


def test_raw_text_passes_through_unchanged() -> None:
    statement = match(PERSON).returning(raw("p.uid + coalesce(p.rank, 0)").alias("points"))

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) RETURN p.uid + coalesce(p.rank, 0) AS points")


def test_raw_is_grouped_as_the_weakest_operand() -> None:
    statement = with_(
        lit(True).alias("a"), lit(False).alias("b"), lit(True).alias("c"), lit(False).alias("d")
    ).returning(raw("a OR b") == raw("c AND d"))

    assert RENDERER.render(statement).cypher == (
        "WITH true AS a, false AS b, true AS c, false AS d RETURN (a OR b) = (c AND d)"
    )


def test_raw_rejects_empty_text() -> None:
    with pytest.raises(DslError, match="non-empty"):
        raw("   ")


def test_a_string_key_is_a_property_and_any_expression_key_is_a_subscript() -> None:
    statement = with_(map_({"uid": 1, "inner": {"x": 1}}).alias("r"), lit([1, 2]).alias("xs")).returning(
        name("r")["uid"],
        name("r")[param("key")],
        name("xs")[0],
        name("r")[param("key")]["inner"],
    )

    assert RENDERER.render(statement).cypher == (
        "WITH {uid: 1, inner: {x: 1}} AS r, [1, 2] AS xs RETURN r.uid, r[$key], xs[0], r[$key].inner"
    )
    assert RENDERER.render(statement).unbound_parameters == frozenset({"key"})


def test_a_list_comprehension_binds_its_element_only_inside_itself() -> None:
    statement = match(PERSON).returning(
        list_comprehension(
            name("x"),
            PERSON["tags"],
            where=name("x")["enabled"] == lit(True),
            result=name("x")["uid"],
        ).alias("uids")
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) RETURN [x IN p.tags WHERE x.enabled = true | x.uid] AS uids"
    )


def test_a_list_comprehension_without_filter_or_mapping_renders_both_omissions() -> None:
    statement = with_(lit([1, 2]).alias("xs")).returning(list_comprehension(name("x"), name("xs")))

    assert RENDERER.render(statement).cypher == "WITH [1, 2] AS xs RETURN [x IN xs]"


def test_a_pattern_comprehension_projects_a_result_for_each_match() -> None:
    c = node(name="c")
    team = node("Team", name="team")
    statement = match(c).returning(
        pattern_comprehension(
            c.relationship_to(team, "MAINTAINED_BY"),
            map_projection(team, properties=("id", "name")),
        ).alias("teams")
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (c) RETURN [(c)-[:MAINTAINED_BY]->(team:Team) | team{.`id`, .`name`}] AS teams"
    )


def test_a_pattern_comprehension_filters_and_reads_the_enclosing_scope() -> None:
    person = node("Person", name="p")
    friend = node("Person", name="f")
    statement = match(person).returning(
        pattern_comprehension(
            person.relationship_to(friend, "KNOWS"),
            friend["name"],
            where=friend["age"] > person["age"] - 10,
        ).alias("names")
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) RETURN [(p:Person)-[:KNOWS]->(f:Person) WHERE f.age > p.age - 10 | f.`name`] AS `names`"
    )


def test_a_pattern_comprehension_accepts_a_named_path_with_an_inline_predicate() -> None:
    c = node(name="c")
    superior = node("Person", name="s", predicate=has_label(name("s"), "Manager"))
    path = name("p")
    statement = match(c).returning(
        pattern_comprehension(path_phrase(c.relationship_to(superior, "WORKS_FOR"), variable=path), path).alias("paths")
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (c) RETURN [p = (c)-[:WORKS_FOR]->(s:Person WHERE s:Manager) | p] AS `paths`"
    )


def test_a_pattern_comprehension_binds_its_pattern_names_only_inside_itself() -> None:
    person = node("Person", name="p")
    friend = node("Person", name="f")
    expression = pattern_comprehension(person.relationship_to(friend, "KNOWS"), friend["name"])
    statement = with_(expression.alias("names")).returning(name("f"))

    with pytest.raises(DslError, match="Name 'f' is not bound"):
        statement.build()


def test_a_pattern_comprehension_renders_an_explicit_none_result_as_null() -> None:
    c = node(name="c")
    statement = match(c).returning(
        pattern_comprehension(c.relationship_to(node("Team", name="team"), "MAINTAINED_BY"), None)
    )

    assert RENDERER.render(statement).cypher == ("MATCH (c) RETURN [(c)-[:MAINTAINED_BY]->(team:Team) | null]")


def test_a_pattern_comprehension_rejects_an_undefined_name_in_its_result() -> None:
    c = node(name="c")
    statement = returning(
        pattern_comprehension(c.relationship_to(node("Team", name="team"), "MAINTAINED_BY"), name("missing"))
    )

    with pytest.raises(DslError, match="Name 'missing' is not bound"):
        statement.build()


def test_a_pattern_comprehension_shares_parameter_state_with_the_enclosing_statement() -> None:
    person = node("Person", name="p")
    friend = node("Person", name="f")
    expression = pattern_comprehension(
        person.relationship_to(friend, "KNOWS", properties={"since": param("since")}),
        concat(friend["name"], param("suffix")),
        where=friend["age"] > param("min_age", 30),
    )

    rendered = RENDERER.render(match(person).returning(expression.alias("names")))

    assert rendered.cypher == (
        "MATCH (p:Person) RETURN [(p:Person)-[:KNOWS {since: $since}]->(f:Person) "
        "WHERE f.age > $min_age | f.`name` || $suffix] AS `names`"
    )
    assert rendered.parameters == {"min_age": 30}
    assert rendered.unbound_parameters == frozenset({"since", "suffix"})


def test_a_pattern_comprehension_contributes_no_reads_to_its_enclosing_frame() -> None:
    c = node(name="c")
    team = node("Team", name="team")
    expression = pattern_comprehension(
        c.relationship_to(team, "MAINTAINED_BY"),
        map_projection(team, properties=("id",)),
    )
    scope = Scope.root().with_bound(("c", "team"))
    writer = CypherWriter()

    assert expression.build_cypher(scope, writer) is scope
    assert writer.reads == frozenset()


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"pattern": name("c"), "result": name("c")}, "pattern element"),
        ({"pattern": node(name="c"), "result": node(name="team")}, "expression as the result"),
        ({"pattern": node(name="c"), "result": name("c"), "where": lit(1)}, "must be a condition"),
    ],
)
def test_a_pattern_comprehension_rejects_an_ast_input_it_cannot_render(kwargs, message) -> None:
    with pytest.raises(DslError, match=message):
        PatternComprehension(**kwargs)


def test_reduce_binds_both_names_only_in_the_combining_expression() -> None:
    statement = with_(lit([1, 2]).alias("xs")).returning(
        reduce(
            name("total"),
            0,
            name("n"),
            name("xs"),
            coalesce(name("total"), name("n")),
        ).alias("sum")
    )

    assert RENDERER.render(statement).cypher == (
        "WITH [1, 2] AS xs RETURN reduce(total = 0, n IN xs | coalesce(total, n)) AS sum"
    )


def test_quantified_list_predicates_render_their_quantifier() -> None:
    statement = (
        match(PERSON)
        .where(
            all_(name("x"), PERSON["tags"], name("x")["enabled"])
            & any_(name("x"), PERSON["tags"], name("x")["enabled"])
            & none(name("x"), PERSON["tags"], name("x")["enabled"])
            & single(name("x"), PERSON["tags"], name("x")["enabled"])
        )
        .returning("p")
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) WHERE all(x IN p.tags WHERE x.enabled) AND any(x IN p.tags WHERE x.enabled) "
        "AND none(x IN p.tags WHERE x.enabled) AND single(x IN p.tags WHERE x.enabled) RETURN p"
    )


@pytest.mark.parametrize(
    ("expression", "local_name"),
    [
        (list_comprehension(name("x"), lit([1]), result=name("x")), "x"),
        (reduce(name("total"), 0, name("n"), lit([1]), name("total")), "total"),
        (all_(name("x"), lit([1]), name("x")), "x"),
    ],
)
def test_a_local_name_does_not_escape_its_expression(expression, local_name) -> None:
    statement = with_(expression.alias("value")).returning(name(local_name))

    with pytest.raises(DslError, match=f"Name '{local_name}' is not bound"):
        statement.build()


def test_a_local_expression_still_rejects_an_undefined_name() -> None:
    statement = returning(list_comprehension(name("x"), lit([1]), result=name("missing")))

    with pytest.raises(DslError, match="Name 'missing' is not bound"):
        statement.build()


def test_an_expression_returns_the_scope_it_was_built_under() -> None:
    scope = Scope.root()
    expression = list_comprehension(name("x"), lit([1]), result=name("x"))

    assert expression.build_cypher(scope, CypherWriter()) is scope
    assert scope.visible() == ()


def test_a_distinct_with_filter_lets_a_comprehension_rebind_a_masked_name() -> None:
    statement = (
        match(PERSON)
        .with_(PERSON["uid"].alias("uid"))
        .distinct()
        .where(list_comprehension(name("p"), lit([1, 2]), result=name("p")) == param("expected_list"))
        .returning(name("uid"))
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) WITH DISTINCT p.uid AS uid WHERE [p IN [1, 2] | p] = $expected_list RETURN uid"
    )


def test_a_distinct_with_filter_still_masks_an_input_name() -> None:
    statement = (
        match(PERSON)
        .with_(PERSON["uid"].alias("uid"))
        .distinct()
        .where(name("p") == param("expected"))
        .returning(name("uid"))
    )

    with pytest.raises(DslError, match="masked"):
        statement.build()


def test_case_renders_every_branch_and_its_optional_fallback() -> None:
    statement = match(PERSON).returning(
        case(
            case_when(PERSON["age"] < 18, "minor"),
            case_when(PERSON["age"] < 65, "adult"),
            else_="senior",
        ).alias("band"),
        case(case_when(PERSON["age"] < 18, "minor")).alias("strict"),
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) RETURN "
        "CASE WHEN p.age < 18 THEN 'minor' WHEN p.age < 65 THEN 'adult' ELSE 'senior' END AS band, "
        "CASE WHEN p.age < 18 THEN 'minor' END AS strict"
    )


def test_a_case_expression_is_an_atom_when_it_composes() -> None:
    statement = match(PERSON).returning(
        case(case_when(PERSON["age"] < 18, lit(True)), else_=PERSON["age"] > 65) == lit(True)
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) RETURN CASE WHEN p.age < 18 THEN true ELSE p.age > 65 END = true"
    )


def test_a_map_projection_renders_selectors_entries_and_all_properties() -> None:
    statement = match(PERSON).returning(
        map_projection(PERSON, properties=["uid", "e-mail"], entries={"total": 1}, all_properties=True)
    )

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) RETURN p{.*, .uid, .`e-mail`, total: 1}")


def test_a_type_predicate_renders_its_type_name_and_nullability() -> None:
    statement = match(PERSON).returning(
        is_type(PERSON["age"], "INTEGER"),
        is_not_type(PERSON["born"], "DATE", not_null=True),
        is_type(PERSON["age"] == 1, "BOOLEAN"),
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) RETURN p.age IS :: INTEGER, p.born IS NOT :: DATE NOT NULL, (p.age = 1) IS :: BOOLEAN"
    )


def test_a_type_name_outside_the_simple_names_is_rejected() -> None:
    with pytest.raises(DslError, match="not a simple type name"):
        is_type(PERSON["tags"], "STRING LIST")


def test_a_contextual_subquery_expression_composes_as_a_case_branch() -> None:
    statement = match(PERSON).returning(
        case(case_when(count_subquery(match(node(name="p"))) > 0, 1), else_=0).alias("flag")
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) RETURN CASE WHEN COUNT { MATCH (p) } > 0 THEN 1 ELSE 0 END AS flag"
    )


def test_a_comprehension_source_may_be_a_contextual_subquery() -> None:
    statement = match(PERSON).returning(
        list_comprehension(name("d"), collect_subquery(match(node(name="p")).returning(name("p")))).alias("counts")
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) RETURN [d IN COLLECT { MATCH (p) RETURN p }] AS counts"
    )


def test_pagination_is_owned_by_its_projection_clause() -> None:
    statement = match(PERSON).returning(PERSON["uid"]).skip(10).limit(5)

    assert RENDERER.render(statement).cypher == "MATCH (p:Person) RETURN p.uid SKIP 10 LIMIT 5"


def test_pagination_precedes_the_filter_of_its_with_clause() -> None:
    statement = (
        match(PERSON)
        .with_(PERSON["uid"].alias("uid"))
        .skip(1)
        .limit(2)
        .where(name("uid") == "x")
        .returning(name("uid"))
    )

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) WITH p.uid AS uid SKIP 1 LIMIT 2 WHERE uid = 'x' RETURN uid"
    )


@pytest.mark.parametrize(
    ("keyword", "value"),
    [("SKIP", "10"), ("LIMIT", 1.5), ("LIMIT", True)],
)
def test_a_non_integer_pagination_literal_is_rejected(keyword, value) -> None:
    statement = match(PERSON).returning(PERSON["uid"])

    with pytest.raises(DslError, match=f"{keyword} requires an integer literal"):
        statement.skip(value) if keyword == "SKIP" else statement.limit(value)


def test_pagination_is_checked_by_the_clause_that_owns_it() -> None:
    with pytest.raises(DslError, match="LIMIT requires an integer literal"):
        returning(lit(1)).limit("10")


def test_pagination_modifiers_share_one_indented_line_when_pretty_output_breaks() -> None:
    statement = (
        match(PERSON)
        .returning(
            PERSON["first_name"],
            PERSON["last_name"],
            PERSON["email"],
            PERSON["uid"],
            PERSON["rating"],
            PERSON["city"],
            PERSON["country"],
            PERSON["postcode"],
        )
        .skip(10)
        .limit(5)
    )

    assert PRETTY.render(statement).cypher == (
        "MATCH (p:Person)\n"
        "RETURN p.first_name, p.last_name, p.email, p.uid, p.rating, p.city, p.country, p.postcode\n"
        "  SKIP 10 LIMIT 5"
    )


def test_a_bare_raw_with_item_leaves_later_names_unknown() -> None:
    statement = with_(raw("1 AS x")).returning(name("x"))

    assert RENDERER.render(statement).cypher == "WITH 1 AS x RETURN x"


def test_an_opaque_with_keeps_its_known_structured_names() -> None:
    rendered = (
        match(PERSON)
        .with_(PERSON["uid"].alias("uid"), raw("1 AS extra"))
        .distinct()
        .returning(name("uid"), name("extra"))
    )

    assert RENDERER.render(rendered).cypher == (
        "MATCH (p:Person) WITH DISTINCT p.uid AS uid, 1 AS extra RETURN uid, extra"
    )


def test_a_distinct_with_raw_reprojection_does_not_mask_the_projected_name() -> None:
    statement = match(PERSON).with_(raw("p")).distinct().where(PERSON["uid"] == param("uid")).returning(name("p"))

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) WITH DISTINCT p WHERE p.uid = $uid RETURN p")

    aliased = match(PERSON).with_(raw("p AS p")).distinct().where(PERSON["uid"] == param("uid")).returning(name("p"))

    assert RENDERER.render(aliased).cypher == ("MATCH (p:Person) WITH DISTINCT p AS p WHERE p.uid = $uid RETURN p")


def test_a_structured_with_after_an_opaque_one_is_lexical_again() -> None:
    statement = with_(raw("1 AS x")).with_(lit(1).alias("y")).returning(name("y"))

    assert RENDERER.render(statement).cypher == "WITH 1 AS x WITH 1 AS y RETURN y"

    with pytest.raises(DslError, match="Name 'x' is not bound"):
        with_(raw("1 AS x")).with_(lit(1).alias("y")).returning(name("x")).build()


def test_a_structured_distinct_with_after_an_opaque_one_masks_a_dropped_name() -> None:
    statement = (
        match(PERSON)
        .with_(PERSON["uid"].alias("uid"), raw("1 AS extra"))
        .distinct()
        .with_(lit(1).alias("other"))
        .distinct()
        .where(name("uid") == param("uid"))
        .returning(name("other"))
    )

    with pytest.raises(DslError, match="Name 'uid' is masked"):
        statement.build()


def test_the_with_clause_keeps_its_positional_filter_argument() -> None:
    statement = Builder(
        (
            WithClause((lit(1).alias("a"),), False, Where(condition(True))),
            ReturnClause((name("a"),)),
        )
    )

    assert RENDERER.render(statement).cypher == "WITH 1 AS a WHERE true RETURN a"


def test_a_non_boolean_literal_case_predicate_is_rejected() -> None:
    with pytest.raises(DslError, match="predicate must be a boolean"):
        case_when(42, "minor")


def test_a_non_boolean_literal_quantifier_predicate_is_rejected() -> None:
    with pytest.raises(DslError, match="predicate must be a boolean"):
        all_(name("x"), name("xs"), 42)


def test_a_boolean_operation_rejects_a_non_boolean_literal_operand() -> None:
    with pytest.raises(DslError, match="predicate must be a boolean"):
        lit(1) & lit(True)
    with pytest.raises(DslError, match="predicate must be a boolean"):
        lit(True) | lit(2)


def test_a_case_needs_a_branch_and_a_map_projection_needs_a_selector() -> None:
    with pytest.raises(DslError, match="at least one WHEN"):
        case()
    with pytest.raises(DslError, match="at least one selector"):
        map_projection(PERSON)


def test_a_reduce_fold_cannot_bind_one_name_twice() -> None:
    with pytest.raises(DslError, match="two different names"):
        reduce(name("total"), 0, name("total"), lit([1]), name("total"))


def test_a_comprehension_binding_must_be_a_variable() -> None:
    with pytest.raises(DslError, match="Use name"):
        list_comprehension("x", lit([1]))


def test_an_alias_cannot_be_an_expression_operand() -> None:
    with pytest.raises(DslError, match="alias is a projection"):
        list_(name("x").alias("y"))
    with pytest.raises(DslError, match="alias is a projection"):
        map_({"k": name("x").alias("y")})


def test_a_case_branch_value_cannot_be_a_star() -> None:
    with pytest.raises(DslError, match="asterisk"):
        case_when(lit(True), asterisk())


def test_a_star_is_not_a_predicate() -> None:
    with pytest.raises(DslError, match="asterisk"):
        condition(asterisk())
