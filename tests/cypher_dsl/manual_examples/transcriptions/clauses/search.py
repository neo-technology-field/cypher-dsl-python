"""Public-DSL transcriptions for the SEARCH clause page statements in the Cypher Manual.

Each transcription returns a finalised statement. The vector and full-text searches are
built with ``vector_search`` and ``fulltext_search``; the page's setup writes stay
untranscribed. The expected text for a statement that renders differently lives beside the
upstream source in ``data/clauses/search.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import (
    RelationshipDirection,
    Statement,
    fn,
    in_,
    label,
    lit,
    match,
    name,
    node,
    param,
    raw,
    relationship_pattern,
    type_,
)


def vector_query_vector_function() -> Statement:
    """Return four similar films with a vector built by the ``vector`` function."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search("movie", "moviePlots", fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")), 4)
        .returning(movie["title"].alias("title"))
        .build()
    )


def vector_query_list_value() -> Statement:
    """Return four similar films with a list literal as the query vector."""
    movie = node("Movie", name="movie")
    return (
        match(movie).vector_search("movie", "moviePlots", [1, 2, 3], 4).returning(movie["title"].alias("title")).build()
    )


def vector_query_parameter() -> Statement:
    """Return four similar films with a parameter as the query vector."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search("movie", "moviePlots", param("snowWhiteEmbedding"), 4)
        .returning(movie["title"].alias("title"))
        .build()
    )


def vector_query_property() -> Statement:
    """Return four films similar to the embedding of a matched film."""
    snow_white = node("Movie", name="snowWhite", properties={"title": "Snow White"})
    movie = node("Movie", name="movie")
    return (
        match(snow_white)
        .match(movie)
        .vector_search("movie", "moviePlots", snow_white["embedding"], 4)
        .returning(movie["title"].alias("title"))
        .build()
    )


def vector_query_score() -> Statement:
    """Return four similar films with their similarity score."""
    snow_white = node("Movie", name="snowWhite", properties={"title": "Snow White"})
    movie = node("Movie", name="movie")
    return (
        match(snow_white)
        .match(movie)
        .vector_search("movie", "moviePlots", snow_white["embedding"], 4, score="similarityScore")
        .returning(movie["title"].alias("title"), name("similarityScore"))
        .build()
    )


def vector_query_label_expression() -> Statement:
    """Return similar films whose pattern carries a label expression."""
    movie = node(label("Movie") & label("Favorite"), name="movie")
    return (
        match(movie)
        .vector_search("movie", "moviePlots", fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")), 4)
        .returning(movie["title"].alias("title"))
        .build()
    )


def vector_query_property_predicate() -> Statement:
    """Return similar films whose pattern carries a property predicate."""
    movie = node(
        "Movie",
        name="movie",
        properties={"releaseDate": fn("date", lit("2013-11-10"))},
    )
    return (
        match(movie)
        .vector_search("movie", "moviePlots", fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")), 4)
        .returning(movie["title"].alias("title"))
        .build()
    )


def vector_where_before_search() -> Statement:
    """Filter the pattern with a WHERE before the search that the builder still renders after it."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .where(movie["releaseDate"] > fn("date", lit("1990")))
        .vector_search("movie", "moviePlots", fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")), 4)
        .returning(movie["title"].alias("title"), movie["releaseDate"]["year"].alias("year"))
        .build()
    )


def vector_where_after_search() -> Statement:
    """Post-filter the search result with a WHERE after the SEARCH."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search("movie", "moviePlots", fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")), 4)
        .where(movie["releaseDate"] > fn("date", lit("1990")))
        .returning(movie["title"].alias("title"), movie["releaseDate"]["year"].alias("year"))
        .build()
    )


def vector_in_index_filter() -> Statement:
    """Filter inside the vector index search."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search(
            "movie",
            "moviePlots",
            fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")),
            4,
            where=movie["releaseDate"] > fn("date", lit("1990")),
        )
        .returning(movie["title"].alias("title"), movie["releaseDate"]["year"].alias("year"))
        .build()
    )


def vector_in_index_filter_and_post_filter() -> Statement:
    """Combine an in-index filter with a post-filter."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search(
            "movie",
            "moviePlots",
            fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")),
            4,
            where=movie["releaseDate"] > fn("date", lit("1990")),
        )
        .where(movie["rating"] > 7.5)
        .returning(
            movie["title"].alias("title"),
            movie["releaseDate"]["year"].alias("year"),
            movie["rating"].alias("rating"),
        )
        .build()
    )


def vector_in_index_filter_conjunction() -> Statement:
    """Join two in-index property predicates with AND."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search(
            "movie",
            "moviePlots",
            fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")),
            4,
            where=(movie["releaseDate"] > fn("date", lit("1948"))) & (fn("date", lit("2010")) > movie["releaseDate"]),
        )
        .returning(movie["title"].alias("title"), movie["releaseDate"]["year"].alias("year"))
        .build()
    )


def vector_in_index_filter_property_source() -> Statement:
    """Compare in-index predicates against a property of the source pattern."""
    snow_white = node("Movie", name="snowWhite", properties={"title": "Snow White"})
    movie = node("Movie", name="movie")
    return (
        match(snow_white)
        .match(movie)
        .vector_search(
            "movie",
            "moviePlots",
            snow_white["embedding"],
            4,
            where=(movie["releaseDate"] < fn("date", lit("2000"))) & (movie["rating"] >= snow_white["rating"]),
        )
        .returning(
            movie["title"].alias("title"),
            movie["releaseDate"]["year"].alias("year"),
            movie["rating"].alias("rating"),
        )
        .build()
    )


def vector_in_index_filter_in() -> Statement:
    """Filter the vector search with a membership predicate."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search(
            "movie",
            "moviePlots",
            fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")),
            4,
            where=in_(movie["rating"], lit([7.4, 7.7, 8.5])),
        )
        .returning(movie["title"].alias("title"), movie["rating"].alias("rating"))
        .build()
    )


def vector_in_index_filter_other_variable() -> Statement:
    """Show the manual's rejected variable mismatch in an in-index predicate."""
    other = node("Movie", name="m", properties={"name": "Snow White"})
    movie = node("Movie", name="movie")
    return (
        match(other)
        .match(movie)
        .vector_search(
            "movie",
            "moviePlots",
            fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")),
            4,
            where=other["rating"] > 8,
        )
        .returning(movie["title"].alias("title"))
        .build()
    )


def vector_in_index_filter_property_not_indexed() -> Statement:
    """Show the manual's rejected property that the index does not carry."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search(
            "movie",
            "moviePlots",
            fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")),
            4,
            where=(movie["rating"] > 8) & (movie["title"] > lit("L")),
        )
        .returning(movie["title"].alias("title"), movie["rating"].alias("rating"))
        .build()
    )


def vector_query_dimension_mismatch() -> Statement:
    """Show the manual's rejected query vector with the wrong dimension."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search("movie", "moviePlots", fn("vector", lit([1, 2]), 2, raw("INTEGER")), 4)
        .returning(movie["title"].alias("title"))
        .build()
    )


def vector_query_null_property() -> Statement:
    """Show a query vector read from a property that may be missing."""
    snow_white = node("Movie", name="snowWhite", properties={"title": "Snow White"})
    movie = node("Movie", name="movie")
    return (
        match(snow_white)
        .match(movie)
        .vector_search("movie", "moviePlots", snow_white["prop"], 4)
        .returning(movie["title"].alias("title"))
        .build()
    )


def vector_optional_match_null_query() -> Statement:
    """Show an optional match whose query vector is null."""
    snow_white = node("Movie", name="snowWhite", properties={"title": "Snow White"})
    movie = node("Movie", name="movie")
    return (
        match(snow_white)
        .optional_match(movie)
        .vector_search("movie", "moviePlots", snow_white["prop"], 4)
        .returning(movie["title"].alias("title"))
        .build()
    )


def vector_binding_from_earlier_match() -> Statement:
    """Show the manual's rejected binding variable that an earlier clause declared."""
    movie = node("Movie", name="movie")
    other = node("Movie", name="m", properties={"name": "Snow White"})
    return (
        match(movie)
        .match(other)
        .vector_search("movie", "moviePlots", other["embedding"], 4)
        .returning(movie["title"].alias("title"))
        .build()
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


def fulltext_query_skip() -> Statement:
    """Skip the first full-text hit."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "namesAndTeams", "Nils", 1, skip=1)
        .returning(employee["name"].alias("name"), employee["team"].alias("team"))
        .build()
    )


def fulltext_query_relationship() -> Statement:
    """Search a relationship full-text index."""
    relationship = relationship_pattern(node(), node(), RelationshipDirection.OUTGOING, name="relationship")
    return (
        match(relationship)
        .fulltext_search("relationship", "communications", "meeting", 5, score="score")
        .returning(
            type_(name("relationship")),
            name("relationship")["message"],
            name("score"),
        )
        .build()
    )


def fulltext_query_phrase() -> Statement:
    """Search for a quoted phrase."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "namesAndTeams", '"Nils-Erik"', 5, score="score")
        .returning(employee["name"], name("score"))
        .build()
    )


def fulltext_query_boolean() -> Statement:
    """Search with Lucene boolean operators."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "namesAndTeams", "nils AND kernel", 5, score="score")
        .returning(employee["name"], employee["team"], name("score"))
        .build()
    )


def fulltext_query_property_scope() -> Statement:
    """Restrict a full-text query to one property."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "namesAndTeams", 'team:"Operations"', 5, score="score")
        .returning(employee["name"], employee["team"], name("score"))
        .build()
    )


def fulltext_query_list_values() -> Statement:
    """Search an index over a list of strings."""
    employee = node(name="node")
    return (
        match(employee)
        .fulltext_search("node", "reviews", "late", 5, score="score")
        .returning(employee["name"], employee["peerReviews"], name("score"))
        .build()
    )


def fulltext_query_analyzer() -> Statement:
    """Search a relationship index with an analyzer."""
    relationship = relationship_pattern(node(), node(), RelationshipDirection.OUTGOING, name="relationship")
    return (
        match(relationship)
        .fulltext_search("relationship", "communications", "reportedly", 5, analyzer="english", score="score")
        .returning(
            type_(name("relationship")),
            name("relationship")["message"],
            name("score"),
        )
        .build()
    )


def vector_query_self_reference() -> Statement:
    """Show the manual's rejected query vector that references the binding variable."""
    movie = node("Movie", name="movie")
    return (
        match(movie)
        .vector_search("movie", "moviePlots", movie["embedding"], 4)
        .returning(movie["title"].alias("title"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/search#vector_query_vector_function": vector_query_vector_function,
    "clauses/search#vector_query_list_value": vector_query_list_value,
    "clauses/search#vector_query_parameter": vector_query_parameter,
    "clauses/search#vector_query_property": vector_query_property,
    "clauses/search#vector_query_score": vector_query_score,
    "clauses/search#vector_query_label_expression": vector_query_label_expression,
    "clauses/search#vector_query_property_predicate": vector_query_property_predicate,
    "clauses/search#vector_where_before_search": vector_where_before_search,
    "clauses/search#vector_where_after_search": vector_where_after_search,
    "clauses/search#vector_in_index_filter": vector_in_index_filter,
    "clauses/search#vector_in_index_filter_and_post_filter": vector_in_index_filter_and_post_filter,
    "clauses/search#vector_in_index_filter_conjunction": vector_in_index_filter_conjunction,
    "clauses/search#vector_in_index_filter_property_source": vector_in_index_filter_property_source,
    "clauses/search#vector_in_index_filter_in": vector_in_index_filter_in,
    "clauses/search#vector_in_index_filter_other_variable": vector_in_index_filter_other_variable,
    "clauses/search#vector_in_index_filter_property_not_indexed": vector_in_index_filter_property_not_indexed,
    "clauses/search#vector_query_dimension_mismatch": vector_query_dimension_mismatch,
    "clauses/search#vector_query_null_property": vector_query_null_property,
    "clauses/search#vector_optional_match_null_query": vector_optional_match_null_query,
    "clauses/search#vector_binding_from_earlier_match": vector_binding_from_earlier_match,
    "clauses/search#fulltext_query_score": fulltext_query_score,
    "clauses/search#fulltext_query_skip": fulltext_query_skip,
    "clauses/search#fulltext_query_relationship": fulltext_query_relationship,
    "clauses/search#fulltext_query_phrase": fulltext_query_phrase,
    "clauses/search#fulltext_query_boolean": fulltext_query_boolean,
    "clauses/search#fulltext_query_property_scope": fulltext_query_property_scope,
    "clauses/search#fulltext_query_list_values": fulltext_query_list_values,
    "clauses/search#fulltext_query_analyzer": fulltext_query_analyzer,
    "clauses/search#vector_query_self_reference": vector_query_self_reference,
}
