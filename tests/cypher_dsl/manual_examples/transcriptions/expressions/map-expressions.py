"""Public-DSL transcriptions for the map expression page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/expressions/map-expressions.json``; these transcriptions do not restate it. The
page builds map literals, property and subscript access, map merging and map projections.
A map comprehension has no transcription, and two examples bind their names with ``LET``, which
the transcriptions do not emit.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    count,
    create,
    fn,
    list_comprehension,
    lit,
    map_,
    map_projection,
    match,
    name,
    node,
    param,
    size,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people, films and ACTED_IN relationships the map examples query."""
    keanu = node(
        "Person",
        name="keanu",
        properties={"name": "Keanu Reeves", "nationality": "Canadian"},
    )
    carrie_anne = node("Person", name="carrieAnne", properties={"name": "Carrie-Anne Moss"})
    revolutions = node(
        "Movie",
        name="theMatrixRevolutions",
        properties={"title": "The Matrix Revolutions", "released": 2003},
    )
    reloaded = node(
        "Movie",
        name="theMatrixReloaded",
        properties={"title": "The Matrix Reloaded", "released": 2003},
    )
    the_matrix = node("Movie", name="theMatrix", properties={"title": "The Matrix", "released": 1999})
    devils_advocate = node(
        "Movie",
        name="theDevilsAdvocate",
        properties={"title": "The Devils Advocate", "released": 1997},
    )
    resurrections = node(
        "Movie",
        name="theMatrixResurrections",
        properties={"title": "The Matrix Resurrections", "released": 2021},
    )
    return create(
        keanu,
        carrie_anne,
        revolutions,
        reloaded,
        the_matrix,
        devils_advocate,
        resurrections,
        keanu.relationship_to(the_matrix, "ACTED_IN"),
        keanu.relationship_to(revolutions, "ACTED_IN"),
        keanu.relationship_to(reloaded, "ACTED_IN"),
        keanu.relationship_to(resurrections, "ACTED_IN"),
        keanu.relationship_to(devils_advocate, "ACTED_IN"),
        carrie_anne.relationship_to(the_matrix, "ACTED_IN"),
        carrie_anne.relationship_to(revolutions, "ACTED_IN"),
        carrie_anne.relationship_to(reloaded, "ACTED_IN"),
        carrie_anne.relationship_to(resurrections, "ACTED_IN"),
    ).build()


def read_map_properties() -> Statement:
    """Read two statically named entries of a map bound by WITH."""
    values = name("map")
    return (
        with_(map_({"a": 10, "b": 20, "c": 30}).alias("map"))
        .returning(values["a"].alias("firstValue"), values["c"].alias("lastValue"))
        .build()
    )


def read_nested_map_property() -> Statement:
    """Read an outer entry and a property of an inner map."""
    values = name("map")
    return (
        with_(
            map_(
                {
                    "a": 10,
                    "b": 20,
                    "c": 30,
                    "innerMap": map_({"x": 100, "y": 200, "z": 300}),
                }
            ).alias("map")
        )
        .returning(values["a"].alias("firstOuterValue"), values["innerMap"]["y"].alias("secondInnerValue"))
        .build()
    )


def return_node_property_map() -> Statement:
    """Return a matched node as a map of its properties and read one property."""
    person = node("Person", name="p")
    return (
        match(person).returning(name("p").alias("nodePropertyMaps"), person["name"].alias("accessedMapValue")).build()
    )


def read_dynamic_key() -> Statement:
    """Read a map entry whose key is a string bound by WITH."""
    values = name("map")
    key = name("dynamicKey")
    return (
        with_(map_({"a": 10, "b": 20, "c": 30}).alias("map"), lit("a").alias("dynamicKey"))
        .returning(values[key].alias("dynamicValue"))
        .build()
    )


def read_parameter_key() -> Statement:
    """Read a map entry whose key is supplied as a parameter."""
    return (
        with_(map_({"a": 10, "b": 20, "c": 30}).alias("map"))
        .returning(name("map")[param("dynamicKey")].alias("dynamicValue"))
        .build()
    )


def read_nested_dynamic_key() -> Statement:
    """Read an entry of an inner map through a key bound by WITH."""
    values = name("map")
    key = name("dynamicInnerKey")
    return (
        with_(
            map_(
                {
                    "a": 10,
                    "b": 20,
                    "c": 30,
                    "innerMap": map_({"x": 100, "y": 200, "z": 300}),
                }
            ).alias("map"),
            lit("z").alias("dynamicInnerKey"),
        )
        .returning(values["innerMap"][key].alias("dynamicInnerValue"))
        .build()
    )


def read_keys_from_list() -> Statement:
    """Read the entries a list of keys selects with a list comprehension."""
    key = name("key")
    values = name("map")
    return (
        with_(
            map_({"a": 10, "b": 20, "c": 30}).alias("map"),
            lit(["a", "c"]).alias("dynamicKeys"),
        )
        .returning(list_comprehension(key, name("dynamicKeys"), result=values[key]).alias("dynamicValue"))
        .build()
    )


def read_missing_dynamic_key() -> Statement:
    """Read a map entry by a key the map does not hold."""
    values = name("map")
    key = name("dynamicKey")
    return (
        with_(map_({"a": 10, "b": 20, "c": 30}).alias("map"), lit("z").alias("dynamicKey"))
        .returning(values[key].alias("dynamicValue"))
        .build()
    )


def merge_maps() -> Statement:
    """Merge two disjoint maps bound by WITH."""
    return (
        with_(
            map_({"a": 10, "b": 20, "c": 30}).alias("map1"),
            map_({"d": 40, "e": 50, "f": 60}).alias("map2"),
        )
        .returning((name("map1") + name("map2")).alias("mergedMaps"))
        .build()
    )


def merge_map_with_null() -> Statement:
    """Merge a map with a null value bound by WITH."""
    return (
        with_(map_({"a": 10, "b": 20, "c": 30}).alias("map1"), lit(None).alias("map2"))
        .returning((name("map1") + name("map2")).alias("mergedMaps"))
        .build()
    )


def merge_overlapping_maps() -> Statement:
    """Merge two maps that share keys, with the second map winning."""
    return (
        with_(
            map_({"a": 10, "b": 20, "c": 30}).alias("map1"),
            map_({"a": 40, "b": 50}).alias("map2"),
        )
        .returning((name("map1") + name("map2")).alias("mergedMaps"))
        .build()
    )


def project_map_properties() -> Statement:
    """Project two entries of a map bound by WITH."""
    return (
        with_(map_({"a": 10, "b": 20, "c": 30}).alias("map"))
        .returning(map_projection(name("map"), properties=("a", "c")).alias("projectedMap"))
        .build()
    )


def collect_projected_movies() -> Statement:
    """Collect a projected map of each film an actor acted in."""
    person = node("Person", name="p")
    movie = node("Movie", name="m")
    projected = map_projection(movie, properties=("title", "released"))
    return (
        match(person.relationship_to(movie, "ACTED_IN"))
        .returning(person["name"].alias("actor"), fn("collect", projected).alias("movies"))
        .build()
    )


def project_map_entry_and_sum() -> Statement:
    """Project one entry as it stands and another as the sum of three map entries."""
    values = name("map")
    return (
        with_(map_({"a": 10, "b": 20, "c": 30}).alias("map"))
        .returning(
            map_projection(
                values,
                entries={"a": values["a"], "valueSum": values["a"] + values["b"] + values["c"]},
            ).alias("projectedMap")
        )
        .build()
    )


def project_details_with_count() -> Statement:
    """Project a person's name and the number of films they acted in."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    movie = node("Movie", name="movie")
    details = map_projection(
        name("keanu"),
        properties=("name",),
        entries={"totalMovies": size(name("movies"))},
    )
    return (
        match(keanu.relationship_to(movie, "ACTED_IN"))
        .with_(name("keanu"), fn("collect", name("movie")).alias("movies"))
        .returning(details.alias("keanuDetails"))
        .build()
    )


def project_count_and_name() -> Statement:
    """Project each actor's film count and name."""
    actor = node("Person", name="actor")
    movie = node("Movie", name="movie")
    return (
        match(actor.relationship_to(movie, "ACTED_IN"))
        .with_(name("actor"), count(movie).alias("totalMovies"))
        .returning(
            map_projection(name("actor"), properties=("name",), entries={"totalMovies": name("totalMovies")}).alias(
                "nameAndMovies"
            )
        )
        .build()
    )


def project_all_map_entries() -> Statement:
    """Project every entry of a map bound by WITH."""
    return (
        with_(map_({"a": 10, "b": 20, "c": 30}).alias("map"))
        .returning(map_projection(name("map"), all_properties=True).alias("projectedMap"))
        .build()
    )


def project_all_node_properties() -> Statement:
    """Project every property of a matched node."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    return match(keanu).returning(map_projection(keanu, all_properties=True).alias("allKeanuProperties")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/map-expressions#setup_example_graph": setup_example_graph,
    "expressions/map-expressions#read_map_properties": read_map_properties,
    "expressions/map-expressions#read_nested_map_property": read_nested_map_property,
    "expressions/map-expressions#return_node_property_map": return_node_property_map,
    "expressions/map-expressions#read_dynamic_key": read_dynamic_key,
    "expressions/map-expressions#read_parameter_key": read_parameter_key,
    "expressions/map-expressions#read_nested_dynamic_key": read_nested_dynamic_key,
    "expressions/map-expressions#read_keys_from_list": read_keys_from_list,
    "expressions/map-expressions#read_missing_dynamic_key": read_missing_dynamic_key,
    "expressions/map-expressions#merge_maps": merge_maps,
    "expressions/map-expressions#merge_map_with_null": merge_map_with_null,
    "expressions/map-expressions#merge_overlapping_maps": merge_overlapping_maps,
    "expressions/map-expressions#project_map_properties": project_map_properties,
    "expressions/map-expressions#collect_projected_movies": collect_projected_movies,
    "expressions/map-expressions#project_map_entry_and_sum": project_map_entry_and_sum,
    "expressions/map-expressions#project_details_with_count": project_details_with_count,
    "expressions/map-expressions#project_count_and_name": project_count_and_name,
    "expressions/map-expressions#project_all_map_entries": project_all_map_entries,
    "expressions/map-expressions#project_all_node_properties": project_all_node_properties,
}
