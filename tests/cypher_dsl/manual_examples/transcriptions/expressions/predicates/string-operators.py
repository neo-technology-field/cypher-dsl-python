"""Public-DSL transcriptions for the string predicate statements in the Cypher Manual.

Each transcription returns a finalised statement. The page also shows the IS NORMALIZED predicates,
which the transcriptions do not emit.
"""

from collections.abc import Callable

from cypher_dsl import Statement, contains, create, ends_with, match, matches, node, starts_with


def setup_example_graph() -> Statement:
    """Create the people the string examples query."""
    alice = node(
        "Person",
        name="alice",
        properties={"name": "Alice", "age": 65, "role": "Project manager", "email": "alice@company.com"},
    )
    cecil = node(
        "Person",
        name="cecil",
        properties={"name": "Cecil", "age": 25, "role": "Software developer", "email": "cecil@private.se"},
    )
    cecilia = node("Person", name="cecilia", properties={"name": "Cecilia", "age": 31, "role": "Software developer"})
    charlie = node("Person", name="charlie", properties={"name": "Charlie", "age": 61, "role": "Security engineer"})
    daniel = node(
        "Person",
        name="daniel",
        properties={"name": "Daniel", "age": 39, "role": "Director", "email": "daniel@company.com"},
    )
    eskil = node(
        "Person", name="eskil", properties={"name": "Eskil", "age": 39, "role": "CEO", "email": "eskil@company.com"}
    )
    return create(alice, cecil, cecilia, charlie, daniel, eskil).build()


def starts_with_c() -> Statement:
    """Keep the names that start with C."""
    person = node("Person", name="n")
    return match(person).where(starts_with(person["name"], "C")).returning(person["name"].alias("name")).build()


def ends_with_developer() -> Statement:
    """Keep the roles that end with developer."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(ends_with(person["role"], "developer"))
        .returning(person["name"].alias("name"), person["role"].alias("role"))
        .build()
    )


def contains_eng() -> Statement:
    """Keep the roles that contain eng."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(contains(person["role"], "eng"))
        .returning(person["name"].alias("name"), person["role"].alias("role"))
        .build()
    )


def regex_company_email() -> Statement:
    """Keep the company email addresses by regular expression."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(matches(person["email"], ".*@company.com"))
        .returning(person["name"].alias("name"), person["email"].alias("email"))
        .build()
    )


def regex_case_insensitive() -> Statement:
    """Match a name case-insensitively by regular expression."""
    person = node("Person", name="n")
    return match(person).where(matches(person["name"], "(?i)CEC.*")).returning(person["name"]).build()


def regex_private_email() -> Statement:
    """Match the private email addresses by regular expression."""
    person = node("Person", name="n")
    return (
        match(person)
        .where(matches(person["email"], ".*\\.se"))
        .returning(person["name"].alias("name"), person["email"].alias("email"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/predicates/string-operators#setup_example_graph": setup_example_graph,
    "expressions/predicates/string-operators#starts_with_c": starts_with_c,
    "expressions/predicates/string-operators#ends_with_developer": ends_with_developer,
    "expressions/predicates/string-operators#contains_eng": contains_eng,
    "expressions/predicates/string-operators#regex_company_email": regex_company_email,
    "expressions/predicates/string-operators#regex_case_insensitive": regex_case_insensitive,
    "expressions/predicates/string-operators#regex_private_email": regex_private_email,
}
