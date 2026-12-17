"""Public-DSL transcriptions for the SET page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page repeats the same setup graph between
examples, so the setup transcriptions share one private factory. The FOREACH loop carries no
transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    case,
    case_when,
    collect_subquery,
    create,
    dynamic_label,
    fn,
    lit,
    match,
    name,
    node,
    param,
    properties,
    set_labels,
    unwind,
    update_properties,
    with_,
)


def _people() -> Statement:
    """Create the people and KNOWS relationships every example starts from."""
    andy = node("Swedish", name="a", properties={"name": "Andy", "age": 36, "hungry": True})
    stefan = node(name="b", properties={"name": "Stefan"})
    peter = node(name="c", properties={"name": "Peter", "age": 34})
    george = node(name="d", properties={"name": "George"})
    return create(
        andy,
        stefan,
        peter,
        george,
        andy.relationship_to(peter, "KNOWS"),
        stefan.relationship_to(andy, "KNOWS"),
        george.relationship_to(peter, "KNOWS"),
    ).build()


def _delete_all() -> Statement:
    """Delete every node and relationship."""
    return match(node(name="n")).detach_delete(name("n")).build()


def setup_example_graph() -> Statement:
    """Create the people and KNOWS relationships the SET examples query."""
    return _people()


def delete_all_before_surname_example() -> Statement:
    """Delete every node and relationship before the surname example."""
    return _delete_all()


def setup_before_surname_example() -> Statement:
    """Recreate the people before the surname example."""
    return _people()


def set_surname() -> Statement:
    """Set one property and read it back."""
    person = node(properties={"name": "Andy"}, name="n")
    return match(person).set_(assign(person["surname"], "Taylor")).returning(person["name"], person["surname"]).build()


def set_relationship_property() -> Statement:
    """Set a property on the matched relationship."""
    person = node("Swedish", properties={"name": "Andy"}, name="n")
    friend = node(name="m")
    knows = person.relationship_to(friend, "KNOWS", name="r")
    return (
        match(knows).set_(assign(name("r")["since"], 1999)).returning(name("r"), friend["name"].alias("friend")).build()
    )


def set_property_on_case_target() -> Statement:
    """Set a property on the node a CASE expression selects."""
    person = node(properties={"name": "Andy"}, name="n")
    selected = case(case_when(name("n")["age"] == 36, name("n")))
    return match(person).set_(assign(selected["worksIn"], "Malmo")).returning(person["name"], person["worksIn"]).build()


def set_property_on_missing_node() -> Statement:
    """Set a property through a CASE expression that selects no node."""
    person = node(properties={"name": "Andy"}, name="n")
    selected = case(case_when(name("n")["age"] == 55, name("n")))
    return match(person).set_(assign(selected["worksIn"], "Malmo")).returning(person["name"], person["worksIn"]).build()


def set_age_to_string() -> Statement:
    """Replace a number with its string form."""
    person = node(properties={"name": "Andy"}, name="n")
    return (
        match(person)
        .set_(assign(person["age"], fn("toString", person["age"])))
        .returning(person["name"], person["age"])
        .build()
    )


def set_name_to_null() -> Statement:
    """Remove a property by setting it to null."""
    person = node(properties={"name": "Andy"}, name="n")
    return match(person).set_(assign(person["name"], lit(None))).returning(person["name"], person["age"]).build()


def delete_all_before_properties_example() -> Statement:
    """Delete every node and relationship before the properties example."""
    return _delete_all()


def setup_before_properties_example() -> Statement:
    """Recreate the people before the properties example."""
    return _people()


def copy_properties_from_other_node() -> Statement:
    """Replace one node's property map with another node's."""
    andy = node(properties={"name": "Andy"}, name="at")
    peter = node(properties={"name": "Peter"}, name="pn")
    return (
        match(andy, peter)
        .set_(assign(name("at"), properties(name("pn"))))
        .returning(
            name("at")["name"],
            name("at")["age"],
            name("at")["hungry"],
            name("pn")["name"],
            name("pn")["age"],
        )
        .build()
    )


def delete_all_before_map_replacement() -> Statement:
    """Delete every node and relationship before the map replacement example."""
    return _delete_all()


def setup_before_map_replacement() -> Statement:
    """Recreate the people before the map replacement example."""
    return _people()


def replace_properties_with_map() -> Statement:
    """Replace a node's property map with a map literal."""
    person = node(properties={"name": "Peter"}, name="p")
    return (
        match(person)
        .set_(assign(name("p"), lit({"name": "Peter Smith", "position": "Entrepreneur"})))
        .returning(name("p")["name"], name("p")["age"], name("p")["position"])
        .build()
    )


def delete_all_before_empty_map() -> Statement:
    """Delete every node and relationship before the empty map example."""
    return _delete_all()


def setup_before_empty_map() -> Statement:
    """Recreate the people before the empty map example."""
    return _people()


def replace_properties_with_empty_map() -> Statement:
    """Clear a node's property map."""
    person = node(properties={"name": "Peter"}, name="p")
    return match(person).set_(assign(name("p"), lit({}))).returning(name("p")["name"], name("p")["age"]).build()


def delete_all_before_patch_example() -> Statement:
    """Delete every node and relationship before the patch example."""
    return _delete_all()


def setup_before_patch_example() -> Statement:
    """Recreate the people before the patch example."""
    return _people()


def patch_properties() -> Statement:
    """Patch three entries into a node's property map."""
    person = node(properties={"name": "Peter"}, name="p")
    return (
        match(person)
        .set_(update_properties(name("p"), lit({"age": 38, "hungry": True, "position": "Entrepreneur"})))
        .returning(name("p")["name"], name("p")["age"], name("p")["hungry"], name("p")["position"])
        .build()
    )


def delete_all_before_empty_patch() -> Statement:
    """Delete every node and relationship before the empty patch example."""
    return _delete_all()


def setup_before_empty_patch() -> Statement:
    """Recreate the people before the empty patch example."""
    return _people()


def patch_properties_with_empty_map() -> Statement:
    """Patch nothing into a node's property map."""
    person = node(properties={"name": "Peter"}, name="p")
    return (
        match(person).set_(update_properties(name("p"), lit({}))).returning(name("p")["name"], name("p")["age"]).build()
    )


def set_two_properties() -> Statement:
    """Set two properties in one SET clause."""
    person = node(properties={"name": "Andy"}, name="n")
    return match(person).set_(assign(person["position"], "Developer"), assign(person["surname"], "Taylor")).build()


def set_from_parameter() -> Statement:
    """Set one property from a parameter."""
    person = node(properties={"name": "Andy"}, name="n")
    return (
        match(person)
        .set_(assign(person["surname"], param("surname")))
        .returning(person["name"], person["surname"])
        .build()
    )


def replace_properties_from_parameter() -> Statement:
    """Replace a node's property map from a parameter."""
    person = node(properties={"name": "Andy"}, name="n")
    return (
        match(person)
        .set_(assign(name("n"), param("props")))
        .returning(name("n")["name"], name("n")["position"], name("n")["age"], name("n")["hungry"])
        .build()
    )


def set_one_label() -> Statement:
    """Add one label to a matched node."""
    person = node(properties={"name": "Stefan"}, name="n")
    return (
        match(person)
        .set_(set_labels(name("n"), "German"))
        .returning(name("n")["name"], fn("labels", name("n")).alias("labels"))
        .build()
    )


def set_label_from_property() -> Statement:
    """Add a label whose name comes from a property of the node."""
    person = node("Swedish", name="n")
    return (
        match(person)
        .set_(set_labels(name("n"), dynamic_label(person["name"])))
        .returning(name("n")["name"], fn("labels", name("n")).alias("labels"))
        .build()
    )


def set_label_from_parameter() -> Statement:
    """Add a label whose name comes from a parameter."""
    person = node(properties={"name": "Stefan"}, name="n")
    return (
        match(person)
        .set_(set_labels(name("n"), dynamic_label(param("label"))))
        .returning(fn("labels", name("n")).alias("labels"))
        .build()
    )


def set_two_labels() -> Statement:
    """Add two labels in one SET."""
    person = node(properties={"name": "George"}, name="n")
    return (
        match(person)
        .set_(set_labels(name("n"), "Swedish", "Bossman"))
        .returning(name("n")["name"], fn("labels", name("n")).alias("labels"))
        .build()
    )


def set_label_from_subquery() -> Statement:
    """Add a label whose name a COLLECT subquery builds."""
    generated = unwind(fn("range", 0, 3), name("id")).returning(lit("Label") + name("id"))
    labels = collect_subquery(generated)
    person = node(properties={"name": "George"}, name="n")
    return (
        with_(labels.alias("labels"))
        .match(person)
        .set_(set_labels(name("n"), dynamic_label(name("labels"))))
        .returning(name("n")["name"], fn("labels", name("n")).alias("labels"))
        .build()
    )


def set_label_from_list_parameter() -> Statement:
    """Add every label a list parameter names."""
    person = node(properties={"name": "Peter"}, name="n")
    return (
        match(person)
        .set_(set_labels(name("n"), dynamic_label(param("labels"))))
        .returning(fn("labels", name("n")).alias("labels"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/set#setup_example_graph": setup_example_graph,
    "clauses/set#delete_all_before_surname_example": delete_all_before_surname_example,
    "clauses/set#setup_before_surname_example": setup_before_surname_example,
    "clauses/set#set_surname": set_surname,
    "clauses/set#set_relationship_property": set_relationship_property,
    "clauses/set#set_property_on_case_target": set_property_on_case_target,
    "clauses/set#set_property_on_missing_node": set_property_on_missing_node,
    "clauses/set#set_age_to_string": set_age_to_string,
    "clauses/set#set_name_to_null": set_name_to_null,
    "clauses/set#delete_all_before_properties_example": delete_all_before_properties_example,
    "clauses/set#setup_before_properties_example": setup_before_properties_example,
    "clauses/set#copy_properties_from_other_node": copy_properties_from_other_node,
    "clauses/set#delete_all_before_map_replacement": delete_all_before_map_replacement,
    "clauses/set#setup_before_map_replacement": setup_before_map_replacement,
    "clauses/set#replace_properties_with_map": replace_properties_with_map,
    "clauses/set#delete_all_before_empty_map": delete_all_before_empty_map,
    "clauses/set#setup_before_empty_map": setup_before_empty_map,
    "clauses/set#replace_properties_with_empty_map": replace_properties_with_empty_map,
    "clauses/set#delete_all_before_patch_example": delete_all_before_patch_example,
    "clauses/set#setup_before_patch_example": setup_before_patch_example,
    "clauses/set#patch_properties": patch_properties,
    "clauses/set#delete_all_before_empty_patch": delete_all_before_empty_patch,
    "clauses/set#setup_before_empty_patch": setup_before_empty_patch,
    "clauses/set#patch_properties_with_empty_map": patch_properties_with_empty_map,
    "clauses/set#set_two_properties": set_two_properties,
    "clauses/set#set_from_parameter": set_from_parameter,
    "clauses/set#replace_properties_from_parameter": replace_properties_from_parameter,
    "clauses/set#set_one_label": set_one_label,
    "clauses/set#set_label_from_property": set_label_from_property,
    "clauses/set#set_label_from_parameter": set_label_from_parameter,
    "clauses/set#set_two_labels": set_two_labels,
    "clauses/set#set_label_from_subquery": set_label_from_subquery,
    "clauses/set#set_label_from_list_parameter": set_label_from_list_parameter,
}
