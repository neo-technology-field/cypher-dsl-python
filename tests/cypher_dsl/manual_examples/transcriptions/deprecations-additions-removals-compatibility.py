"""Public-DSL transcriptions for the deprecations, additions and compatibility statements.

Each transcription returns a finalised statement. The page lists the changes a release
made; the SEARCH additions on it are built with ``vector_search`` and ``fulltext_search``.
The expected text for a statement that renders differently lives beside the upstream source
in ``data/deprecations-additions-removals-compatibility.json``.
"""

from collections.abc import Callable

from cypher_dsl import (
    RelationshipDirection,
    Statement,
    in_,
    lit,
    match,
    name,
    node,
    param,
    relationship_pattern,
)


def fulltext_query_score() -> Statement:
    """Search a full-text index and return each hit with its score."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "namesAndTeams", "nils", 5, score="score")
        .returning(employee["name"], name("score"))
        .build()
    )


def vector_in_index_filter_in() -> Statement:
    """Filter a vector search with a membership predicate."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search(
            "movie",
            "moviePlots",
            [1, 2, 3],
            10,
            where=in_(movie["rating"], lit([7.6, 7.7, 8.0])),
        )
        .returning(movie)
        .build()
    )


def vector_in_index_filter_property() -> Statement:
    """Filter a vector search on an indexed property."""
    item = node(name="n")
    return (
        match(item)
        .vector_search("n", "nodeVectorIndex", param("vectorEmbedding"), 5, where=item["prop"] > 10)
        .returning(item)
        .build()
    )


def vector_relationship_index() -> Statement:
    """Read a relationship vector index."""
    relationship = relationship_pattern(node(), node(), RelationshipDirection.OUTGOING, name="r")
    return (
        match(relationship)
        .vector_search("r", "relVectorIndex", param("vectorEmbedding"), 5)
        .returning(name("r"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "deprecations-additions-removals-compatibility#fulltext_query_score": fulltext_query_score,
    "deprecations-additions-removals-compatibility#vector_in_index_filter_in": vector_in_index_filter_in,
    "deprecations-additions-removals-compatibility#vector_in_index_filter_property": vector_in_index_filter_property,
    "deprecations-additions-removals-compatibility#vector_relationship_index": vector_relationship_index,
}
