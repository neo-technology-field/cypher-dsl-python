"""Public-DSL transcriptions for the graph functions page in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/graph.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import Statement, fn, name, returning, unwind


def graph_names() -> Statement:
    """List the names of the graphs reachable from the current composite database."""
    return returning(fn("graph.names").alias("name")).build()


def graph_properties_by_name() -> Statement:
    """Read the alias properties of every reachable graph by its name."""
    graph_name = name("name")
    properties = fn("graph.propertiesByName", graph_name).alias("props")
    return unwind(fn("graph.names"), graph_name).returning(graph_name, properties).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/graph#graph_names": graph_names,
    "functions/graph#graph_properties_by_name": graph_properties_by_name,
}
