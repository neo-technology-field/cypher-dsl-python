"""Public-DSL transcriptions for the clause composition page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page joins read, write and CALL clauses in
one query, so several transcriptions chain clauses that the individual clause pages show alone.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    asterisk,
    count,
    create,
    lit,
    match,
    name,
    node,
    starts_with,
    union,
    unwind,
    with_,
)


def two_matches() -> Statement:
    """Match a person, then extend the pattern from the same name in a second clause."""
    john = node("Person", properties={"name": "John"}, name="john")
    friend = node(name="friend")
    return (
        match(john)
        .match(node(name="john").relationship_to(friend, "FRIEND"))
        .returning(friend["name"].alias("friendName"))
        .build()
    )


def friends_at_two_degrees() -> Statement:
    """Count friends of friends by writing a property in two SET clauses."""
    john = node("Person", properties={"name": "John"}, name="j")
    friend = node(name="f")
    of_friend = node(name="f2")
    return (
        match(john.relationship_to(friend, "FRIEND"))
        .set_(assign(friend["degreesFromJohn"], 1))
        .match(node(name="f").relationship_to(of_friend, "FRIEND"))
        .set_(assign(of_friend["degreesFromJohn"], friend["degreesFromJohn"] + 1))
        .returning(
            friend["name"].alias("friendName"),
            friend["degreesFromJohn"].alias("friendDegree"),
            of_friend["name"].alias("friendOfFriendName"),
            of_friend["degreesFromJohn"].alias("friendOfFriendDegree"),
        )
        .build()
    )


def create_friend_of_each_john() -> Statement:
    """Filter people by name, then create a friend for each of them."""
    person = node("Person", name="j")
    friend = node("Person", name="jj", properties={"name": "Jay-jay"})
    return (
        match(person)
        .where(starts_with(person["name"], "J"))
        .create(node(name="j").relationship_to(friend, "FRIEND"))
        .build()
    )


def unwind_then_create_then_count() -> Statement:
    """Create one dog per unwound name, then count every dog."""
    return (
        unwind(lit(["Max", "Lune"]), name("dogName"))
        .create(node("Dog", name="n", properties={"name": name("dogName")}))
        .with_(name("n"))
        .match(node("Dog", name="d"))
        .returning(count(asterisk()))
        .build()
    )


def union_of_counts() -> Statement:
    """Count a created person in one union branch and the matching people in the other."""
    created = create(node("Person", name="jj", properties={"name": "Jay-jay"})).returning(
        count(asterisk()).alias("count")
    )
    person = node("Person", name="j")
    matched = match(person).where(starts_with(person["name"], "J")).returning(count(asterisk()).alias("count"))
    return union(created, matched).build()


def call_collects_friends() -> Statement:
    """Collect each friend's name into a list through a CALL subquery."""
    john = node("Person", properties={"name": "John"}, name="john")
    friend = node(name="friend")
    body = with_(name("john")["friends"].alias("friends")).set_(
        assign(name("john")["friends"], name("friends") + name("friend")["name"])
    )
    return (
        match(john)
        .set_(assign(john["friends"], lit([])))
        .with_(john)
        .match(node(name="john").relationship_to(friend, "FRIEND"))
        .with_(name("john"), name("friend"))
        .call(body, imports=("john", "friend"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/clause-composition#two_matches": two_matches,
    "clauses/clause-composition#friends_at_two_degrees": friends_at_two_degrees,
    "clauses/clause-composition#create_friend_of_each_john": create_friend_of_each_john,
    "clauses/clause-composition#unwind_then_create_then_count": unwind_then_create_then_count,
    "clauses/clause-composition#union_of_counts": union_of_counts,
    "clauses/clause-composition#call_collects_friends": call_collects_friends,
}
