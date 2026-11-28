"""Public-DSL transcriptions for the vector values page in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/values-and-types/vector.json``; these transcriptions do not restate it. The
``vector`` function and its type constant are called by name, because the library does not
model either as a distinct transcription.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, fn, lit, node, param, raw, returning


def vector_integer() -> Statement:
    """Return an INTEGER vector from a literal list."""
    return returning(fn("vector", lit([1, 2, 3]), 3, raw("INTEGER")).alias("vector")).build()


def vector_integer_parameter() -> Statement:
    """Return an INTEGER8 vector from a bound parameter list."""
    return returning(fn("vector", param("integerList"), 5, raw("INTEGER8")).alias("vector")).build()


def create_integer_vector_property() -> Statement:
    """Create a node whose property holds an INTEGER vector."""
    label = node("Label", name="n", properties={"vectorProp": fn("vector", lit([1, 2, 3]), 3, raw("INTEGER"))})
    return create(label).returning(label["vectorProp"].alias("vectorProp")).build()


def create_float_vector_property() -> Statement:
    """Create a node whose property holds a FLOAT vector built from a parameter."""
    label = node("Label", name="n", properties={"vectorProp": fn("vector", param("floatList"), 5, raw("FLOAT"))})
    return create(label).returning(label["vectorProp"].alias("vectorProp")).build()


def vector_int8_overflow() -> Statement:
    """Return the INT8 vector whose element is outside the type's range."""
    return returning(fn("VECTOR", lit([128]), 1, raw("INT8"))).build()


def vector_float32_precision() -> Statement:
    """Return the FLOAT32 vector the manual uses to show its stored precision."""
    return returning(fn("VECTOR", lit([987374677]), 1, raw("FLOAT32"))).build()


def vector_int_truncation() -> Statement:
    """Return the INT vector the manual uses to show truncation of a float element."""
    return returning(fn("VECTOR", lit([1.2]), 1, raw("INT"))).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "values-and-types/vector#vector_integer": vector_integer,
    "values-and-types/vector#vector_integer_parameter": vector_integer_parameter,
    "values-and-types/vector#create_integer_vector_property": create_integer_vector_property,
    "values-and-types/vector#create_float_vector_property": create_float_vector_property,
    "values-and-types/vector#vector_int8_overflow": vector_int8_overflow,
    "values-and-types/vector#vector_float32_precision": vector_float32_precision,
    "values-and-types/vector#vector_int_truncation": vector_int_truncation,
}
