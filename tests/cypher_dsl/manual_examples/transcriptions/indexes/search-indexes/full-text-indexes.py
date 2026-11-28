"""Public-DSL transcriptions for the full-text index page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page creates indexes and queries them with
SEARCH or with a procedure call, so the two procedure calls are what the library builds.
"""

from collections.abc import Callable

from cypher_dsl import Statement, call_procedure, name


def query_names_and_teams() -> Statement:
    """Search the names and teams index and return each hit with its score."""
    return (
        call_procedure("db.index.fulltext.queryNodes", "namesAndTeams", "nils")
        .yielding("node", "score")
        .returning(name("node")["name"], name("score"))
        .build()
    )


def query_peer_reviews() -> Statement:
    """Search the peer review index and return each hit with its reviews and score."""
    return (
        call_procedure("db.index.fulltext.queryNodes", "peerReviews", "late")
        .yielding("node", "score")
        .returning(name("node")["name"], name("node")["peerReviews"], name("score"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "indexes/search-indexes/full-text-indexes#query_names_and_teams": query_names_and_teams,
    "indexes/search-indexes/full-text-indexes#query_peer_reviews": query_peer_reviews,
}
