"""Public-DSL transcriptions for the predicate function page in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/predicate.json``; these transcriptions do not restate it. An example
that sets up the manual's graph gets a transcription too, because it is an ordinary query the
library builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    all_,
    any_,
    create,
    exists,
    fn,
    list_comprehension,
    lit,
    match,
    name,
    node,
    nodes,
    none,
    path_phrase,
    properties,
    relationships,
    single,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people, the film and the relationships the predicate examples query."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves", "age": 58, "nationality": "Canadian"})
    carrie = node(
        "Person", name="carrie", properties={"name": "Carrie Anne Moss", "age": 55, "nationality": "American"}
    )
    liam = node("Person", name="liam", properties={"name": "Liam Neeson", "age": 70, "nationality": "Northern Irish"})
    guy = node("Person", name="guy", properties={"name": "Guy Pearce", "age": 55, "nationality": "Australian"})
    kathryn = node(
        "Person", name="kathryn", properties={"name": "Kathryn Bigelow", "age": 71, "nationality": "American"}
    )
    jessica = node("Person", name="jessica", properties={"name": "Jessica Chastain", "age": 45, "address": ""})
    the_matrix = node("Movie", name="theMatrix", properties={"title": "The Matrix"})
    return create(
        keanu,
        carrie,
        liam,
        guy,
        kathryn,
        jessica,
        the_matrix,
        keanu.relationship_to(carrie, "KNOWS", properties={"since": 1999}),
        keanu.relationship_to(liam, "KNOWS", properties={"since": 2005}),
        keanu.relationship_to(kathryn, "KNOWS", properties={"since": 2010}),
        kathryn.relationship_to(jessica, "KNOWS", properties={"since": 2012}),
        carrie.relationship_to(guy, "KNOWS", properties={"since": 2008}),
        liam.relationship_to(guy, "KNOWS", properties={"since": 2009}),
        keanu.relationship_to(the_matrix, "ACTED_IN"),
        carrie.relationship_to(the_matrix, "ACTED_IN"),
    ).build()


def all_on_two_hop_path() -> Statement:
    """Keep the people every one of whom is younger than 60 on a path of at least two hops."""
    path = name("p")
    keanu = node("Person", name="a", properties={"name": "Keanu Reeves"})
    chain = keanu.relationship_with(node(), quantifier=Quantifier.at_least(2))
    actor = name("x")
    return (
        match(path_phrase(chain, variable=path))
        .where(all_(actor, nodes(path), actor["age"] < 60))
        .returning(list_comprehension(name("n"), nodes(path), result=name("n")["name"]).alias("actorsList"))
        .build()
    )


def all_on_empty_list() -> Statement:
    """Test an empty list with all, which holds both for a true and for a false condition."""
    empty_list = name("emptyList")
    return (
        with_(lit([]).alias("emptyList"))
        .returning(
            all_(name("i"), empty_list, True).alias("allTrue"),
            all_(name("i"), empty_list, False).alias("allFalse"),
        )
        .build()
    )


def any_on_three_hop_path() -> Statement:
    """Keep the paths of exactly three KNOWS relationships where one started before 2000."""
    path = name("p")
    keanu = node("Person", name="n", properties={"name": "Keanu Reeves"})
    chain = keanu.relationship_with(node(), "KNOWS", quantifier=Quantifier.exactly(3))
    year = name("rel")["since"]
    return (
        match(path_phrase(chain, variable=path))
        .where(any_(name("rel"), relationships(path), year < 2000))
        .returning(
            list_comprehension(name("person"), nodes(path), result=name("person")["name"]).alias("connectedActors"),
            list_comprehension(name("rel"), relationships(path), result=name("rel")["since"]).alias("sinceYears"),
        )
        .build()
    )


def any_on_empty_list() -> Statement:
    """Test an empty list with any, which holds for neither condition."""
    empty_list = name("emptyList")
    return (
        with_(lit([]).alias("emptyList"))
        .returning(
            any_(name("i"), empty_list, True).alias("anyTrue"),
            any_(name("i"), empty_list, False).alias("anyFalse"),
        )
        .build()
    )


def acted_in_exists() -> Statement:
    """Project whether each person has an outgoing ACTED_IN relationship."""
    person = node("Person", name="p")
    acted = node(name="p").relationship_to(node(), "ACTED_IN")
    return match(person).returning(person["name"].alias("name"), exists(acted).alias("has_acted_in_rel")).build()


def nationality_is_present() -> Statement:
    """Keep the people whose nationality is not an empty string."""
    person = node("Person", name="p")
    return (
        match(person)
        .where(~fn("isEmpty", person["nationality"]))
        .returning(person["name"], person["nationality"])
        .build()
    )


def empty_properties() -> Statement:
    """Return the nodes that carry no properties."""
    node_ = node(name="n")
    return match(node_).where(fn("isEmpty", properties(node_))).returning(node_).build()


def empty_address() -> Statement:
    """Keep the people whose address is an empty string."""
    person = node("Person", name="p")
    return match(person).where(fn("isEmpty", person["address"])).returning(person["name"].alias("name")).build()


def none_on_two_hop_path() -> Statement:
    """Keep the people none of whom is older than 60 on a path of exactly two hops."""
    path = name("p")
    keanu = node("Person", name="n", properties={"name": "Keanu Reeves"})
    chain = keanu.relationship_with(node(), quantifier=Quantifier.exactly(2))
    actor = name("x")
    return (
        match(path_phrase(chain, variable=path))
        .where(none(actor, nodes(path), actor["age"] > 60))
        .returning(list_comprehension(name("x"), nodes(path), result=name("x")["name"]).alias("connectedActors"))
        .build()
    )


def none_on_empty_list() -> Statement:
    """Test an empty list with none, which holds for both conditions."""
    empty_list = name("emptyList")
    return (
        with_(lit([]).alias("emptyList"))
        .returning(
            none(name("i"), empty_list, True).alias("noneTrue"),
            none(name("i"), empty_list, False).alias("noneFalse"),
        )
        .build()
    )


def single_on_empty_list() -> Statement:
    """Test an empty list with single, which holds for neither condition."""
    empty_list = name("emptyList")
    return (
        with_(lit([]).alias("emptyList"))
        .returning(
            single(name("i"), empty_list, True).alias("singleTrue"),
            single(name("i"), empty_list, False).alias("singleFalse"),
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/predicate#setup_example_graph": setup_example_graph,
    "functions/predicate#all_on_two_hop_path": all_on_two_hop_path,
    "functions/predicate#all_on_empty_list": all_on_empty_list,
    "functions/predicate#any_on_three_hop_path": any_on_three_hop_path,
    "functions/predicate#any_on_empty_list": any_on_empty_list,
    "functions/predicate#acted_in_exists": acted_in_exists,
    "functions/predicate#nationality_is_present": nationality_is_present,
    "functions/predicate#empty_properties": empty_properties,
    "functions/predicate#empty_address": empty_address,
    "functions/predicate#none_on_two_hop_path": none_on_two_hop_path,
    "functions/predicate#none_on_empty_list": none_on_empty_list,
    "functions/predicate#single_on_empty_list": single_on_empty_list,
}
