"""Public-DSL transcriptions for the parameters page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/syntax/parameters.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    call_procedure,
    create,
    element_id,
    in_,
    match,
    matches,
    name,
    node,
    param,
    starts_with,
    unwind,
)


def filter_by_name_parameter() -> Statement:
    """Match a person by a name supplied as a parameter."""
    person = node("Person", name="n")
    return match(person).where(person["name"] == param("name")).returning(person).build()


def node_property_from_parameter() -> Statement:
    """Match a person whose property map is supplied as a parameter."""
    return match(node("Person", name="n", properties={"name": param("name")})).returning(name("n")).build()


def filter_by_regex_parameter() -> Statement:
    """Match a person whose name matches a regular expression parameter."""
    person = node("Person", name="n")
    return match(person).where(matches(person["name"], param("regex"))).returning(person["name"]).build()


def filter_by_name_prefix_parameter() -> Statement:
    """Match a person whose name starts with a prefix parameter."""
    person = node("Person", name="n")
    return match(person).where(starts_with(person["name"], param("name"))).returning(person["name"]).build()


def create_node_from_whole_map_parameter() -> Statement:
    """Create a node whose labels and properties come from a whole-map parameter."""
    return create(node(properties=param("props"))).build()


def create_nodes_from_property_list() -> Statement:
    """Create one person per property map in a parameter list."""
    created = node("Person", name="n")
    return (
        unwind(param("props"), name("properties"))
        .create(created)
        .set_(assign(created, name("properties")))
        .returning(created)
        .build()
    )


def replace_properties_from_parameter() -> Statement:
    """Replace the properties of Michaela with a parameter map."""
    person = node("Person", name="n")
    return match(person).where(person["name"] == "Michaela").set_(assign(person, param("props"))).build()


def skip_and_limit_parameters() -> Statement:
    """Read the row window from two parameters."""
    person = node("Person", name="n")
    return match(person).returning(person["name"]).skip(param("s")).limit(param("l")).build()


def filter_by_element_id_parameter() -> Statement:
    """Match a node by its element identifier parameter."""
    any_node = node(name="n")
    return match(any_node).where(element_id(any_node) == param("id")).returning(any_node["name"]).build()


def filter_by_element_id_list_parameter() -> Statement:
    """Match every node whose element identifier is in a parameter list."""
    any_node = node(name="n")
    return match(any_node).where(in_(element_id(any_node), param("ids"))).returning(any_node["name"]).build()


def resample_index() -> Statement:
    """Call the procedure that resamples an index named by a parameter."""
    return call_procedure("db.resampleIndex", param("indexname")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "syntax/parameters#filter_by_name_parameter": filter_by_name_parameter,
    "syntax/parameters#node_property_from_parameter": node_property_from_parameter,
    "syntax/parameters#filter_by_regex_parameter": filter_by_regex_parameter,
    "syntax/parameters#filter_by_name_prefix_parameter": filter_by_name_prefix_parameter,
    "syntax/parameters#create_node_from_whole_map_parameter": create_node_from_whole_map_parameter,
    "syntax/parameters#create_nodes_from_property_list": create_nodes_from_property_list,
    "syntax/parameters#replace_properties_from_parameter": replace_properties_from_parameter,
    "syntax/parameters#skip_and_limit_parameters": skip_and_limit_parameters,
    "syntax/parameters#filter_by_element_id_parameter": filter_by_element_id_parameter,
    "syntax/parameters#filter_by_element_id_list_parameter": filter_by_element_id_list_parameter,
    "syntax/parameters#resample_index": resample_index,
}
