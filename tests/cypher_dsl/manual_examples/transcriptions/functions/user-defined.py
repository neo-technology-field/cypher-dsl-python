"""Public-DSL transcriptions for the user-defined functions page in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/user-defined.json``; these transcriptions do not restate it. Both calls
name a qualified function the library does not model, so they go through ``fn``.
"""

from collections.abc import Callable

from cypher_dsl import Statement, fn, match, node


def join_member_names() -> Statement:
    """Return every member name joined by the example user-defined function."""
    member = node("Member", name="n")
    joined = fn("org.neo4j.function.example.join", fn("collect", member["name"]))
    return match(member).returning(joined.alias("members")).build()


def longest_member_name() -> Statement:
    """Return the longest member name through the example user-defined function."""
    member = node("Member", name="n")
    longest = fn("org.neo4j.function.example.longestString", member["name"])
    return match(member).returning(longest.alias("member")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/user-defined#join_member_names": join_member_names,
    "functions/user-defined#longest_member_name": longest_member_name,
}
