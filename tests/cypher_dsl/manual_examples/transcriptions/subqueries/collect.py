"""Public-DSL transcriptions for the COLLECT subquery page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/subqueries/collect.json``; these transcriptions do not restate it. The example
that sets up the manual's graph gets a transcription too, because it is an ordinary query the
library builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    case,
    case_when,
    collect_subquery,
    create,
    fn,
    in_,
    list_,
    lit,
    match,
    name,
    node,
    returning,
    union,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people, dogs and toys the COLLECT examples query."""
    andy = node("Swedish", name="andy", properties={"name": "Andy", "age": 36}).with_labels("Person")
    timothy = node("Person", name="timothy", properties={"name": "Timothy", "nickname": "Tim", "age": 25})
    peter = node("Person", name="peter", properties={"name": "Peter", "nickname": "Pete", "age": 35})
    fido = node("Dog", name="fido", properties={"name": "Fido"})
    ozzy = node("Dog", properties={"name": "Ozzy"})
    return create(
        andy,
        timothy,
        peter,
        andy.relationship_to(node("Dog", properties={"name": "Andy"}), "HAS_DOG", properties={"since": 2016}),
        timothy.relationship_to(node("Cat", properties={"name": "Mittens"}), "HAS_CAT", properties={"since": 2019}),
        fido.relationship_from(peter, "HAS_DOG", properties={"since": 2010}).relationship_to(
            ozzy, "HAS_DOG", properties={"since": 2018}
        ),
        fido.relationship_to(node("Toy", properties={"name": "Banana"}), "HAS_TOY"),
    ).build()


def dogs_named_ozzy_owner() -> Statement:
    """Return the name of every person with a dog named Ozzy, tested inside a COLLECT subquery."""
    person = node("Person", name="person")
    dog = node("Dog", name="dog")
    dogs = match(node(name="person").relationship_to(dog, "HAS_DOG")).returning(dog["name"])
    return match(person).where(in_(lit("Ozzy"), collect_subquery(dogs))).returning(person["name"].alias("name")).build()


def dogs_owned_since_2018() -> Statement:
    """Return each person's name with the names of dogs they acquired after 2017."""
    person = node("Person", name="person")
    dog = node("Dog", name="dog")
    relationship = node(name="person").relationship_to(dog, "HAS_DOG", name="r")
    young_dogs = match(relationship).where(relationship["since"] > lit(2017)).returning(dog["name"])
    return (
        match(person).returning(person["name"].alias("name"), collect_subquery(young_dogs).alias("youngDogs")).build()
    )


def pet_names_per_person() -> Statement:
    """Return each person's name with the dog and cat names a UNION body collects."""
    person = node("Person", name="person")
    dog = node("Dog", name="dog")
    cat = node("Cat", name="cat")
    dog_names = match(node(name="person").relationship_to(dog, "HAS_DOG")).returning(dog["name"].alias("petName"))
    cat_names = match(node(name="person").relationship_to(cat, "HAS_CAT")).returning(cat["name"].alias("petName"))
    return (
        match(person)
        .returning(person["name"].alias("name"), collect_subquery(union(dog_names, cat_names)).alias("petNames"))
        .build()
    )


def dog_names_with_shadowed_name() -> Statement:
    """Return Peter's dog names, with the inner body's own name hiding the outer one."""
    inner = (
        with_(lit("Ozzy").alias("name"))
        .match(
            node(name="person").relationship_to(
                node("Dog", name="d", properties={"name": name("name")}), "HAS_DOG", name="r"
            )
        )
        .returning(name("d")["name"])
    )
    return (
        with_(lit("Peter").alias("name"))
        .match(node("Person", name="person", properties={"name": name("name")}))
        .returning(collect_subquery(inner).alias("dogsOfTheYear"))
        .build()
    )


def dogs_acquired_in_2018() -> Statement:
    """Return each person's name with the names of dogs they acquired in the year the body binds."""
    person = node("Person", name="person")
    dog = node("Dog", name="d")
    relationship = node(name="person").relationship_to(dog, "HAS_DOG", name="r")
    dogs = (
        with_(lit(2018).alias("yearOfTheDog"))
        .match(relationship)
        .where(relationship["since"] == name("yearOfTheDog"))
        .returning(dog["name"])
    )
    return match(person).returning(person["name"].alias("name"), collect_subquery(dogs).alias("dogsOfTheYear")).build()


def toy_names_per_person() -> Statement:
    """Return each person's name with the names of the toys their dogs own."""
    person = node("Person", name="person")
    dog = node("Dog", name="d")
    toy = node("Toy", name="t")
    toys = (
        match(node(name="person").relationship_to(dog, "HAS_DOG"))
        .match(node(name="d").relationship_to(toy, "HAS_TOY"))
        .returning(toy["name"])
    )
    return match(person).returning(person["name"], collect_subquery(toys).alias("toyNames")).build()


def store_dog_names() -> Statement:
    """Set Peter's dog names from a COLLECT subquery and return the stored list."""
    person = node("Person", name="person")
    dog = node("Dog", name="d")
    dogs = match(node(name="person").relationship_to(dog, "HAS_DOG")).returning(dog["name"])
    return (
        match(person)
        .where(person["name"] == lit("Peter"))
        .set_(assign(person["dogNames"], collect_subquery(dogs)))
        .returning(person["dogNames"].alias("dogNames"))
        .build()
    )


def dogs_missing_case() -> Statement:
    """Return a person's name, or a note when a COLLECT subquery finds no dog."""
    person = node("Person", name="person")
    dog = node("Dog", name="d")
    dogs = match(node(name="person").relationship_to(dog, "HAS_DOG")).returning(dog["name"])
    return (
        match(person)
        .returning(
            case(
                case_when(collect_subquery(dogs) == list_(), lit("No Dogs ") + person["name"]),
                else_=person["name"],
            ).alias("result")
        )
        .build()
    )


def dog_names_and_average_age() -> Statement:
    """Return each person's dog names and average age, ordered by the collected names."""
    person = node("Person", name="person")
    dog = node("Dog", name="d")
    dogs = match(node(name="person").relationship_to(dog, "HAS_DOG")).returning(dog["name"])
    return (
        match(person)
        .returning(collect_subquery(dogs).alias("dogNames"), fn("avg", person["age"]).alias("averageAge"))
        .order_by(name("dogNames"))
        .build()
    )


def collect_nicknames() -> Statement:
    """Return the nicknames of every person as one list, through the collect function."""
    person = node("Person", name="p")
    return match(person).returning(fn("collect", person["nickname"]).alias("names")).build()


def ordered_nicknames() -> Statement:
    """Return the nicknames of every person as one ordered list."""
    person = node("Person", name="p")
    nicknames = match(person).returning(person["nickname"]).order_by(person["nickname"])
    return returning(collect_subquery(nicknames).alias("names")).build()


def ordered_non_null_nicknames() -> Statement:
    """Return the nicknames of every person as one ordered list, leaving out missing ones."""
    person = node("Person", name="p")
    nicknames = (
        match(person)
        .where(person["nickname"] != None)  # noqa: E711
        .returning(person["nickname"])
        .order_by(person["nickname"])
    )
    return returning(collect_subquery(nicknames).alias("names")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "subqueries/collect#setup_example_graph": setup_example_graph,
    "subqueries/collect#dogs_named_ozzy_owner": dogs_named_ozzy_owner,
    "subqueries/collect#dogs_owned_since_2018": dogs_owned_since_2018,
    "subqueries/collect#pet_names_per_person": pet_names_per_person,
    "subqueries/collect#dog_names_with_shadowed_name": dog_names_with_shadowed_name,
    "subqueries/collect#dogs_acquired_in_2018": dogs_acquired_in_2018,
    "subqueries/collect#toy_names_per_person": toy_names_per_person,
    "subqueries/collect#store_dog_names": store_dog_names,
    "subqueries/collect#dogs_missing_case": dogs_missing_case,
    "subqueries/collect#dog_names_and_average_age": dog_names_and_average_age,
    "subqueries/collect#collect_nicknames": collect_nicknames,
    "subqueries/collect#ordered_nicknames": ordered_nicknames,
    "subqueries/collect#ordered_non_null_nicknames": ordered_non_null_nicknames,
}
