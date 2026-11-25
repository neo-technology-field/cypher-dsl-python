"""End-to-end tests for procedure calls, their yields, filter and transaction modifiers."""

from __future__ import annotations

import pytest

from cypher_dsl import (
    Configuration,
    DslError,
    InvalidClauseOrderError,
    Renderer,
    SubqueryCallClause,
    call,
    call_procedure,
    create,
    lit,
    match,
    name,
    node,
    optional_call,
    optional_call_procedure,
    param,
    with_,
)

RENDERER = Renderer.get(Configuration(server_version="5.26"))
PRETTY = Renderer.get(Configuration(server_version="5.26", pretty_print=True))

PERSON = node("Person", name="p")


def test_a_yield_less_call_renders_empty_parentheses() -> None:
    assert RENDERER.render(call_procedure("db.labels")).cypher == "CALL db.labels()"


def test_an_optional_call_renders_its_arguments_in_order() -> None:
    rendered = RENDERER.render(optional_call_procedure("apoc.neighbors.tohop", param("p"), "KNOWS>", 1))

    assert rendered.cypher == "OPTIONAL CALL apoc.neighbors.tohop($p, 'KNOWS>', 1)"
    assert rendered.parameters == {}
    assert rendered.unbound_parameters == frozenset({"p"})


def test_procedure_name_segments_and_yields_are_quoted_structurally() -> None:
    statement = call_procedure("db.my-labels").yielding("row").returning("row")

    assert RENDERER.render(statement).cypher == "CALL db.`my-labels`() YIELD `row` RETURN `row`"


def test_yield_items_render_plain_and_aliased_in_one_list() -> None:
    statement = (
        call_procedure("db.propertyKeys")
        .yielding("propertyKey", name("prop").alias("other"))
        .returning("propertyKey", "other")
    )

    assert RENDERER.render(statement).cypher == (
        "CALL db.propertyKeys() YIELD propertyKey, prop AS other RETURN propertyKey, other"
    )


def test_a_yield_alias_is_readable_by_the_attached_filter() -> None:
    statement = (
        call_procedure("db.propertyKeys")
        .yielding(name("propertyKey").alias("prop"))
        .where(name("prop") == "name")
        .returning("prop")
    )

    assert RENDERER.render(statement).cypher == (
        "CALL db.propertyKeys() YIELD propertyKey AS prop WHERE prop = 'name' RETURN prop"
    )


def test_a_yield_alias_is_not_readable_by_the_arguments() -> None:
    builder = call_procedure("db.propertyKeys", name("prop")).yielding(name("propertyKey").alias("prop"))

    with pytest.raises(DslError, match="not bound"):
        builder.returning("prop").build()


def test_an_aliased_yield_binds_the_alias_not_the_column() -> None:
    builder = call_procedure("db.propertyKeys").yielding(name("propertyKey").alias("prop"))

    assert RENDERER.render(builder.returning("prop")).cypher == (
        "CALL db.propertyKeys() YIELD propertyKey AS prop RETURN prop"
    )
    with pytest.raises(DslError, match="not bound"):
        builder.returning("propertyKey").build()


def test_the_filter_sees_outer_names_and_yielded_names() -> None:
    statement = (
        with_(lit(1).alias("one"))
        .call_procedure("db.propertyKeys")
        .yielding(name("propertyKey").alias("prop"))
        .where((name("prop") == "name") & (name("one") == 1))
        .returning("prop")
    )

    assert RENDERER.render(statement).cypher == (
        "WITH 1 AS one CALL db.propertyKeys() YIELD propertyKey AS prop WHERE prop = 'name' AND one = 1 RETURN prop"
    )


def test_a_filter_without_yields_is_rejected() -> None:
    with pytest.raises(DslError, match="filters YIELD output"):
        call_procedure("db.labels").where(name("label") == "Person")


def test_yielding_requires_a_procedure_call_owner_and_an_item() -> None:
    with pytest.raises(InvalidClauseOrderError, match="must immediately follow the procedure call"):
        match(PERSON).yielding("label")
    with pytest.raises(DslError, match="at least one item"):
        call_procedure("db.labels").yielding()


def test_a_yielded_name_the_outer_query_holds_is_rejected() -> None:
    with pytest.raises(DslError, match="already holds"):
        with_(lit(1).alias("label")).call_procedure("db.labels").yielding("label").returning("label").build()


def test_yielded_names_reach_a_following_return() -> None:
    statement = with_(lit(1).alias("one")).call_procedure("db.labels").yielding("label").returning("label")

    assert RENDERER.render(statement).cypher == "WITH 1 AS one CALL db.labels() YIELD `label` RETURN `label`"


def test_a_yielded_call_cannot_end_a_statement() -> None:
    with pytest.raises(DslError, match="RETURN"):
        call_procedure("db.labels").yielding("label").build()


def test_optional_procedure_calls_record_their_capability() -> None:
    statement = optional_call_procedure("db.labels").build()

    assert [(requirement.capability, requirement.minimum_version) for requirement in statement.requirements] == [
        ("OPTIONAL CALL", (5, 24))
    ]


def test_a_plain_procedure_call_records_no_capability() -> None:
    assert call_procedure("db.labels").build().requirements == ()


def test_in_transactions_renders_the_modifier_with_a_row_count() -> None:
    body = create(node("Clone", properties={"uid": PERSON["uid"]}))
    statement = match(PERSON).call(body, imports=("p",), in_transactions=1000).returning(PERSON)

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) CALL (p) { CREATE (:Clone {uid: p.uid}) } IN TRANSACTIONS OF 1000 ROWS RETURN p"
    )


def test_in_transactions_renders_the_bare_modifier_for_true() -> None:
    body = create(node("Clone"))
    statement = match(PERSON).call(body, imports=("p",), in_transactions=True).returning(PERSON)

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) CALL (p) { CREATE (:Clone) } IN TRANSACTIONS RETURN p"
    )


def test_in_transactions_accepts_a_row_count_parameter() -> None:
    body = create(node("Clone"))
    statement = match(PERSON).call(body, imports=("p",), in_transactions=param("rows")).returning(PERSON)

    rendered = RENDERER.render(statement)

    assert rendered.cypher.endswith("IN TRANSACTIONS OF $rows ROWS RETURN p")
    assert rendered.unbound_parameters == frozenset({"rows"})


def test_in_transactions_records_its_capability() -> None:
    statement = match(PERSON).call(create(node("Clone")), in_transactions=5).build()

    assert [(requirement.capability, requirement.minimum_version) for requirement in statement.requirements] == [
        ("IN TRANSACTIONS", (4, 4))
    ]


def test_the_scoped_call_factories_forward_in_transactions() -> None:
    body = create(node("Clone"))

    plain = call(body, in_transactions=1000).returning(lit(1).alias("one"))
    optional = optional_call(body, in_transactions=1000).returning(lit(1).alias("one"))

    assert RENDERER.render(plain).cypher == ("CALL () { CREATE (:Clone) } IN TRANSACTIONS OF 1000 ROWS RETURN 1 AS one")
    assert RENDERER.render(optional).cypher == (
        "OPTIONAL CALL () { CREATE (:Clone) } IN TRANSACTIONS OF 1000 ROWS RETURN 1 AS one"
    )


def test_in_transactions_leaves_the_evaluated_row_count_to_neo4j() -> None:
    body = create(node("Clone"))

    for rows, rendered_rows in ((0, "0"), (-1, "-1"), (lit("many"), "'many'")):
        statement = match(PERSON).call(body, in_transactions=rows).returning(PERSON)
        assert RENDERER.render(statement).cypher == (
            f"MATCH (p:Person) CALL () {{ CREATE (:Clone) }} IN TRANSACTIONS OF {rendered_rows} ROWS RETURN p"
        )


def test_of_rows_requires_the_transaction_modifier_and_an_operand() -> None:
    body = create(node("Clone")).build()

    with pytest.raises(DslError, match="belongs to IN TRANSACTIONS"):
        SubqueryCallClause(body, of_rows=lit(2))
    with pytest.raises(DslError, match="alias is a projection"):
        match(PERSON).call(create(node("Clone")), in_transactions=lit(2).alias("rows"))


def test_the_row_operand_is_built_after_the_call_body() -> None:
    body = create(node("Clone", properties={"uid": param("body", 1)}))
    statement = match(PERSON).call(body, imports=("p",), in_transactions=param("rows", 1000)).returning(PERSON)

    assert list(statement.build().parameters) == ["body", "rows"]


def test_a_call_body_ending_in_a_write_is_a_unit_subquery() -> None:
    body = create(node("Clone", properties={"uid": PERSON["uid"]}))
    statement = match(PERSON).call(body, imports=("p",)).returning(PERSON)

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) CALL (p) { CREATE (:Clone {uid: p.uid}) } RETURN p")


def test_a_call_body_references_an_imported_write_endpoint() -> None:
    body = create(PERSON.relationship_to(node("Event", name="e"), "SEEN"))
    statement = match(PERSON).call(body, imports=("p",)).returning(PERSON)

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) CALL (p) { CREATE (p)-[:SEEN]->(e:Event) } RETURN p")


def test_a_call_body_that_returns_no_name_exports_nothing() -> None:
    body = create(node("Clone"))
    statement = match(PERSON).call(body, imports=("p",)).returning(PERSON)

    assert RENDERER.render(statement).cypher == "MATCH (p:Person) CALL (p) { CREATE (:Clone) } RETURN p"


def test_a_short_pretty_call_keeps_its_filter_on_one_line() -> None:
    statement = (
        call_procedure("db.propertyKeys")
        .yielding(name("propertyKey").alias("prop"))
        .where(name("prop") == "name")
        .returning("prop")
    )

    assert PRETTY.render(statement).cypher == (
        "CALL db.propertyKeys() YIELD propertyKey AS prop WHERE prop = 'name' RETURN prop"
    )
