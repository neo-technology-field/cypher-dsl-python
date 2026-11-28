"""Public-DSL transcriptions for the label expression predicate statements in the Cypher Manual.

Each transcription returns a finalised statement. The page's setup graph writes label expressions
in CREATE, which the transcriptions refuse, so that entry carries no transcription.
"""

from collections.abc import Callable

from cypher_dsl import Statement, fn, has_label, is_labeled, label, match, name, node


def one_label() -> Statement:
    """Test one label in a projection."""
    person = node("Person", name="p")
    return (
        match(person).returning(person["name"].alias("name"), has_label(person, "Manager").alias("isManager")).build()
    )


def a_label_disjunction() -> Statement:
    """Test three labels as a disjunction."""
    person = node("Person", name="p")
    terms = label("Manager") | label("Director") | label("CEO")
    return match(person).returning(person["name"].alias("name"), has_label(person, terms).alias("isManager")).build()


def a_negated_label() -> Statement:
    """Test that a related node does not hold one label."""
    person = node("Person", name="p")
    other = node(name="m")
    return (
        match(person.relationship_to(other, name="r"))
        .returning(person["name"].alias("name"), has_label(other, ~label("CEO")).alias("doesNotWorkDirectlyForTheCEO"))
        .build()
    )


def a_negated_label_on_an_optional_match() -> Statement:
    """Test a negated label on a node an OPTIONAL MATCH may leave unbound."""
    person = node("Person", name="p")
    other = node(name="m")
    return (
        match(person)
        .optional_match(node(name="p").relationship_to(other, name="r"))
        .returning(person["name"].alias("name"), has_label(other, ~label("CEO")).alias("doesNotWorkDirectlyForTheCEO"))
        .build()
    )


def a_coalesced_negated_label() -> Statement:
    """Fall back to false when the optional node is null."""
    person = node("Person", name="p")
    other = node(name="m")
    return (
        match(person)
        .optional_match(node(name="p").relationship_to(other, name="r"))
        .returning(
            person["name"].alias("name"),
            fn("coalesce", has_label(other, ~label("CEO")), False).alias("doesNotWorkDirectlyForTheCEO"),
        )
        .build()
    )


def one_relationship_type() -> Statement:
    """Test one relationship type in a projection."""
    person = node("Person", name="p")
    relationship = person.relationship_to(node(), name="r")
    return (
        match(relationship)
        .returning(person["name"].alias("name"), has_label(name("r"), "WORKS_FOR").alias("isNotManager"))
        .build()
    )


def a_relationship_type_disjunction() -> Statement:
    """Test two relationship types as a disjunction on an optional match."""
    person = node("Person", name="p")
    relationship = node(name="r")
    incoming = node().relationship_to(person, name="r")
    terms = label("WORKS_FOR") | label("REPORTS_TO")
    return (
        match(person)
        .optional_match(incoming)
        .returning(
            person["name"].alias("name"),
            fn("coalesce", has_label(relationship, terms), False).alias("hasReports"),
        )
        .distinct()
        .build()
    )


def is_labeled_predicate() -> Statement:
    """Test one label with the IS LABELED form."""
    person = node("Person", name="p")
    return (
        match(person).returning(person["name"].alias("name"), is_labeled(person, "Manager").alias("isManager")).build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/predicates/label-expression-predicates#one_label": one_label,
    "expressions/predicates/label-expression-predicates#a_label_disjunction": a_label_disjunction,
    "expressions/predicates/label-expression-predicates#a_negated_label": a_negated_label,
    "expressions/predicates/label-expression-predicates#a_negated_label_on_an_optional_match": (
        a_negated_label_on_an_optional_match
    ),
    "expressions/predicates/label-expression-predicates#a_coalesced_negated_label": a_coalesced_negated_label,
    "expressions/predicates/label-expression-predicates#one_relationship_type": one_relationship_type,
    "expressions/predicates/label-expression-predicates#a_relationship_type_disjunction": (
        a_relationship_type_disjunction
    ),
    "expressions/predicates/label-expression-predicates#is_labeled_predicate": is_labeled_predicate,
}
