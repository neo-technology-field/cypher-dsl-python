"""Public-DSL transcriptions for the MERGE page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page also shows schema management, which the
library does not build, and the constraint violations that MERGE examples demonstrate.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    create,
    dynamic_label,
    fn,
    match,
    merge,
    name,
    node,
    param,
    properties,
    to_integer,
    type_,
)


def setup_example_graph() -> Statement:
    """Create the people, films and credits the MERGE examples query."""
    charlie = node(
        "Person",
        name="charlie",
        properties={"name": "Charlie Sheen", "bornIn": "New York", "chauffeurName": "John Brown"},
    )
    martin = node(
        "Person", name="martin", properties={"name": "Martin Sheen", "bornIn": "Ohio", "chauffeurName": "Bob Brown"}
    )
    michael = node(
        "Person",
        name="michael",
        properties={"name": "Michael Douglas", "bornIn": "New Jersey", "chauffeurName": "John Brown"},
    )
    oliver = node(
        "Person",
        name="oliver",
        properties={"name": "Oliver Stone", "bornIn": "New York", "chauffeurName": "Bill White"},
    )
    rob = node(
        "Person", name="rob", properties={"name": "Rob Reiner", "bornIn": "New York", "chauffeurName": "Ted Green"}
    )
    wall_street = node("Movie", name="wallStreet", properties={"title": "Wall Street"})
    president = node("Movie", name="theAmericanPresident", properties={"title": "The American President"})
    return create(
        charlie,
        martin,
        michael,
        oliver,
        rob,
        wall_street,
        president,
        charlie.relationship_to(wall_street, "ACTED_IN"),
        martin.relationship_to(wall_street, "ACTED_IN"),
        michael.relationship_to(wall_street, "ACTED_IN"),
        martin.relationship_to(president, "ACTED_IN"),
        michael.relationship_to(president, "ACTED_IN"),
        oliver.relationship_to(wall_street, "DIRECTED"),
        rob.relationship_to(president, "DIRECTED"),
    ).build()


def merge_michael() -> Statement:
    """Merge one person and return two of their properties."""
    michael = node("Person", name="michael", properties={"name": "Michael Douglas"})
    return merge(michael).returning(michael["name"].alias("name"), michael["bornIn"].alias("bornIn")).build()


def merge_acted_in() -> Statement:
    """Merge one credit between two people matched in the previous clause."""
    charlie = node("Person", name="charlie", properties={"name": "Charlie Sheen"})
    wall_street = node("Movie", name="wallStreet", properties={"title": "Wall Street"})
    credited = node(name="charlie").relationship_to(node(name="wallStreet"), "ACTED_IN", name="r")
    return (
        match(charlie, wall_street)
        .merge(credited)
        .returning(
            charlie["name"].alias("name"),
            type_(name("r")).alias("newRel"),
            wall_street["title"].alias("title"),
        )
        .build()
    )


def merge_relationship_with_null() -> Statement:
    """Merge a parent relationship whose since property is null."""
    martin = node("Person", name="martin", properties={"name": "Martin Sheen"})
    charlie = node("Person", name="charlie", properties={"name": "Charlie Sheen"})
    father_of = martin.relationship_to(charlie, "FATHER_OF", name="r", properties={"since": None})
    return merge(father_of).returning(type_(name("r"))).build()


def merge_critic_and_viewer() -> Statement:
    """Merge a node with two labels and return its labels and properties."""
    robert = node("Critic", name="robert", properties={"name": "Robert Smith", "occupation": "Journalist"}).with_labels(
        "Viewer"
    )
    return (
        merge(robert)
        .returning(fn("labels", name("robert")).alias("labels"), properties(name("robert")).alias("properties"))
        .build()
    )


def merge_with_double_quoted_born_in() -> Statement:
    """Merge a person, then match every person and filter by name."""
    merged = node(
        "Person",
        properties={"name": "Charlie Sheen", "bornIn": "New York", "chauffeurName": "Michael Black"},
    )
    found = node("Person", name="charlies")
    return (
        merge(merged)
        .match(found)
        .where(found["name"] == "Charlie Sheen")
        .returning(found["name"].alias("name"), found["chauffeurName"].alias("chauffeur"))
        .build()
    )


def merge_birthplace() -> Statement:
    """Merge one location per person's birthplace."""
    person = node("Person", name="person")
    location = node("Location", name="location", properties={"name": person["bornIn"]})
    return (
        match(person)
        .merge(location)
        .returning(
            person["name"].alias("name"),
            person["bornIn"].alias("bornIn"),
            location["name"].alias("locationNode"),
        )
        .order_by("name")
        .build()
    )


def merge_birthplace_relationships() -> Statement:
    """Merge one location and one BORN_IN relationship per person."""
    person = node("Person", name="person")
    location = node("Location", name="location", properties={"name": person["bornIn"]})
    born_in = node(name="person").relationship_to(node(name="location"), "BORN_IN", name="r")
    return (
        match(person)
        .merge(location)
        .merge(born_in)
        .returning(
            fn("startNode", name("r"))["name"].alias("name"),
            type_(name("r")).alias("newRel"),
            fn("endNode", name("r"))["name"].alias("location"),
        )
        .order_by("name")
        .build()
    )


def merge_chauffeur_nodes() -> Statement:
    """Merge one chauffeur node per person and drop the property it came from."""
    person = node("Person", name="person")
    chauffeur = node("Chauffeur", name="chauffeur", properties={"name": person["chauffeurName"]})
    knows = node(name="person").relationship_to(chauffeur, "HAS_CHAUFFEUR", name="r")
    return (
        match(person)
        .merge(knows)
        .remove(person["chauffeurName"])
        .returning(
            fn("startNode", name("r")).alias("startNode"),
            type_(name("r")).alias("newRel"),
            fn("endNode", name("r"))["name"].alias("newChauffeurNode"),
        )
        .order_by("newChauffeurNode")
        .build()
    )


def merge_undirected_knows() -> Statement:
    """Merge an undirected KNOWS relationship between two matched people."""
    charlie = node("Person", name="charlie", properties={"name": "Oliver Stone"})
    oliver = node("Person", name="oliver", properties={"name": "Michael Douglas"})
    knows = node(name="charlie").relationship_with(node(name="oliver"), "KNOWS", name="r")
    return (
        match(charlie, oliver)
        .merge(knows)
        .returning(
            fn("startNode", name("r"))["name"].alias("from"),
            type_(name("r")).alias("relationship"),
            fn("endNode", name("r"))["name"].alias("to"),
        )
        .build()
    )


def merge_keanu_on_create() -> Statement:
    """Merge a person and stamp the creation time only when the node is new."""
    keanu = node(
        "Person",
        name="keanu",
        properties={"name": "Keanu Reeves", "bornIn": "Beirut", "chauffeurName": "Eric Brown"},
    )
    return (
        merge(keanu)
        .on_create(assign(keanu["created"], fn("timestamp")))
        .returning(keanu["name"].alias("name"), keanu["created"].alias("creationTimestamp"))
        .build()
    )


def merge_person_on_match() -> Statement:
    """Merge any person and stamp the update date only on an existing node."""
    person = node("Person", name="person")
    return (
        merge(person)
        .on_match(assign(person["updatedAt"], fn("date")))
        .returning(person["name"].alias("name"), person["updatedAt"].alias("updatedAt"))
        .order_by("name")
        .build()
    )


def merge_keanu_both_actions() -> Statement:
    """Merge a person and stamp a different property on create and on match."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    return (
        merge(keanu)
        .on_create(assign(keanu["created"], fn("timestamp")))
        .on_match(assign(keanu["lastSeen"], fn("timestamp")))
        .returning(
            keanu["name"].alias("name"),
            keanu["created"].alias("createdAt"),
            keanu["lastSeen"].alias("lastSeen"),
        )
        .build()
    )


def merge_from_parameter_map() -> Statement:
    """Merge a person whose property values come from one parameter."""
    person = node(
        "Person",
        name="person",
        properties={
            "name": param("param")["name"],
            "bornIn": param("param")["bornIn"],
            "chauffeurName": param("param")["chauffeurName"],
        },
    )
    return (
        merge(person)
        .returning(
            person["name"].alias("name"),
            person["bornIn"].alias("bornIn"),
            person["chauffeurName"].alias("chauffeur"),
        )
        .build()
    )


def merge_dynamic_labelled_film() -> Statement:
    """Merge a film with dynamic labels and a dynamic relationship type, then read them back."""
    greta = node(dynamic_label(param("nodeLabels")), name="greta", properties={"name": "Greta Gerwig"})
    credits = node(name="greta").relationship_to(
        node("Movie", name="m", properties={"title": name("movieTitle")}),
        dynamic_label(param("relType")),
        name="rel",
    )
    return (
        merge(greta)
        .with_(name("greta"))
        .unwind(param("movies"), name("movieTitle"))
        .merge(credits)
        .returning(
            greta["name"].alias("name"),
            fn("labels", name("greta")).alias("labels"),
            type_(name("rel")).alias("relType"),
            fn("collect", name("m")["title"]).alias("movies"),
        )
        .build()
    )


def merge_product() -> Statement:
    """Merge a product by its node-key property."""
    return merge(node("Product", name="n", properties={"id": 12, "category": "Electronics", "type": "Laptop"})).build()


def merge_product_with_other_category() -> Statement:
    """Merge a product that shares its key with a different category."""
    return merge(node("Product", name="n", properties={"id": 12, "category": "Computing", "type": "Laptop"})).build()


def merge_product_without_key() -> Statement:
    """Merge a product that omits the node-key property."""
    return merge(node("Product", name="n", properties={"category": "Computing", "type": "Laptop"})).build()


def merge_second_product() -> Statement:
    """Merge a second product by its node-key property."""
    return merge(node("Product", name="n", properties={"id": 13, "category": "Electronics", "type": "Laptop"})).build()


def merge_product_with_string_key() -> Statement:
    """Merge a product whose key is a string where the constraint wants an integer."""
    return merge(
        node("Product", name="n", properties={"id": "13", "category": "Electronics", "type": "Laptop"})
    ).build()


def merge_product_with_converted_key() -> Statement:
    """Merge a product whose key is converted from a string."""
    return merge(
        node(
            "Product",
            name="n",
            properties={"id": to_integer("14"), "category": "Electronics", "type": "Laptop"},
        )
    ).build()


def merge_knows_between_matched_people() -> Statement:
    """Merge a KNOWS relationship between two people matched in separate clauses."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves"})
    charlie = node("Person", name="charlie", properties={"name": "Charlie Sheen"})
    knows = node(name="keanu").relationship_to(node(name="charlie"), "KNOWS")
    return match(keanu).match(charlie).merge(knows).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/merge#setup_example_graph": setup_example_graph,
    "clauses/merge#merge_michael": merge_michael,
    "clauses/merge#merge_acted_in": merge_acted_in,
    "clauses/merge#merge_relationship_with_null": merge_relationship_with_null,
    "clauses/merge#merge_critic_and_viewer": merge_critic_and_viewer,
    "clauses/merge#merge_with_double_quoted_born_in": merge_with_double_quoted_born_in,
    "clauses/merge#merge_birthplace": merge_birthplace,
    "clauses/merge#merge_birthplace_relationships": merge_birthplace_relationships,
    "clauses/merge#merge_chauffeur_nodes": merge_chauffeur_nodes,
    "clauses/merge#merge_undirected_knows": merge_undirected_knows,
    "clauses/merge#merge_keanu_on_create": merge_keanu_on_create,
    "clauses/merge#merge_person_on_match": merge_person_on_match,
    "clauses/merge#merge_keanu_both_actions": merge_keanu_both_actions,
    "clauses/merge#merge_from_parameter_map": merge_from_parameter_map,
    "clauses/merge#merge_dynamic_labelled_film": merge_dynamic_labelled_film,
    "clauses/merge#merge_product": merge_product,
    "clauses/merge#merge_product_with_other_category": merge_product_with_other_category,
    "clauses/merge#merge_product_without_key": merge_product_without_key,
    "clauses/merge#merge_second_product": merge_second_product,
    "clauses/merge#merge_product_with_string_key": merge_product_with_string_key,
    "clauses/merge#merge_product_with_converted_key": merge_product_with_converted_key,
    "clauses/merge#merge_knows_between_matched_people": merge_knows_between_matched_people,
}
