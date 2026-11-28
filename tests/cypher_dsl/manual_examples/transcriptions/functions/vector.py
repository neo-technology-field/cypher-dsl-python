"""Public-DSL transcriptions for the vector functions page in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/vector.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, desc, fn, lit, match, name, node, param, raw, returning


def vector_integer() -> Statement:
    """Return an INTEGER vector from a list of integers."""
    return returning(fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")).alias("vector")).build()


def vector_from_string() -> Statement:
    """Return a FLOAT vector from a string of comma-separated values."""
    return returning(fn("vector", lit("[1.05000e+00, 0.123, 5]"), 3, raw("FLOAT")).alias("vector")).build()


def vector_null_inputs() -> Statement:
    """Return one vector with a null value list and one with a null dimension."""
    return returning(
        fn("vector", raw("null"), 3, raw("FLOAT32")).alias("nullVectorValue"),
        fn("vector", lit([1, 2, 3]), raw("null"), raw("INTEGER8")).alias("nullDimension"),
    ).build()


def create_vector_nodes() -> Statement:
    """Create the three nodes that the similarity query ranks."""
    return create(
        node(
            "Node",
            properties={
                "id": 1,
                "vector": fn("vector", lit([1.0, 4.0, 2.0]), 3, raw("FLOAT32")),
            },
        ),
        node(
            "Node",
            properties={
                "id": 2,
                "vector": fn("vector", lit([3.0, -2.0, 1.0]), 3, raw("FLOAT32")),
            },
        ),
        node(
            "Node",
            properties={
                "id": 3,
                "vector": fn("vector", lit([2.0, 8.0, 3.0]), 3, raw("FLOAT32")),
            },
        ),
    ).build()


def similarity_euclidean_ranking() -> Statement:
    """Rank the nodes by their Euclidean similarity to a query vector."""
    node_pattern = node("Node", name="node")
    score = fn("vector.similarity.euclidean", param("query"), node_pattern["vector"]).alias("score")
    return (
        match(node_pattern)
        .with_(node_pattern, score)
        .returning(node_pattern, name("score"))
        .order_by(desc(name("score")))
        .limit(2)
        .build()
    )


def dimension_count_size() -> Statement:
    """Return the dimension count of an INTEGER8 vector."""
    return returning(
        fn("vector_dimension_count", fn("vector", lit([1, 2, 3]), 3, raw("INTEGER8"))).alias("size")
    ).build()


def distance_cosine() -> Statement:
    """Return the cosine distance between two INTEGER8 vectors."""
    return returning(
        fn(
            "vector_distance",
            fn("vector", lit([1, 2, 3]), 3, raw("INTEGER8")),
            fn("vector", lit([1, 2, 4]), 3, raw("INTEGER8")),
            raw("COSINE"),
        ).alias("distance")
    ).build()


def distance_euclidean() -> Statement:
    """Return the Euclidean distance between two FLOAT32 vectors."""
    return returning(
        fn(
            "vector_distance",
            fn("vector", lit([1.0, 5.0, 3.0, 6.7]), 4, raw("FLOAT32")),
            fn("vector", lit([5.0, 2.5, 3.1, 9.0]), 4, raw("FLOAT32")),
            raw("EUCLIDEAN"),
        )
    ).build()


def norm_euclidean() -> Statement:
    """Return the Euclidean norm of a FLOAT32 vector."""
    return returning(
        fn("vector_norm", fn("vector", lit([1.0, 5.0, 3.0, 6.7]), 4, raw("FLOAT32")), raw("EUCLIDEAN")).alias("norm")
    ).build()


def norm_manhattan() -> Statement:
    """Return the Manhattan norm of a FLOAT32 vector."""
    return returning(
        fn("vector_norm", fn("vector", lit([1.0, 5.0, 3.0, 6.7]), 4, raw("FLOAT32")), raw("MANHATTAN")).alias("norm")
    ).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/vector#vector_integer": vector_integer,
    "functions/vector#vector_from_string": vector_from_string,
    "functions/vector#vector_null_inputs": vector_null_inputs,
    "functions/vector#create_vector_nodes": create_vector_nodes,
    "functions/vector#similarity_euclidean_ranking": similarity_euclidean_ranking,
    "functions/vector#dimension_count_size": dimension_count_size,
    "functions/vector#distance_cosine": distance_cosine,
    "functions/vector#distance_euclidean": distance_euclidean,
    "functions/vector#norm_euclidean": norm_euclidean,
    "functions/vector#norm_manhattan": norm_manhattan,
}
