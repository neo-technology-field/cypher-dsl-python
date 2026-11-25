"""End-to-end tests for the write clauses and the assignment nodes they share."""

from __future__ import annotations

import pytest

from cypher_dsl import (
    Builder,
    Configuration,
    DslError,
    InvalidClauseOrderError,
    Renderer,
    assign,
    case,
    case_when,
    create,
    exists,
    lit,
    match,
    merge,
    name,
    node,
    param,
    path_pattern,
    set_labels,
    update_properties,
)

RENDERER = Renderer.get(Configuration(server_version="5.26"))
PRETTY = Renderer.get(Configuration(server_version="5.26", pretty_print=True))


def test_create_renders_every_pattern_in_order() -> None:
    alice = node("Person", name="a", properties={"given": "Alice"})
    bob = node("Person", name="b", properties={"given": "Bob"})

    assert RENDERER.render(create(alice, bob)).cypher == (
        "CREATE (a:Person {given: 'Alice'}), (b:Person {given: 'Bob'})"
    )


def test_create_accepts_an_unlabelled_node() -> None:
    statement = create(node(name="p")).returning("p")

    assert RENDERER.render(statement).cypher == "CREATE (p) RETURN p"


def test_a_repeated_endpoint_in_one_write_chain_is_a_reference() -> None:
    person = node("Person", name="p", properties={"uid": param("uid", 1)})

    assert RENDERER.render(create(person.relationship_to(person, "KNOWS"))).cypher == (
        "CREATE (p:Person {uid: $uid})-[:KNOWS]->(p)"
    )
    assert RENDERER.render(merge(person.relationship_to(person, "KNOWS"))).cypher == (
        "MERGE (p:Person {uid: $uid})-[:KNOWS]->(p)"
    )


def test_create_accepts_a_whole_map_parameter() -> None:
    person = node("Person", name="p", properties=param("props", {"given": "Ada"}))

    rendered = RENDERER.render(create(person))

    assert rendered.cypher == "CREATE (p:Person $props)"
    assert rendered.parameters == {"props": {"given": "Ada"}}


def test_match_and_merge_reject_a_whole_map_parameter() -> None:
    person = node("Person", name="p", properties=param("props"))

    with pytest.raises(DslError, match="whole-map"):
        match(person)
    with pytest.raises(DslError, match="whole-map"):
        merge(person)


def test_create_renders_relationship_properties_on_both_ends() -> None:
    alice = node("Person", name="a", properties={"given": "Alice"})
    acme = node("Company", name="c")
    works = alice.relationship_to(acme, "WORKS_AT", name="w", properties={"since": 2020})

    assert RENDERER.render(create(alice, works)).cypher == (
        "CREATE (a:Person {given: 'Alice'}), (a)-[w:WORKS_AT {since: 2020}]->(c:Company)"
    )


def test_create_references_endpoints_bound_by_the_preceding_match() -> None:
    person = node("Person", name="a")
    company = node("Company", name="c")

    statement = match(company, person).create(person.relationship_to(company, "WORKS_AT", name="w"))

    assert RENDERER.render(statement).cypher == ("MATCH (c:Company), (a:Person) CREATE (a)-[w:WORKS_AT]->(c)")


def test_merge_references_endpoints_bound_by_the_preceding_match() -> None:
    first = node("Person", name="a", properties={"uid": param("a", "a1")})
    second = node("Person", name="b", properties={"uid": param("b", "b1")})

    rendered = RENDERER.render(match(first, second).merge(first.relationship_to(second, "KNOWS", name="r")))

    assert rendered.cypher == "MATCH (a:Person {uid: $a}), (b:Person {uid: $b}) MERGE (a)-[r:KNOWS]->(b)"
    assert rendered.parameters == {"a": "a1", "b": "b1"}


def test_a_binding_kept_by_with_is_still_a_reference() -> None:
    person = node("Person", name="p")
    movie = node("Movie", name="m")

    statement = match(person).with_(person).merge(person.relationship_to(movie, "LIKES", name="r"))

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) WITH p MERGE (p)-[r:LIKES]->(m:Movie)")


def test_a_create_binding_is_referenced_then_declared_after_with_drops_it() -> None:
    person = node("Person", name="p")
    movie = node("Movie", name="m")

    referenced = match(person).create(person.relationship_to(movie, "LIKES", name="r"))
    declared = match(person).with_(lit(1).alias("one")).create(person.relationship_to(movie, "LIKES", name="r"))

    assert RENDERER.render(referenced).cypher == "MATCH (p:Person) CREATE (p)-[r:LIKES]->(m:Movie)"
    assert RENDERER.render(declared).cypher == ("MATCH (p:Person) WITH 1 AS one CREATE (p:Person)-[r:LIKES]->(m:Movie)")


def test_merge_actions_render_as_owned_set_lists() -> None:
    person = node("Person", name="p")

    statement = (
        merge(person)
        .on_create(assign(person["created"], True), assign(person["given"], "Ada"))
        .on_match(assign(person["seen"], 1))
    )

    assert RENDERER.render(statement).cypher == (
        "MERGE (p:Person) ON CREATE SET p.created = true, p.given = 'Ada' ON MATCH SET p.seen = 1"
    )


def test_merge_actions_reject_a_second_action_of_the_same_kind() -> None:
    person = node("Person", name="p")

    with pytest.raises(DslError, match="already has an ON CREATE"):
        merge(person).on_create(assign(person["created"], True)).on_create(assign(person["given"], "Ada"))


def test_a_merge_action_needs_a_merge_owner() -> None:
    person = node("Person", name="p")

    with pytest.raises(InvalidClauseOrderError, match="must immediately follow the MERGE"):
        match(person).on_create(assign(person["given"], "Ada"))


def test_set_combines_property_and_label_updates_in_one_clause() -> None:
    person = node("Person", name="p")

    statement = match(person).set_(assign(person["given"], "Ada"), set_labels(person, "Employee", "Staff"))

    assert RENDERER.render(statement).cypher == ("MATCH (p:Person) SET p.given = 'Ada', p:Employee:Staff")


def test_dynamic_property_writes_record_their_capability() -> None:
    person = node("Person", name="p")
    dynamic = person[param("key")]

    set_statement = match(person).set_(assign(dynamic, "Ada")).build()
    remove_statement = match(person).remove(dynamic).build()
    action_statement = merge(person).on_create(assign(dynamic, "Ada")).build()

    capability = ("DYNAMIC PROPERTY WRITES", (5, 24))
    assert [(requirement.capability, requirement.minimum_version) for requirement in set_statement.requirements] == [
        capability
    ]
    assert [(requirement.capability, requirement.minimum_version) for requirement in remove_statement.requirements] == [
        capability
    ]
    assert [(requirement.capability, requirement.minimum_version) for requirement in action_statement.requirements] == [
        capability
    ]


def test_a_patch_renders_the_plus_equals_form() -> None:
    person = node("Person", name="p")

    rendered = RENDERER.render(match(person).set_(update_properties(person, param("props", {"given": "Ada"}))))

    assert rendered.cypher == "MATCH (p:Person) SET p += $props"
    assert rendered.parameters == {"props": {"given": "Ada"}}


def test_remove_deletes_properties_and_labels() -> None:
    person = node("Person", name="p")

    assert RENDERER.render(match(person).remove(person["nickname"])).cypher == ("MATCH (p:Person) REMOVE p.nickname")
    assert RENDERER.render(match(person).remove(set_labels(person, "Employee"))).cypher == (
        "MATCH (p:Person) REMOVE p:Employee"
    )
    assert RENDERER.render(match(person).remove(person["nickname"], person["rating"])).cypher == (
        "MATCH (p:Person) REMOVE p.nickname, p.rating"
    )


def test_delete_accepts_named_targets_and_a_detach_form() -> None:
    person = node("Person", name="p")
    movie = node("Movie", name="m")

    assert RENDERER.render(match(person, movie).delete(person, movie)).cypher == (
        "MATCH (p:Person), (m:Movie) DELETE p, m"
    )
    assert RENDERER.render(match(person).detach_delete(person)).cypher == ("MATCH (p:Person) DETACH DELETE p")


def test_a_set_target_must_be_bound_at_that_position() -> None:
    person = node("Person", name="p")
    other = node("Person", name="q")

    with pytest.raises(DslError, match="not bound"):
        match(person, other).with_(person).set_(assign(other["given"], "Ada")).build()


def test_write_clauses_finalise_a_statement_without_return() -> None:
    person = node("Person", name="p")

    assert RENDERER.render(create(person)).cypher == "CREATE (p:Person)"
    assert RENDERER.render(merge(person)).cypher == "MERGE (p:Person)"
    assert RENDERER.render(match(person).set_(assign(person["given"], "Ada"))).cypher == (
        "MATCH (p:Person) SET p.given = 'Ada'"
    )
    assert RENDERER.render(match(person).remove(person["given"])).cypher == "MATCH (p:Person) REMOVE p.given"
    assert RENDERER.render(match(person).delete(person)).cypher == "MATCH (p:Person) DELETE p"


def test_a_read_that_stops_before_return_is_still_incomplete() -> None:
    person = node("Person", name="p")

    with pytest.raises(DslError, match="RETURN"):
        match(person).build()


def test_an_update_draft_resolves_names_when_it_is_attached() -> None:
    person = node("Person", name="p")
    body = Builder().detach_delete(person)

    statement = match(person).call(body, imports=("p",), in_transactions=1000).returning(person)

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) CALL (p) { DETACH DELETE p } IN TRANSACTIONS OF 1000 ROWS RETURN p"
    )


def test_an_update_draft_without_a_binding_fails_at_the_root() -> None:
    with pytest.raises(DslError, match="not bound"):
        Builder().detach_delete(name("p")).build()


def test_a_write_can_be_followed_by_return() -> None:
    person = node("Person", name="p")
    movie = node("Movie", name="m")

    statement = match(person).create(movie).returning(person)

    assert RENDERER.render(statement).cypher == "MATCH (p:Person) CREATE (m:Movie) RETURN p"


def test_update_nodes_reject_targets_and_values_the_grammar_cannot_hold() -> None:
    person = node("Person", name="p")

    for target in (1, "p", lit("p")):
        with pytest.raises(DslError, match="target"):
            assign(target, 1)
    with pytest.raises(DslError, match="binding variable"):
        update_properties(person["given"], param("props", {}))
    with pytest.raises(DslError, match="property"):
        match(person).remove(lit("nickname"))
    with pytest.raises(DslError, match="named element"):
        match(person).delete(lit("p"))
    with pytest.raises(DslError, match="at least one label"):
        set_labels(person)


def test_a_label_update_leaves_the_element_kind_to_neo4j() -> None:
    first = node("Person", name="a")
    second = node("Person", name="b")
    knows = first.relationship_to(second, "KNOWS", name="r")

    from_pattern = RENDERER.render(match(knows).set_(set_labels(knows, "Staff")))
    from_variable = RENDERER.render(match(knows).set_(set_labels(name("r"), "Staff")))

    assert from_pattern.cypher == "MATCH (a:Person)-[r:KNOWS]->(b:Person) SET r:Staff"
    assert from_variable.cypher == from_pattern.cypher


def test_a_write_relationship_needs_a_direction_and_one_type() -> None:
    first = node("Person", name="a")
    second = node("Person", name="b")

    with pytest.raises(DslError, match="direction"):
        create(first.relationship_with(second, "KNOWS"))
    with pytest.raises(DslError, match="relationship type"):
        create(first.relationship_to(second))
    with pytest.raises(DslError, match="relationship type"):
        merge(first.relationship_to(second))


def test_a_write_rejects_quantified_read_syntax() -> None:
    from cypher_dsl import path_phrase

    first = node("Person", name="a")
    second = node("Person", name="b")
    chain = first.relationship_to(second, "KNOWS")

    with pytest.raises(DslError, match="quantified path pattern"):
        create(chain.quantified(2))
    with pytest.raises(DslError, match="path phrase"):
        create(path_phrase(chain))


def test_a_write_inside_exists_builds_here_and_is_left_to_neo4j() -> None:
    person = node("Person", name="p")
    event = node("Event", name="e")

    body = create(person.relationship_to(event, "SEEN"))
    statement = match(person).where(exists(body)).returning(person)

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Person) WHERE EXISTS { CREATE (p)-[:SEEN]->(e:Event) } RETURN p"
    )


def test_a_read_predicate_inside_a_node_property_keeps_its_read_pattern() -> None:
    staff = node("Staff", name="p", properties={"level": param("level", 3)})
    person = node("Person", name="q")
    check = case(
        case_when(path_pattern(staff.relationship_to(person, "KNOWS")), lit(True)),
        else_=lit(False),
    )

    statement = match(staff, person).create(node("Audit", name="a", properties={"check": check}))

    rendered = RENDERER.render(statement)
    assert rendered.cypher == (
        "MATCH (p:Staff {level: $level}), (q:Person) "
        "CREATE (a:Audit {check: CASE WHEN (p:Staff {level: $level})-[:KNOWS]->(q:Person) "
        "THEN true ELSE false END})"
    )
    assert rendered.parameters == {"level": 3}


def test_a_read_predicate_inside_a_relationship_property_keeps_its_read_pattern() -> None:
    staff = node("Staff", name="p", properties={"level": param("level", 3)})
    person = node("Person", name="q")
    check = case(
        case_when(path_pattern(staff.relationship_to(person, "KNOWS")), lit(True)),
        else_=lit(False),
    )

    statement = match(staff, person).create(
        staff.relationship_to(node("Audit", name="a"), "AUDITS", name="r", properties={"check": check})
    )

    rendered = RENDERER.render(statement)
    assert rendered.cypher == (
        "MATCH (p:Staff {level: $level}), (q:Person) "
        "CREATE (p)-[r:AUDITS {check: CASE WHEN (p:Staff {level: $level})-[:KNOWS]->(q:Person) "
        "THEN true ELSE false END}]->(a:Audit)"
    )
    assert rendered.parameters == {"level": 3}


def test_a_read_predicate_inside_a_write_property_does_not_mark_a_later_endpoint() -> None:
    staff = node("Staff", name="p")
    movie = node("Movie", name="m")
    check = path_pattern(staff.relationship_to(movie, "KNOWS"))
    audit = node("Audit", name="a", properties={"check": check})

    statement = match(staff).create(audit.relationship_to(movie, "REVIEWS", name="r"))

    assert RENDERER.render(statement).cypher == (
        "MATCH (p:Staff) CREATE (a:Audit {check: (p:Staff)-[:KNOWS]->(m:Movie)})-[r:REVIEWS]->(m:Movie)"
    )


def test_a_path_pattern_expression_rejects_a_whole_map_parameter() -> None:
    first = node("Person", name="p")
    second = node("Person", name="q")

    with pytest.raises(DslError, match="whole-map"):
        path_pattern(first.relationship_to(second, "KNOWS", properties=param("map")))
    with pytest.raises(DslError, match="whole-map"):
        path_pattern(node("Person", name="p", properties=param("map")).relationship_to(second, "KNOWS"))


def test_a_path_pattern_expression_keeps_parameters_inside_explicit_maps() -> None:
    first = node("Person", name="p", properties={"uid": param("uid", 1)})
    second = node("Person", name="q")
    pattern = path_pattern(first.relationship_to(second, "KNOWS", properties={"since": param("since", 2020)}))

    rendered = RENDERER.render(match(first, second).where(pattern).returning(first))

    assert rendered.cypher == (
        "MATCH (p:Person {uid: $uid}), (q:Person) "
        "WHERE (p:Person {uid: $uid})-[:KNOWS {since: $since}]->(q:Person) RETURN p"
    )
    assert rendered.parameters == {"uid": 1, "since": 2020}


def test_write_patterns_and_actions_break_when_the_line_overflows() -> None:
    person = node("Person", name="p")
    statement = (
        merge(person)
        .on_create(
            assign(person["a_property_name_whose_text_is_long_enough"], "a value"),
            assign(person["another_property_name_that_is_long_enough_too"], "another value"),
        )
        .on_match(assign(person["seen"], 2))
    )

    assert PRETTY.render(statement).cypher == (
        "MERGE (p:Person)\n"
        "  ON CREATE SET p.a_property_name_whose_text_is_long_enough = 'a value',\n"
        "    p.another_property_name_that_is_long_enough_too = 'another value'\n"
        "  ON MATCH SET p.seen = 2"
    )
