"""Render and build SEARCH attached to MATCH and OPTIONAL MATCH."""

from __future__ import annotations

import pytest

from cypher_dsl import (
    Builder,
    Configuration,
    CypherWriter,
    DslError,
    FulltextSearch,
    InvalidClauseOrderError,
    Language,
    Parameter,
    Renderer,
    Scope,
    Search,
    UnsupportedFeatureError,
    VectorSearch,
    in_,
    match,
    name,
    node,
    optional_match,
    param,
)
from cypher_dsl.expressions.values import Variable

RENDERER = Renderer.get(Configuration(server_version="2026.10"))
PRETTY = Renderer.get(Configuration(server_version="2026.10", pretty_print=True))
ESCAPED = Renderer.get(Configuration(server_version="2026.10", always_escape_names=True))
MOVIE = node("Movie", name="movie")
EMPLOYEE = node("Employee", name="employee")
REVIEW = node().relationship_to(node(), "REVIEWED", name="review")
MESSAGE = node().relationship_to(node(), "EMAILED", name="message")


def _vector_without_score() -> Builder:
    return match(MOVIE).vector_search("movie", "moviePlots", [1, 2, 3], 4).returning(MOVIE["title"])


def _fulltext_without_score() -> Builder:
    return match(EMPLOYEE).fulltext_search("employee", "namesAndTeams", "nils", 5).returning(EMPLOYEE["team"])


def test_vector_search_renders_for_query_and_limit() -> None:
    assert RENDERER.render(_vector_without_score()).cypher == (
        "CYPHER 25 MATCH (movie:Movie) "
        "SEARCH movie IN (VECTOR INDEX moviePlots FOR [1, 2, 3] LIMIT 4) "
        "RETURN movie.title"
    )


def test_vector_search_renders_the_score_and_outer_where() -> None:
    statement = (
        match(MOVIE)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4, score="similarity")
        .where(name("similarity") > 0.8)
        .returning(MOVIE["title"], name("similarity"))
    )

    assert RENDERER.render(statement).cypher == (
        "CYPHER 25 MATCH (movie:Movie) "
        "SEARCH movie IN (VECTOR INDEX moviePlots FOR [1, 2, 3] LIMIT 4) SCORE AS similarity "
        "WHERE similarity > 0.8 "
        "RETURN movie.title, similarity"
    )


def test_the_score_is_readable_in_a_following_clause() -> None:
    statement = (
        match(MOVIE)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4, score="similarity")
        .with_(name("similarity"))
        .returning(name("similarity"))
    )

    assert RENDERER.render(statement).cypher == (
        "CYPHER 25 MATCH (movie:Movie) "
        "SEARCH movie IN (VECTOR INDEX moviePlots FOR [1, 2, 3] LIMIT 4) SCORE AS similarity "
        "WITH similarity "
        "RETURN similarity"
    )


def test_search_renders_before_an_outer_where_in_either_call_order() -> None:
    where_first = (
        match(MOVIE)
        .where(MOVIE["rating"] >= 7.5)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4)
        .returning(MOVIE["title"])
    )
    search_first = (
        match(MOVIE)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4)
        .where(MOVIE["rating"] >= 7.5)
        .returning(MOVIE["title"])
    )

    expected = (
        "CYPHER 25 MATCH (movie:Movie) "
        "SEARCH movie IN (VECTOR INDEX moviePlots FOR [1, 2, 3] LIMIT 4) "
        "WHERE movie.rating >= 7.5 "
        "RETURN movie.title"
    )
    assert RENDERER.render(where_first).cypher == expected
    assert RENDERER.render(search_first).cypher == expected


def test_optional_match_owns_the_search() -> None:
    statement = (
        optional_match(MOVIE)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4, score="similarity")
        .returning(MOVIE["title"], name("similarity"))
    )

    assert RENDERER.render(statement).cypher == (
        "CYPHER 25 OPTIONAL MATCH (movie:Movie) "
        "SEARCH movie IN (VECTOR INDEX moviePlots FOR [1, 2, 3] LIMIT 4) SCORE AS similarity "
        "RETURN movie.title, similarity"
    )


def test_vector_search_renders_a_relationship_binding() -> None:
    statement = match(REVIEW).vector_search("review", "reviewEmbeddings", [1, 2, 3], 3).returning("review")

    assert RENDERER.render(statement).cypher == (
        "CYPHER 25 MATCH ()-[review:REVIEWED]->() "
        "SEARCH review IN (VECTOR INDEX reviewEmbeddings FOR [1, 2, 3] LIMIT 3) "
        "RETURN review"
    )


def test_vector_search_renders_parameters_and_a_filter() -> None:
    statement = (
        match(MOVIE)
        .vector_search(
            "movie",
            "moviePlots",
            param("query_vector", [1, 2, 3]),
            param("top_k", 4),
            where=MOVIE["rating"] >= param("min_rating", 7.5),
        )
        .returning(MOVIE["title"])
    )

    rendered = RENDERER.render(statement)

    assert rendered.cypher == (
        "CYPHER 25 MATCH (movie:Movie) "
        "SEARCH movie IN (VECTOR INDEX moviePlots FOR $query_vector "
        "WHERE movie.rating >= $min_rating LIMIT $top_k) "
        "RETURN movie.title"
    )
    assert rendered.parameters == {"query_vector": [1, 2, 3], "top_k": 4, "min_rating": 7.5}
    assert rendered.unbound_parameters == frozenset()


def test_fulltext_search_renders_analyzer_skip_limit_and_score() -> None:
    statement = (
        match(EMPLOYEE)
        .fulltext_search("employee", "namesAndTeams", "nils", 5, analyzer="english", skip=1, score="relevance")
        .returning(EMPLOYEE["team"], name("relevance"))
    )

    assert RENDERER.render(statement).cypher == (
        "CYPHER 25 MATCH (employee:Employee) "
        "SEARCH employee IN (FULLTEXT INDEX namesAndTeams FOR 'nils' WITH ANALYZER 'english' SKIP 1 LIMIT 5) "
        "SCORE AS relevance "
        "RETURN employee.team, relevance"
    )


def test_fulltext_search_renders_a_relationship_binding() -> None:
    statement = (
        match(MESSAGE)
        .fulltext_search("message", "communications", "meeting", 5, score="relevance")
        .returning("message", name("relevance"))
    )

    assert RENDERER.render(statement).cypher == (
        "CYPHER 25 MATCH ()-[message:EMAILED]->() "
        "SEARCH message IN (FULLTEXT INDEX communications FOR 'meeting' LIMIT 5) "
        "SCORE AS relevance "
        "RETURN message, relevance"
    )


def test_a_fulltext_index_parameter_renders_without_reaching_the_audit() -> None:
    # Neo4j 2026.10.2 rejects a parameter in a FULLTEXT INDEX clause, so this render is
    # checked on the node rather than recorded as a statement the audit would send.
    search = FulltextSearch("employee", param("index_name", "namesAndTeams"), "nils", 5)
    writer = CypherWriter()
    scope = Scope.root().with_bound(("employee",))

    search.build_cypher(scope, writer)

    assert writer.finish().render() == ("SEARCH employee IN (FULLTEXT INDEX $index_name FOR 'nils' LIMIT 5)")


def test_a_vector_index_parameter_reaches_the_search_node_without_rendering() -> None:
    statement = match(MOVIE).vector_search("movie", param("index_name"), [1, 2, 3], 4).returning(MOVIE["title"]).build()

    search = statement.clauses[0].search

    assert isinstance(search, VectorSearch)
    assert isinstance(search.index, Parameter)


def test_search_identifiers_are_escaped() -> None:
    assert ESCAPED.render(_vector_without_score()).cypher == (
        "CYPHER 25 MATCH (`movie`:`Movie`) "
        "SEARCH `movie` IN (VECTOR INDEX `moviePlots` FOR [1, 2, 3] LIMIT 4) "
        "RETURN `movie`.`title`"
    )


def test_pretty_search_splits_the_clause_and_keeps_nested_indentation() -> None:
    statement = (
        match(MOVIE)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4, where=MOVIE["rating"] >= 7.5, score="similarity")
        .where(name("similarity") > 0.8)
        .returning(MOVIE["title"], MOVIE["rating"], MOVIE["releaseDate"], MOVIE["embedding"])
    )

    assert PRETTY.render(statement).cypher == (
        "CYPHER 25\n"
        "MATCH (movie:Movie)\n"
        "  SEARCH movie IN (\n"
        "    VECTOR INDEX moviePlots\n"
        "    FOR [1, 2, 3]\n"
        "    WHERE movie.rating >= 7.5\n"
        "    LIMIT 4\n"
        "  ) SCORE AS similarity\n"
        "  WHERE similarity > 0.8\n"
        "RETURN movie.title, movie.rating, movie.releaseDate, movie.embedding"
    )


@pytest.mark.parametrize(
    ("language", "prefix"),
    [
        (Language.AUTO, "CYPHER 25 "),
        (Language.NONE, ""),
    ],
)
def test_vector_search_selects_cypher_25(language: Language, prefix: str) -> None:
    configuration = Configuration(server_version="2026.10", language=language)

    rendered = Renderer.get(configuration).render(_vector_without_score())

    assert rendered.cypher.startswith(prefix + "MATCH (movie:Movie) SEARCH ")


def test_vector_search_refuses_a_cypher_5_pin() -> None:
    configuration = Configuration(server_version="2026.10", language=Language.CYPHER_5)

    with pytest.raises(UnsupportedFeatureError, match=r"SEARCH VECTOR INDEX requires CYPHER 25"):
        Renderer.get(configuration).render(_vector_without_score())


def test_vector_search_refuses_a_release_below_2026_01() -> None:
    configuration = Configuration(server_version="2025.12")

    with pytest.raises(UnsupportedFeatureError, match=r"SEARCH VECTOR INDEX requires Neo4j 2026\.01 or later"):
        Renderer.get(configuration).render(_vector_without_score())


def test_vector_search_selects_cypher_25_at_the_2026_01_floor() -> None:
    rendered = Renderer.get(Configuration(server_version="2026.01")).render(_vector_without_score())

    assert rendered.cypher == (
        "CYPHER 25 MATCH (movie:Movie) "
        "SEARCH movie IN (VECTOR INDEX moviePlots FOR [1, 2, 3] LIMIT 4) "
        "RETURN movie.title"
    )


def test_fulltext_search_refuses_a_release_below_2026_09() -> None:
    configuration = Configuration(server_version="2026.08")

    with pytest.raises(UnsupportedFeatureError, match=r"SEARCH FULLTEXT INDEX requires Neo4j 2026\.09 or later"):
        Renderer.get(configuration).render(_fulltext_without_score())


def test_fulltext_search_selects_cypher_25_at_the_2026_09_floor() -> None:
    rendered = Renderer.get(Configuration(server_version="2026.09")).render(_fulltext_without_score())

    assert rendered.cypher == (
        "CYPHER 25 MATCH (employee:Employee) "
        "SEARCH employee IN (FULLTEXT INDEX namesAndTeams FOR 'nils' LIMIT 5) "
        "RETURN employee.team"
    )


def test_an_in_filter_requires_2026_06_but_an_outer_where_in_does_not() -> None:
    in_filter = (
        match(MOVIE)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4, where=in_(MOVIE["rating"], [7.4, 7.7, 8.5]))
        .returning(MOVIE["title"])
    )
    outer_in = (
        match(MOVIE)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4)
        .where(in_(MOVIE["rating"], [7.4, 7.7]))
        .returning(MOVIE["title"])
    )

    with pytest.raises(UnsupportedFeatureError, match=r"SEARCH IN FILTER requires Neo4j 2026\.06 or later"):
        Renderer.get(Configuration(server_version="2026.05")).render(in_filter)

    filtered = Renderer.get(Configuration(server_version="2026.06")).render(in_filter)
    assert "WHERE movie.rating IN [7.4, 7.7, 8.5] LIMIT 4" in filtered.cypher

    unfiltered = Renderer.get(Configuration(server_version="2026.01")).render(outer_in)
    assert unfiltered.cypher.endswith("WHERE movie.rating IN [7.4, 7.7] RETURN movie.title")


def test_search_requires_a_preceding_match() -> None:
    with pytest.raises(InvalidClauseOrderError, match="SEARCH must follow the MATCH or OPTIONAL MATCH"):
        Builder().vector_search("movie", "moviePlots", [1, 2, 3], 4)

    with pytest.raises(InvalidClauseOrderError, match="SEARCH must follow the MATCH or OPTIONAL MATCH"):
        match(MOVIE).returning(MOVIE).fulltext_search("employee", "namesAndTeams", "nils", 5)


@pytest.mark.parametrize("method", ["vector_search", "fulltext_search"])
def test_search_requires_a_limit(method: str) -> None:
    with pytest.raises(TypeError, match="limit"):
        getattr(match(MOVIE), method)("movie", "moviePlots", [1, 2, 3])


def test_one_match_carries_one_search() -> None:
    with pytest.raises(DslError, match="MATCH already has a SEARCH"):
        match(MOVIE).vector_search("movie", "moviePlots", [1, 2, 3], 4).fulltext_search(
            "employee", "namesAndTeams", "nils", 5
        )


def test_search_rejects_values_the_ast_cannot_represent() -> None:
    with pytest.raises(DslError, match="SEARCH binding must be a variable name or a Variable"):
        match(MOVIE).vector_search(42, "moviePlots", [1, 2, 3], 4)

    with pytest.raises(DslError, match="SEARCH index must be an index name or a parameter"):
        match(MOVIE).vector_search("movie", 42, [1, 2, 3], 4)

    with pytest.raises(DslError, match="SEARCH SCORE alias must be a variable name or a Variable"):
        match(MOVIE).vector_search("movie", "moviePlots", [1, 2, 3], 4, score=42)


def test_the_score_is_not_readable_inside_the_search() -> None:
    statement = (
        match(MOVIE)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4, where=name("similarity") > 0.5, score="similarity")
        .returning(MOVIE["title"])
    )

    with pytest.raises(DslError, match="Name 'similarity' is not bound"):
        RENDERER.render(statement)


def test_an_absent_score_alias_is_not_readable_after_the_search() -> None:
    statement = (
        match(MOVIE)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4)
        .where(name("similarity") > 0.5)
        .returning(MOVIE["title"])
    )

    with pytest.raises(DslError, match="Name 'similarity' is not bound"):
        RENDERER.render(statement)


def test_match_does_not_finalise_after_a_search() -> None:
    with pytest.raises(DslError, match="does not finalise"):
        match(MOVIE).vector_search("movie", "moviePlots", [1, 2, 3], 4).build()


def test_search_children_follow_the_order_they_render() -> None:
    vector = VectorSearch(
        "movie",
        "moviePlots",
        [1, 2, 3],
        4,
        where=MOVIE["rating"] >= 7.5,
        score="score",
    )
    fulltext = FulltextSearch(
        "employee",
        param("index_name"),
        "nils",
        5,
        analyzer="english",
        skip=1,
        score="score",
    )

    assert vector.children == (vector.binding, vector.query, vector.where, vector.limit, vector.score)
    assert fulltext.children == (
        fulltext.binding,
        fulltext.index,
        fulltext.query,
        fulltext.analyzer,
        fulltext.skip,
        fulltext.limit,
        fulltext.score,
    )
    assert isinstance(vector.binding, Variable)
    assert isinstance(fulltext.index, Parameter)
    assert isinstance(vector, Search)
    assert isinstance(fulltext, Search)
