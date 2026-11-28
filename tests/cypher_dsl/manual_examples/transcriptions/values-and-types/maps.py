"""Public-DSL transcriptions for the maps page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/values-and-types/maps.json``; these transcriptions do not restate it. The page
builds a map literal holding a string and a list of nested maps.
"""

from collections.abc import Callable

from cypher_dsl import Statement, list_, map_, returning


def map_with_nested_list_of_maps() -> Statement:
    """Return a map with a string and a list of two nested maps."""
    return returning(
        map_(
            {
                "key": "Value",
                "listKey": list_(map_({"inner": "Map1"}), map_({"inner": "Map2"})),
            }
        ).alias("map")
    ).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "values-and-types/maps#map_with_nested_list_of_maps": map_with_nested_list_of_maps,
}
