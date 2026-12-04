"""Public-DSL transcriptions for the full-text index page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page queries its indexes with SEARCH
and with procedure calls, so both forms are transcribed: ``fulltext_search`` for the SEARCH
statements and ``call_procedure`` for the procedure statements. The expected text for a
statement that renders differently lives beside the upstream source in
``data/indexes/search-indexes/full-text-indexes.json``.
"""

from collections.abc import Callable

from cypher_dsl import (
    RelationshipDirection,
    Statement,
    call_procedure,
    fn,
    match,
    name,
    node,
    relationship_pattern,
)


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


def search_names_and_teams_with_score() -> Statement:
    """Search the names and teams index with SEARCH and return each hit with its score."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "namesAndTeams", "nils", 5, score="score")
        .returning(employee["name"], name("score"))
        .build()
    )


def search_communications_with_score() -> Statement:
    """Search the communications relationship index and return each hit with its score."""
    relationship = relationship_pattern(node(), node(), RelationshipDirection.OUTGOING, name="relationship")
    return (
        match(relationship)
        .fulltext_search("relationship", "communications", "meeting", 5, score="score")
        .returning(
            fn("type", name("relationship")),
            name("relationship")["message"],
            name("score"),
        )
        .build()
    )


def search_phrase_with_score() -> Statement:
    """Search for a quoted phrase and return each hit with its score."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "namesAndTeams", '"Nils-Erik"', 5, score="score")
        .returning(employee["name"], name("score"))
        .build()
    )


def search_boolean_with_score() -> Statement:
    """Search with Lucene boolean operators and return each hit with its score."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "namesAndTeams", "nils AND kernel", 5, score="score")
        .returning(employee["name"], employee["team"], name("score"))
        .build()
    )


def search_property_scope_with_score() -> Statement:
    """Restrict a full-text query to one property and return each hit with its score."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "namesAndTeams", 'team:"Operations"', 5, score="score")
        .returning(employee["name"], employee["team"], name("score"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "indexes/search-indexes/full-text-indexes#query_names_and_teams": query_names_and_teams,
    "indexes/search-indexes/full-text-indexes#query_peer_reviews": query_peer_reviews,
    "indexes/search-indexes/full-text-indexes#search_names_and_teams_with_score": search_names_and_teams_with_score,
    "indexes/search-indexes/full-text-indexes#search_communications_with_score": search_communications_with_score,
    "indexes/search-indexes/full-text-indexes#search_phrase_with_score": search_phrase_with_score,
    "indexes/search-indexes/full-text-indexes#search_boolean_with_score": search_boolean_with_score,
    "indexes/search-indexes/full-text-indexes#search_property_scope_with_score": search_property_scope_with_score,
}
