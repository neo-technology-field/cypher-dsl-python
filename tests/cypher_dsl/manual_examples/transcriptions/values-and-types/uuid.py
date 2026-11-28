"""Public-DSL transcriptions for the UUID page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/values-and-types/uuid.json``; these transcriptions do not restate it. ``uuid`` is
a function invocation whose argument is a string literal or a parameter, and it may be the
value of a property map in a node pattern.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, fn, node, param, returning

UUID_TEXT = "550e8400-e29b-41d4-a716-446655440000"


def uuid_from_string() -> Statement:
    """Return a UUID built from a string literal."""
    return returning(fn("uuid", UUID_TEXT).alias("uuid")).build()


def uuid_from_parameter() -> Statement:
    """Return a UUID built from a string parameter."""
    return returning(fn("uuid", param("uuidAsString")).alias("uuid")).build()


def create_uuid_property() -> Statement:
    """Create a node whose property is a UUID built from a string literal."""
    labelled = node("Label", name="n", properties={"uuidProp": fn("uuid", UUID_TEXT)})
    return create(labelled).returning(labelled["uuidProp"].alias("uuidProp")).build()


def create_uuid_property_from_parameter() -> Statement:
    """Create a node whose property is a UUID built from a string parameter."""
    labelled = node("Label", name="n", properties={"uuidProp": fn("uuid", param("uuidString"))})
    return create(labelled).returning(labelled["uuidProp"].alias("uuidProp")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "values-and-types/uuid#uuid_from_string": uuid_from_string,
    "values-and-types/uuid#uuid_from_parameter": uuid_from_parameter,
    "values-and-types/uuid#create_uuid_property": create_uuid_property,
    "values-and-types/uuid#create_uuid_property_from_parameter": create_uuid_property_from_parameter,
}
