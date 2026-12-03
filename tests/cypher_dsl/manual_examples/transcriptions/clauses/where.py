"""Public-DSL transcriptions for the WHERE page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page compares WHERE with inline pattern
predicates, so the built examples use both. The two deliberate failures carry no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    create,
    dynamic_label,
    fn,
    has_label,
    list_comprehension,
    lit,
    match,
    name,
    node,
    param,
    path_phrase,
    pattern_comprehension,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people and KNOWS relationships the WHERE examples query."""
    andy = node("Swedish", name="andy", properties={"name": "Andy", "age": 36}).with_labels("Person")
    timothy = node("Person", name="timothy", properties={"name": "Timothy", "age": 38})
    peter = node("Person", name="peter", properties={"name": "Peter", "age": 35})
    lisa = node("Person", name="lisa", properties={"name": "Lisa", "age": 48})
    john = node("Person", name="john", properties={"name": "John", "age": 40})
    susan = node("Person", name="susan", properties={"name": "Susan", "age": 32})
    return create(
        andy,
        timothy,
        peter,
        lisa,
        john,
        susan,
        andy.relationship_to(timothy, "KNOWS", properties={"since": 2012}),
        andy.relationship_to(peter, "KNOWS", properties={"since": 1999}),
        peter.relationship_to(lisa, "KNOWS", properties={"since": 2005}),
        lisa.relationship_to(john, "KNOWS", properties={"since": 2010}),
        john.relationship_to(susan, "KNOWS", properties={"since": 2021}),
    ).build()


def has_label_predicate() -> Statement:
    """Filter nodes by one label."""
    return (
        match(node(name="n")).where(has_label(name("n"), "Swedish")).returning(name("n")["name"].alias("name")).build()
    )


def age_comparison() -> Statement:
    """Filter people by age."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person["age"] < 35)
        .returning(person["name"].alias("name"), person["age"].alias("age"))
        .build()
    )


def relationship_property_comparison() -> Statement:
    """Filter an outgoing relationship by one of its properties."""
    person = node("Person", properties={"name": "Andy"})
    relationship = person.relationship_to(node(name="f"), "KNOWS", name="k")
    return match(relationship).where(name("k")["since"] < 2000).returning(name("f")["name"].alias("oldFriend")).build()


def dynamic_label_predicate() -> Statement:
    """Filter nodes by a label name supplied as a parameter."""
    return (
        match(node(name="n"))
        .where(has_label(name("n"), dynamic_label(param("label"))))
        .returning(fn("labels", name("n")).alias("labels"))
        .build()
    )


def dynamic_property_comparison() -> Statement:
    """Filter people by a property whose key comes from a parameter."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(person[param("propname")] > 40)
        .returning(person["name"].alias("name"), person["age"].alias("age"))
        .build()
    )


def where_after_a_projection() -> Statement:
    """Filter on a name the WITH projects and filter a name it does not."""
    person = node("Person", name="n")
    return match(person).with_(person["name"].alias("name")).where(person["age"] == 38).returning(name("name")).build()


def inline_pattern_predicates() -> Statement:
    """Filter both ends of a KNOWS pattern with inline predicates."""
    left = node("Person", name="a", predicate=name("a")["name"] == "Andy")
    right = node("Person", name="b", predicate=name("b")["age"] > name("minAge"))
    return (
        with_(lit(35).alias("minAge"))
        .match(left.relationship_to(right, "KNOWS"))
        .returning(right["name"].alias("name"))
        .build()
    )


def relationship_inline_predicate() -> Statement:
    """Filter a relationship inline by a value the WITH binds."""
    left = node("Person", name="a")
    right = node("Person", name="b")
    knows = left.relationship_to(right, "KNOWS", name="r", predicate=name("r")["since"] < name("minYear"))
    return (
        with_(lit(2000).alias("minYear"))
        .match(knows)
        .returning(
            left["name"].alias("person"),
            right["name"].alias("friend"),
            name("r")["since"].alias("knowsSince"),
        )
        .build()
    )


def quantified_relationship_predicate() -> Statement:
    """Filter each repetition of a quantified relationship, then list the path names."""
    start = node("Person", name="a", properties={"name": "Andy"})
    knows = start.relationship_to(node("Person"), "KNOWS", name="r")
    quantified = knows.with_predicate(name("r")["since"] < 2011).quantified(Quantifier.between(1, 4))
    path = name("p")
    return (
        match(path_phrase(quantified, variable=path))
        .returning(list_comprehension(name("n"), fn("nodes", path), result=name("n")["name"]).alias("paths"))
        .build()
    )


def pattern_comprehension_with_inline_predicate() -> Statement:
    """Project the names of Andy's friends that carry the Person label."""
    andy = node(name="a")
    friend = node(name="b", predicate=has_label(name("b"), "Person"))
    return (
        match(node("Person", name="a", properties={"name": "Andy"}))
        .returning(pattern_comprehension(andy.relationship_to(friend), friend["name"]).alias("friends"))
        .build()
    )


def pattern_comprehension_with_relationship_predicate() -> Statement:
    """Project the start year of Andy's friendships that began before a bound year."""
    andy = node(name="a")
    friend = node("Person", name="b")
    knows = andy.relationship_to(friend, "KNOWS", name="r", predicate=name("r")["since"] < name("minYear"))
    return (
        with_(lit(2000).alias("minYear"))
        .match(node("Person", name="a", properties={"name": "Andy"}))
        .returning(pattern_comprehension(knows, name("r")["since"]).alias("years"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/where#setup_example_graph": setup_example_graph,
    "clauses/where#has_label_predicate": has_label_predicate,
    "clauses/where#age_comparison": age_comparison,
    "clauses/where#relationship_property_comparison": relationship_property_comparison,
    "clauses/where#dynamic_label_predicate": dynamic_label_predicate,
    "clauses/where#dynamic_property_comparison": dynamic_property_comparison,
    "clauses/where#where_after_a_projection": where_after_a_projection,
    "clauses/where#inline_pattern_predicates": inline_pattern_predicates,
    "clauses/where#relationship_inline_predicate": relationship_inline_predicate,
    "clauses/where#quantified_relationship_predicate": quantified_relationship_predicate,
    "clauses/where#pattern_comprehension_with_inline_predicate": pattern_comprehension_with_inline_predicate,
    "clauses/where#pattern_comprehension_with_relationship_predicate": (
        pattern_comprehension_with_relationship_predicate
    ),
}
