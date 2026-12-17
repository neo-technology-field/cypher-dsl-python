"""End-to-end tests for the InTransactions modifier on a CALL subquery."""

from __future__ import annotations

import pytest

from cypher_dsl import (
    AstNode,
    Configuration,
    ConflictingParameterError,
    DisjointBy,
    DslError,
    InTransactions,
    InvalidIdentifierError,
    Language,
    OnError,
    Renderer,
    Requirement,
    RetryOnError,
    Statement,
    SubqueryCallClause,
    UnsupportedFeatureError,
    asterisk,
    call,
    create,
    fn,
    lit,
    match,
    name,
    node,
    optional_call,
    param,
    unwind,
)

RENDERER = Renderer.get(Configuration(server_version="5.26"))
RETRY_RENDERER = Renderer.get(Configuration(server_version="2025.03"))
HINT_RENDERER = Renderer.get(Configuration(server_version="2026.06"))

PERSON = node("Person", name="p")


def _requirements(statement: Statement) -> list[tuple[str, tuple[int, ...]]]:
    return [(requirement.capability, requirement.minimum_version) for requirement in statement.requirements]


@pytest.mark.parametrize(
    ("modifier", "suffix"),
    [
        (None, ""),
        (InTransactions(), " IN TRANSACTIONS"),
        (InTransactions(rows=100), " IN TRANSACTIONS OF 100 ROWS"),
        (InTransactions(concurrency=True), " IN CONCURRENT TRANSACTIONS"),
        (InTransactions(concurrency=4), " IN 4 CONCURRENT TRANSACTIONS"),
        (InTransactions(rows=100, concurrency=True), " IN CONCURRENT TRANSACTIONS OF 100 ROWS"),
        (InTransactions(rows=100, concurrency=4), " IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS"),
        (InTransactions(concurrency=1), " IN 1 CONCURRENT TRANSACTIONS"),
        (InTransactions(rows=100, concurrency=False), " IN TRANSACTIONS OF 100 ROWS"),
    ],
)
def test_transaction_modifier_forms(modifier: InTransactions | None, suffix: str) -> None:
    """Each accepted form renders its own keyword sequence after the body."""
    statement = call(create(node("Clone")), in_transactions=modifier)

    assert RENDERER.render(statement).cypher == f"CALL () {{ CREATE (:Clone) }}{suffix}"


def test_call_entry_points_forward_the_modifier() -> None:
    """Every entry point puts the same modifier after the body and records its capability."""
    modifier = InTransactions(rows=100, concurrency=4)
    body = create(node("Clone"))
    transaction = ("IN TRANSACTIONS", (4, 4))
    optional = ("OPTIONAL CALL", (5, 24))

    root = call(body, in_transactions=modifier).build()
    root_optional = optional_call(body, in_transactions=modifier).build()
    chained = match(PERSON).call(body, imports=("p",), in_transactions=modifier).returning(PERSON).build()
    chained_optional = (
        match(PERSON).optional_call(body, imports=("p",), in_transactions=modifier).returning(PERSON).build()
    )

    assert RENDERER.render(root).cypher == ("CALL () { CREATE (:Clone) } IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS")
    assert RENDERER.render(root_optional).cypher == (
        "OPTIONAL CALL () { CREATE (:Clone) } IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS"
    )
    assert RENDERER.render(chained).cypher == (
        "MATCH (p:Person) CALL (p) { CREATE (:Clone) } IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS RETURN p"
    )
    assert RENDERER.render(chained_optional).cypher == (
        "MATCH (p:Person) OPTIONAL CALL (p) { CREATE (:Clone) } IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS RETURN p"
    )
    assert _requirements(root) == [transaction]
    assert _requirements(root_optional) == [optional, transaction]
    assert _requirements(chained) == [transaction]
    assert _requirements(chained_optional) == [optional, transaction]


def test_transaction_parameters_follow_text_order() -> None:
    """The body binds first, then the concurrency operand, then the row operand."""
    body = create(node("Clone", properties={"uid": param("body", 1)}))
    modifier = InTransactions(rows=param("batch"), concurrency=param("workers", 4))
    statement = match(PERSON).call(body, imports=("p",), in_transactions=modifier).returning(PERSON)

    rendered = RENDERER.render(statement)

    assert rendered.cypher == (
        "MATCH (p:Person) CALL (p) { CREATE (:Clone {uid: $body}) } "
        "IN $workers CONCURRENT TRANSACTIONS OF $batch ROWS RETURN p"
    )
    assert list(rendered.parameters.items()) == [("body", 1), ("workers", 4)]
    assert rendered.unbound_parameters == frozenset({"batch"})


def test_all_bound_transaction_parameters_follow_text_order() -> None:
    """A fully bound modifier records the body, the count and the row count in that order."""
    body = create(node("Clone", properties={"uid": param("body", 1)}))
    modifier = InTransactions(rows=param("batch", 100), concurrency=param("workers", 4))
    statement = match(PERSON).call(body, imports=("p",), in_transactions=modifier).returning(PERSON)

    rendered = RENDERER.render(statement)

    assert list(rendered.parameters) == ["body", "workers", "batch"]
    assert rendered.unbound_parameters == frozenset()


def test_a_transaction_operand_does_not_read_a_body_name() -> None:
    """The modifier is written outside the body, so it does not see a name the body binds."""
    body_name = (
        match(PERSON)
        .call(
            unwind(fn("range", 1, 10), name("item")).create(node("Clone")),
            imports=("p",),
            in_transactions=InTransactions(rows=name("item")),
        )
        .returning(PERSON)
    )

    with pytest.raises(DslError, match="Name 'item' is not bound"):
        body_name.build()


def test_a_concurrency_binding_conflicts_with_the_body() -> None:
    """One parameter name shares one binding across the body and the modifier."""
    body = create(node("Clone", properties={"uid": param("workers", 1)}))
    statement = (
        match(PERSON)
        .call(body, imports=("p",), in_transactions=InTransactions(concurrency=param("workers", 4)))
        .returning(PERSON)
    )

    with pytest.raises(ConflictingParameterError):
        RENDERER.render(statement)


@pytest.mark.parametrize("legacy", [True, False, 100])
def test_legacy_transaction_arguments_are_rejected(legacy: bool | int) -> None:
    """The replaced argument names the replacement in the message, wherever it is passed."""
    body = create(node("Clone"))

    with pytest.raises(DslError, match="InTransactions"):
        call(body, in_transactions=legacy)  # type: ignore[arg-type]
    with pytest.raises(DslError, match="InTransactions"):
        SubqueryCallClause(body, in_transactions=legacy)  # type: ignore[arg-type]


def test_transaction_operands_cannot_be_aliases() -> None:
    """An operand position takes the expression, not a projection with a name."""
    aliased = lit(2).alias("n")

    with pytest.raises(DslError, match="alias is a projection"):
        InTransactions(rows=aliased)
    with pytest.raises(DslError, match="alias is a projection"):
        InTransactions(concurrency=aliased)


def test_transaction_operands_reject_a_bare_asterisk() -> None:
    """A projection asterisk is not a value."""
    with pytest.raises(DslError, match="rows takes a value expression"):
        InTransactions(rows=asterisk())
    with pytest.raises(DslError, match="concurrency takes a value expression"):
        InTransactions(concurrency=asterisk())
    with pytest.raises(DslError, match="for_seconds takes a value expression"):
        RetryOnError(for_seconds=asterisk())


def test_error_policy_rendering() -> None:
    """Each error policy writes its own clause, and the operands bind in text order."""
    body = create(node("Clone"))
    simple_policies = [
        (OnError.CONTINUE, "ON ERROR CONTINUE"),
        (OnError.BREAK, "ON ERROR BREAK"),
        (OnError.FAIL, "ON ERROR FAIL"),
    ]
    retry_policies = [
        (InTransactions(on_error=RetryOnError()), "ON ERROR RETRY"),
        (InTransactions(on_error=RetryOnError(for_seconds=2.5)), "ON ERROR RETRY FOR 2.5 SECONDS"),
        (InTransactions(on_error=RetryOnError(then=OnError.BREAK)), "ON ERROR RETRY THEN BREAK"),
        (
            InTransactions(on_error=RetryOnError(for_seconds=param("seconds"), then=OnError.CONTINUE)),
            "ON ERROR RETRY FOR $seconds SECONDS THEN CONTINUE",
        ),
    ]

    for policy, clause in simple_policies:
        rendered = RENDERER.render(call(body, in_transactions=InTransactions(on_error=policy)))
        assert rendered.cypher == f"CALL () {{ CREATE (:Clone) }} IN TRANSACTIONS {clause}"

    for modifier, clause in retry_policies:
        rendered = RETRY_RENDERER.render(call(body, in_transactions=modifier))
        assert rendered.cypher == f"CALL () {{ CREATE (:Clone) }} IN TRANSACTIONS {clause}"

    bound = InTransactions(
        rows=param("batch", 100),
        concurrency=param("workers", 4),
        on_error=RetryOnError(for_seconds=param("seconds", 3), then=OnError.CONTINUE),
    )
    rendered = RETRY_RENDERER.render(call(body, in_transactions=bound))

    assert list(rendered.parameters) == ["workers", "batch", "seconds"]

    with pytest.raises(DslError, match="alias is a projection"):
        RetryOnError(for_seconds=lit(2.5).alias("seconds"))
    with pytest.raises(DslError, match="on_error takes an OnError or a RetryOnError"):
        InTransactions(on_error="CONTINUE")  # type: ignore[arg-type]
    with pytest.raises(DslError, match="then takes an OnError"):
        RetryOnError(then="BREAK")  # type: ignore[arg-type]


def test_the_retry_policy_is_an_immutable_value_outside_the_tree() -> None:
    """The retry options are immutable, are not AST nodes, and expose only their duration operand."""
    seconds = param("seconds", 3)
    retry = RetryOnError(for_seconds=seconds, then=OnError.BREAK)
    modifier = InTransactions(rows=100, on_error=retry)

    with pytest.raises(AttributeError):
        retry.then = OnError.FAIL
    assert not isinstance(retry, AstNode)
    assert retry == retry
    assert retry != RetryOnError(for_seconds=seconds, then=OnError.BREAK)

    operands = modifier.children
    assert operands[0] is modifier.rows
    assert operands[1] is seconds


def test_retry_release_floor_does_not_pin_a_language() -> None:
    """The retry floor is a release, so the prefix stays absent unless the caller pins one."""
    statement = call(create(node("Clone")), in_transactions=InTransactions(on_error=RetryOnError())).build()

    for version in ("5.26", "2025.02"):
        with pytest.raises(UnsupportedFeatureError, match=r"ON ERROR RETRY requires Neo4j 2025\.03"):
            Renderer.get(Configuration(server_version=version)).render(statement)

    automatic = Renderer.get(Configuration(server_version="2025.03")).render(statement)
    pinned = Renderer.get(Configuration(server_version="2025.03", language=Language.CYPHER_5)).render(statement)

    assert automatic.cypher == "CALL () { CREATE (:Clone) } IN TRANSACTIONS ON ERROR RETRY"
    assert pinned.cypher == "CYPHER 5 CALL () { CREATE (:Clone) } IN TRANSACTIONS ON ERROR RETRY"

    simple = call(
        create(node("Clone")),
        in_transactions=InTransactions(on_error=OnError.BREAK, report_status="batchStatus"),
    ).returning(name("batchStatus"))

    assert RENDERER.render(simple).cypher == (
        "CALL () { CREATE (:Clone) } IN TRANSACTIONS ON ERROR BREAK REPORT STATUS AS batchStatus RETURN batchStatus"
    )


def test_reporting_requires_a_non_failing_policy() -> None:
    """A reported status needs a policy that reports a failed batch without failing the call."""
    body = create(node("Clone"))

    for policy in (None, OnError.FAIL, RetryOnError(), RetryOnError(then=OnError.FAIL)):
        with pytest.raises(DslError) as raised:
            InTransactions(report_status="batchStatus", on_error=policy)
        message = str(raised.value)
        assert "REPORT STATUS" in message
        assert "CONTINUE" in message
        assert "BREAK" in message

    for policy, rendered_policy in (
        (OnError.CONTINUE, "ON ERROR CONTINUE"),
        (OnError.BREAK, "ON ERROR BREAK"),
        (RetryOnError(then=OnError.CONTINUE), "ON ERROR RETRY THEN CONTINUE"),
        (RetryOnError(then=OnError.BREAK), "ON ERROR RETRY THEN BREAK"),
    ):
        modifier = InTransactions(on_error=policy, report_status="batchStatus")
        statement = call(body, in_transactions=modifier).returning(name("batchStatus"))
        assert RETRY_RENDERER.render(statement).cypher == (
            f"CALL () {{ CREATE (:Clone) }} IN TRANSACTIONS {rendered_policy} "
            "REPORT STATUS AS batchStatus RETURN batchStatus"
        )

    with pytest.raises(InvalidIdentifierError):
        InTransactions(on_error=OnError.CONTINUE, report_status="")
    with pytest.raises(DslError, match="report_status takes a name"):
        InTransactions(on_error=OnError.CONTINUE, report_status=1)  # type: ignore[arg-type]


def test_report_status_binds_only_after_the_call() -> None:
    """The status name enters the outer scope after the call, so the call needs a subsequent clause."""
    reporting = InTransactions(on_error=OnError.CONTINUE, report_status="status")
    statement = call(create(node("Clone")), in_transactions=reporting).returning(name("status")["committed"])

    assert RENDERER.render(statement).cypher == (
        "CALL () { CREATE (:Clone) } IN TRANSACTIONS ON ERROR CONTINUE "
        "REPORT STATUS AS `status` RETURN `status`.committed"
    )

    reading_the_status = call(
        create(node("Clone", properties={"uid": name("status")})),
        in_transactions=reporting,
    ).returning(lit(1).alias("one"))

    with pytest.raises(DslError, match="Name 'status' is not bound"):
        reading_the_status.build()

    with pytest.raises(DslError, match="does not finalise a statement"):
        call(create(node("Clone")), in_transactions=reporting).build()

    plain = InTransactions(on_error=OnError.CONTINUE)
    assert isinstance(call(create(node("Clone")), in_transactions=plain).build(), Statement)


def test_a_body_name_that_is_not_exported_does_not_collide_with_the_status() -> None:
    """Only exported names collide; a name the body keeps to itself is not an export."""
    statement = call(
        match(node("Batch", name="batchStatus")).returning(lit(1).alias("one")),
        in_transactions=InTransactions(on_error=OnError.CONTINUE, report_status="batchStatus"),
    ).returning(lit(2).alias("two"))

    assert RENDERER.render(statement).cypher == (
        "CALL () { MATCH (batchStatus:Batch) RETURN 1 AS one } IN TRANSACTIONS ON ERROR CONTINUE "
        "REPORT STATUS AS batchStatus RETURN 2 AS two"
    )


def test_a_reporting_call_binds_a_wildcard_body_export() -> None:
    """A wildcard export joins the outer scope, so a later clause reads it beside the status."""
    body = unwind([1], name("item")).returning(asterisk())
    modifier = InTransactions(on_error=OnError.CONTINUE, report_status="batchStatus")
    statement = call(body, in_transactions=modifier).returning(name("item"), name("batchStatus"))

    assert RENDERER.render(statement).cypher == (
        "CALL () { UNWIND [1] AS item RETURN * } IN TRANSACTIONS ON ERROR CONTINUE "
        "REPORT STATUS AS batchStatus RETURN item, batchStatus"
    )


def test_long_transaction_modifier_breaks_between_options() -> None:
    """A modifier that does not fit breaks the body and then each option."""
    seconds = param("maximum_retry_duration_for_this_transaction_batch", 3)
    modifier = InTransactions(
        rows=100,
        concurrency=4,
        on_error=RetryOnError(for_seconds=seconds, then=OnError.CONTINUE),
        report_status="batchStatus",
    )
    statement = call(create(node("Clone")), in_transactions=modifier).returning(name("batchStatus"))

    expected_pretty = """\
CALL () {
  CREATE (:Clone)
} IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS
  ON ERROR RETRY FOR $maximum_retry_duration_for_this_transaction_batch SECONDS THEN CONTINUE
  REPORT STATUS AS batchStatus
RETURN batchStatus"""

    pretty = Renderer.get(Configuration(server_version="2025.03", pretty_print=True)).render(statement).cypher
    compact = Renderer.get(Configuration(server_version="2025.03")).render(statement).cypher

    assert pretty == expected_pretty
    assert compact == " ".join(line.strip() for line in expected_pretty.splitlines())

    operands = modifier.children
    assert operands[0] is modifier.concurrency
    assert operands[1] is modifier.rows
    assert operands[2] is seconds


def test_a_short_transaction_modifier_keeps_its_options_inline() -> None:
    """Pretty output breaks the body clause and keeps the options on one line while they fit."""
    statement = call(
        create(node("Clone")),
        in_transactions=InTransactions(rows=100, concurrency=4, on_error=OnError.CONTINUE),
    )

    pretty = Renderer.get(Configuration(server_version="5.26", pretty_print=True)).render(statement).cypher

    assert pretty == ("CALL () {\n  CREATE (:Clone)\n} IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS ON ERROR CONTINUE")


def test_disjoint_by_renders_its_keys_in_the_supplied_order() -> None:
    """A key tuple writes one parenthesised list between the row count and the error policy."""
    for keys, rendered_keys in (
        ((name("p")["uid"],), "DISJOINT BY (p.uid)"),
        ((name("p")["uid"], name("p")["tenant"]), "DISJOINT BY (p.uid, p.tenant)"),
    ):
        modifier = InTransactions(
            rows=100,
            concurrency=4,
            disjoint_by=keys,
            on_error=OnError.CONTINUE,
        )
        statement = (
            match(PERSON).call(create(node("Clone")), imports=("p",), in_transactions=modifier).returning(PERSON)
        )

        assert HINT_RENDERER.render(statement).cypher == (
            "CYPHER 25 MATCH (p:Person) CALL (p) { CREATE (:Clone) } "
            f"IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS {rendered_keys} ON ERROR CONTINUE RETURN p"
        )


def test_a_modifier_without_disjoint_by_adds_no_hint_or_requirement() -> None:
    """An omitted option leaves the text and the requirements of an existing modifier unchanged."""
    statement = call(create(node("Clone")), in_transactions=InTransactions(rows=100, concurrency=4)).build()

    rendered = RENDERER.render(statement)

    assert rendered.cypher == "CALL () { CREATE (:Clone) } IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS"
    assert "DISJOINT BY" not in rendered.cypher
    assert _requirements(statement) == [("IN TRANSACTIONS", (4, 4))]


def test_a_long_disjoint_by_modifier_breaks_between_options() -> None:
    """The hint sits on its own indented line between the row count and the error policy."""
    seconds = param("maximum_retry_duration_for_this_transaction_batch", 3)
    modifier = InTransactions(
        rows=100,
        concurrency=4,
        disjoint_by=(name("p")["first_partition_key"], name("p")["second_partition_key"]),
        on_error=RetryOnError(for_seconds=seconds, then=OnError.CONTINUE),
        report_status="batchStatus",
    )
    statement = (
        match(PERSON)
        .call(create(node("Clone")), imports=("p",), in_transactions=modifier)
        .returning(name("batchStatus"))
    )

    expected_pretty = """\
MATCH (p:Person)
CALL (p) {
  CREATE (:Clone)
} IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS
  DISJOINT BY (p.first_partition_key, p.second_partition_key)
  ON ERROR RETRY FOR $maximum_retry_duration_for_this_transaction_batch SECONDS THEN CONTINUE
  REPORT STATUS AS batchStatus
RETURN batchStatus"""

    pretty = Renderer.get(Configuration(server_version="2026.06", pretty_print=True)).render(statement).cypher
    compact = HINT_RENDERER.render(statement).cypher

    assert pretty == "CYPHER 25\n" + expected_pretty
    assert compact == "CYPHER 25 " + " ".join(line.strip() for line in expected_pretty.splitlines())


def test_disjoint_by_keys_appear_between_the_rows_and_the_retry_duration() -> None:
    """The children list follows render order: count, rows, keys, then retry duration."""
    keys = (name("first"), name("second"))
    seconds = param("seconds", 3)
    modifier = InTransactions(
        rows=name("rows"),
        concurrency=name("workers"),
        disjoint_by=keys,
        on_error=RetryOnError(for_seconds=seconds),
    )

    assert modifier.children == (modifier.concurrency, modifier.rows, *keys, seconds)


def test_disjoint_by_key_parameters_bind_in_text_order() -> None:
    """Key parameters bind after the count and rows and before the retry duration."""
    body = create(node("Clone", properties={"uid": param("body", 1)}))
    modifier = InTransactions(
        rows=param("batch", 100),
        concurrency=param("workers", 4),
        disjoint_by=(param("partition", "tenant"), param("unbound")),
        on_error=RetryOnError(for_seconds=param("seconds", 3)),
    )
    statement = match(PERSON).call(body, imports=("p",), in_transactions=modifier).returning(PERSON)

    rendered = HINT_RENDERER.render(statement)

    assert rendered.cypher == (
        "CYPHER 25 MATCH (p:Person) CALL (p) { CREATE (:Clone {uid: $body}) } "
        "IN $workers CONCURRENT TRANSACTIONS OF $batch ROWS "
        "DISJOINT BY ($partition, $unbound) ON ERROR RETRY FOR $seconds SECONDS RETURN p"
    )
    assert list(rendered.parameters) == ["body", "workers", "batch", "partition", "seconds"]
    assert rendered.unbound_parameters == frozenset({"unbound"})


def test_disjoint_by_rejects_a_shape_it_does_not_accept() -> None:
    """The option takes a non-empty tuple of value expressions, and nothing else but the keyword forms."""
    for hint in ([name("p")], (), name("p")["uid"], "AUTO", True):
        with pytest.raises(DslError, match="disjoint_by takes a non-empty tuple"):
            InTransactions(concurrency=True, disjoint_by=hint)  # type: ignore[arg-type]
    with pytest.raises(DslError, match="disjoint_by takes a value expression"):
        InTransactions(concurrency=True, disjoint_by=(asterisk(),))
    with pytest.raises(DslError, match="alias is a projection"):
        InTransactions(concurrency=True, disjoint_by=(lit(1).alias("one"),))


def test_disjoint_by_needs_concurrency() -> None:
    """The hint is illegal without concurrent batches; a positive count selects them."""
    with pytest.raises(DslError, match="DISJOINT BY needs concurrent transactions"):
        InTransactions(disjoint_by=(name("p"),))
    with pytest.raises(DslError, match="DISJOINT BY needs concurrent transactions"):
        InTransactions(concurrency=False, disjoint_by=(name("p"),))

    accepted = InTransactions(concurrency=1, disjoint_by=(lit(1),))

    assert HINT_RENDERER.render(call(create(node("Clone")), in_transactions=accepted)).cypher == (
        "CYPHER 25 CALL () { CREATE (:Clone) } IN 1 CONCURRENT TRANSACTIONS DISJOINT BY (1)"
    )


def test_disjoint_by_keys_read_the_call_imports() -> None:
    """A key resolves against the CALL imports, not the outer scope, the body or the status."""
    body = create(node("Clone"))
    modifier = InTransactions(concurrency=4, disjoint_by=(name("p")["uid"],))

    imported = match(PERSON).call(body, imports=("p",), in_transactions=modifier).returning(PERSON)
    every_import = match(PERSON).call(body, import_all=True, in_transactions=modifier).returning(PERSON)

    assert HINT_RENDERER.render(imported).cypher == (
        "CYPHER 25 MATCH (p:Person) CALL (p) { CREATE (:Clone) } "
        "IN 4 CONCURRENT TRANSACTIONS DISJOINT BY (p.uid) RETURN p"
    )
    assert HINT_RENDERER.render(every_import).cypher == (
        "CYPHER 25 MATCH (p:Person) CALL (*) { CREATE (:Clone) } "
        "IN 4 CONCURRENT TRANSACTIONS DISJOINT BY (p.uid) RETURN p"
    )

    unimported = match(PERSON).call(body, in_transactions=modifier).returning(PERSON)
    local = unwind([1], name("local")).create(node("Clone"))
    local_key = InTransactions(concurrency=4, disjoint_by=(name("local"),))
    from_local = match(PERSON).call(local, imports=("p",), in_transactions=local_key).returning(PERSON)
    exported_body = unwind([1], name("exported")).returning(name("exported"))
    export_key = InTransactions(concurrency=4, disjoint_by=(name("exported"),))
    from_export = match(PERSON).call(exported_body, imports=("p",), in_transactions=export_key).returning(PERSON)
    reporting = InTransactions(
        concurrency=4,
        disjoint_by=(name("batchStatus"),),
        on_error=OnError.CONTINUE,
        report_status="batchStatus",
    )
    from_status = match(PERSON).call(body, imports=("p",), in_transactions=reporting).returning(name("batchStatus"))

    for builder, name_text in (
        (unimported, "p"),
        (from_local, "local"),
        (from_export, "exported"),
        (from_status, "batchStatus"),
    ):
        with pytest.raises(DslError, match=f"Name {name_text!r} is not bound"):
            HINT_RENDERER.render(builder)


def test_disjoint_by_records_its_release_and_language_floor() -> None:
    """The key list needs Neo4j 2026.06 and Cypher 25, and the release is checked without the prefix."""
    statement = call(
        create(node("Clone")),
        in_transactions=InTransactions(concurrency=4, disjoint_by=(param("partition"),)),
    ).build()

    assert Requirement("DISJOINT BY", (2026, 6), "CYPHER 25") in statement.requirements

    for language in (Language.AUTO, Language.NONE):
        with pytest.raises(UnsupportedFeatureError, match=r"DISJOINT BY requires Neo4j 2026\.06 or later"):
            Renderer.get(Configuration(server_version="2026.05", language=language)).render(statement)

    automatic = HINT_RENDERER.render(statement)
    pinned = Renderer.get(Configuration(server_version="2026.06", language=Language.CYPHER_25)).render(statement)
    suppressed = Renderer.get(Configuration(server_version="2026.06", language=Language.NONE)).render(statement)
    cypher_5 = Renderer.get(Configuration(server_version="2026.10", language=Language.CYPHER_5))

    assert automatic.cypher == (
        "CYPHER 25 CALL () { CREATE (:Clone) } IN 4 CONCURRENT TRANSACTIONS DISJOINT BY ($partition)"
    )
    assert pinned.cypher == automatic.cypher
    assert suppressed.cypher == "CALL () { CREATE (:Clone) } IN 4 CONCURRENT TRANSACTIONS DISJOINT BY ($partition)"
    with pytest.raises(
        UnsupportedFeatureError, match="DISJOINT BY requires CYPHER 25, but language is set to CYPHER 5"
    ):
        cypher_5.render(statement)


def test_disjoint_by_keyword_forms_render_their_word() -> None:
    """DisjointBy.AUTO and DisjointBy.NONE write the bare keyword form after the transaction text."""
    for hint, rendered_hint in ((DisjointBy.AUTO, "DISJOINT BY AUTO"), (DisjointBy.NONE, "DISJOINT BY NONE")):
        modifier = InTransactions(concurrency=4, disjoint_by=hint)
        statement = (
            match(PERSON).call(create(node("Clone")), imports=("p",), in_transactions=modifier).returning(PERSON)
        ).build()

        assert HINT_RENDERER.render(statement).cypher == (
            "CYPHER 25 MATCH (p:Person) CALL (p) { CREATE (:Clone) } "
            f"IN 4 CONCURRENT TRANSACTIONS {rendered_hint} RETURN p"
        )
        assert Requirement("DISJOINT BY", (2026, 6), "CYPHER 25") in statement.requirements
        with pytest.raises(UnsupportedFeatureError, match=r"DISJOINT BY requires Neo4j 2026\.06 or later"):
            Renderer.get(Configuration(server_version="2026.05")).render(statement)
