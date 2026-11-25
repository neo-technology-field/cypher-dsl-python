"""Rendered forms and target behaviour for UNWIND, ORDER BY and GROUP BY."""

from __future__ import annotations

import pytest

from cypher_dsl import (
    Builder,
    Configuration,
    DslError,
    Language,
    Renderer,
    SortItem,
    SortOrder,
    UnsupportedFeatureError,
    asc,
    asterisk,
    count,
    desc,
    lit,
    match,
    name,
    node,
    param,
    unwind,
)

NEWEST = Renderer.get(Configuration(server_version="2026.10"))
PRETTY = Renderer.get(Configuration(server_version="2026.10", pretty_print=True))
PERSON = node("Person", name="p")


def test_unwind_writes_the_source_then_binds_the_alias() -> None:
    statement = unwind(param("rows"), name("row")).returning(name("row"))

    assert NEWEST.render(statement).cypher == "UNWIND $rows AS `row` RETURN `row`"


def test_unwind_reads_the_source_before_the_alias_binds() -> None:
    statement = unwind(name("x"), name("x")).returning("x")

    with pytest.raises(DslError, match="Name 'x' is not bound"):
        NEWEST.render(statement)


def test_unwind_alias_is_visible_after_a_with_boundary() -> None:
    statement = unwind(param("rows"), name("row")).with_(name("row")).returning(name("row"))

    assert NEWEST.render(statement).cypher == "UNWIND $rows AS `row` WITH `row` RETURN `row`"


def test_unwind_does_not_finalise_a_statement() -> None:
    with pytest.raises(DslError, match="does not finalise"):
        Builder().unwind(param("rows"), name("row")).build()


def test_unwind_rejects_a_target_that_is_not_a_variable() -> None:
    with pytest.raises(DslError, match="UNWIND needs a variable target"):
        Builder().unwind(param("rows"), "row")


def test_unwind_rejects_a_bare_asterisk() -> None:
    with pytest.raises(DslError, match="UNWIND needs a collection expression"):
        Builder().unwind(asterisk(), name("row"))


def test_order_by_renders_explicit_directions_and_bare_ascending_items() -> None:
    statement = Builder().returning(lit(1).alias("a"), lit(2).alias("b")).order_by(desc(name("a")), name("b"))

    assert NEWEST.render(statement).cypher == "RETURN 1 AS a, 2 AS b ORDER BY a DESC, b"


def test_order_by_renders_an_explicit_ascending_token() -> None:
    statement = Builder().returning(lit(1).alias("a")).order_by(asc(name("a")))

    assert NEWEST.render(statement).cypher == "RETURN 1 AS a ORDER BY a ASC"
    item = asc(name("a"))
    assert isinstance(item, SortItem)
    assert item.direction is SortOrder.ASCENDING


def test_order_by_treats_a_bare_string_as_a_projected_name() -> None:
    statement = Builder().returning(lit(1).alias("a")).order_by("a")

    assert NEWEST.render(statement).cypher == "RETURN 1 AS a ORDER BY a"


def test_repeated_order_by_calls_append() -> None:
    statement = Builder().returning(lit(1).alias("a"), lit(2).alias("b")).order_by(desc(name("a"))).order_by("b")

    assert NEWEST.render(statement).cypher == "RETURN 1 AS a, 2 AS b ORDER BY a DESC, b"


def test_order_by_requires_a_projection_and_at_least_one_item() -> None:
    with pytest.raises(DslError, match="ORDER BY modifies a WITH or RETURN projection"):
        Builder().order_by(name("a"))
    with pytest.raises(DslError, match="ORDER BY requires at least one item"):
        Builder().order_by()


def test_order_by_rejects_a_name_no_projection_supplies() -> None:
    statement = Builder().returning(lit(1).alias("a")).order_by(name("missing"))

    with pytest.raises(DslError, match="Name 'missing' is not bound"):
        NEWEST.render(statement)


def test_order_by_rejects_a_bare_asterisk_in_either_form() -> None:
    with pytest.raises(DslError, match="ORDER BY needs a sort key"):
        Builder().returning(lit(1).alias("a")).order_by(asterisk())
    with pytest.raises(DslError, match="ORDER BY needs a sort key"):
        asc(asterisk())


def _grouped_query(form: str) -> Builder:
    projection = match(PERSON).returning(PERSON["city"], count(asterisk()).alias("total"))
    return projection.group_by(PERSON["city"]) if form == "keys" else projection.group_by_all()


@pytest.mark.parametrize("form", ["keys", "all"])
def test_grouping_renders_with_a_cypher_25_prefix_from_2026_07(form: str) -> None:
    assert NEWEST.render(_grouped_query(form)).cypher == (
        "CYPHER 25 MATCH (p:Person) RETURN p.city, count(*) AS total GROUP BY p.city"
        if form == "keys"
        else "CYPHER 25 MATCH (p:Person) RETURN p.city, count(*) AS total GROUP BY ALL"
    )


@pytest.mark.parametrize("form", ["keys", "all"])
def test_grouping_rejects_2026_06(form: str) -> None:
    older = Renderer.get(Configuration(server_version="2026.06"))

    with pytest.raises(UnsupportedFeatureError, match=r"GROUP BY requires Neo4j 2026\.07 or later"):
        older.render(_grouped_query(form))


@pytest.mark.parametrize("form", ["keys", "all"])
def test_grouping_at_2026_07_uses_the_declared_automatic_target(form: str) -> None:
    renderer = Renderer.get(Configuration(server_version="2026.07"))

    assert renderer.render(_grouped_query(form)).cypher == (
        "CYPHER 25 MATCH (p:Person) RETURN p.city, count(*) AS total GROUP BY p.city"
        if form == "keys"
        else "CYPHER 25 MATCH (p:Person) RETURN p.city, count(*) AS total GROUP BY ALL"
    )


def test_grouping_respects_a_suppressed_prefix_setting() -> None:
    renderer = Renderer.get(Configuration(server_version="2026.07", language=Language.NONE))

    assert renderer.render(_grouped_query("keys")).cypher == (
        "MATCH (p:Person) RETURN p.city, count(*) AS total GROUP BY p.city"
    )


def test_grouping_rejects_a_cypher_5_pin_at_render_time() -> None:
    renderer = Renderer.get(Configuration(server_version="2026.10", language=Language.CYPHER_5))

    with pytest.raises(UnsupportedFeatureError, match="GROUP BY requires CYPHER 25, but language is set to CYPHER 5"):
        renderer.render(_grouped_query("keys"))


def test_group_by_accepts_a_bare_name_and_appends_repeated_keys() -> None:
    statement = (
        match(PERSON)
        .returning(PERSON["city"], PERSON["country"], count(asterisk()).alias("total"))
        .group_by("p")
        .group_by(PERSON["city"])
    )

    assert NEWEST.render(statement).cypher == (
        "CYPHER 25 MATCH (p:Person) RETURN p.city, p.country, count(*) AS total GROUP BY p, p.city"
    )


def test_neither_grouping_form_checks_key_coverage_or_order_admissibility() -> None:
    statement = (
        match(PERSON)
        .returning(PERSON["city"], count(asterisk()).alias("total"))
        .group_by(PERSON["country"])
        .order_by(PERSON["rating"])
    )

    assert NEWEST.render(statement).cypher == (
        "CYPHER 25 MATCH (p:Person) RETURN p.city, count(*) AS total GROUP BY p.country ORDER BY p.rating"
    )


def test_grouping_forms_are_mutually_exclusive_and_need_keys() -> None:
    projection = match(PERSON).returning(PERSON["city"])
    with pytest.raises(DslError, match="GROUP BY requires at least one key"):
        projection.group_by()
    with pytest.raises(DslError, match="GROUP BY already names its keys"):
        projection.group_by(PERSON["city"]).group_by_all()
    with pytest.raises(DslError, match="GROUP BY ALL already groups by every non-aggregating projection item"):
        projection.group_by_all().group_by(PERSON["city"])


def test_grouping_needs_a_projection() -> None:
    with pytest.raises(DslError, match="GROUP BY modifies a WITH or RETURN projection"):
        Builder().group_by(name("p"))


def test_group_order_and_pagination_modifiers_render_in_that_order() -> None:
    statement = (
        match(PERSON)
        .returning(PERSON["city"], PERSON["country"], count(asterisk()).alias("total_people_in_city"))
        .group_by(PERSON["city"], PERSON["country"])
        .order_by(desc(PERSON["city"]), PERSON["country"])
        .skip(1)
        .limit(10)
    )

    assert (
        PRETTY.render(statement).cypher
        == """CYPHER 25
MATCH (p:Person)
RETURN p.city, p.country, count(*) AS total_people_in_city
  GROUP BY p.city, p.country ORDER BY p.city DESC, p.country SKIP 1 LIMIT 10"""
    )
