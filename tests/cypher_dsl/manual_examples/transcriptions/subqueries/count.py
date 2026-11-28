"""Public-DSL transcriptions for the COUNT subquery page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/subqueries/count.json``; these transcriptions do not restate it. The example that
sets up the manual's graph gets a transcription too, because it is an ordinary query the library
builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    case,
    case_when,
    count_subquery,
    create,
    fn,
    lit,
    match,
    name,
    node,
    union,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people, pets and toys the COUNT examples query."""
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


def people_with_two_or_more_dogs() -> Statement:
    """Return the name of every person with more than one dog."""
    person = node("Person", name="person")
    dogs = node(name="person").relationship_to(node("Dog"), "HAS_DOG")
    return match(person).where(count_subquery(dogs) > lit(1)).returning(person["name"].alias("name")).build()


def people_with_dog_of_the_same_name() -> Statement:
    """Return the name of every person with exactly one dog that shares their name."""
    person = node("Person", name="person")
    dog = node("Dog", name="dog")
    same_named = match(node(name="person").relationship_to(dog, "HAS_DOG")).where(person["name"] == dog["name"])
    return match(person).where(count_subquery(same_named) == lit(1)).returning(person["name"].alias("name")).build()


def pet_count_per_person() -> Statement:
    """Return each person's name with the number of dogs and cats they own."""
    person = node("Person", name="person")
    dog = node("Dog", name="dog")
    cat = node("Cat", name="cat")
    dog_names = match(node(name="person").relationship_to(dog, "HAS_DOG")).returning(dog["name"].alias("petName"))
    cat_names = match(node(name="person").relationship_to(cat, "HAS_CAT")).returning(cat["name"].alias("petName"))
    return (
        match(person)
        .returning(person["name"].alias("name"), count_subquery(union(dog_names, cat_names)).alias("numPets"))
        .build()
    )


def peter_dogs_named_ozzy() -> Statement:
    """Return Peter's name when a COUNT body binds its own name and finds his dog Ozzy."""
    dog = node("Dog", name="d")
    inner = (
        with_(lit("Ozzy").alias("name"))
        .match(node(name="person").relationship_to(dog, "HAS_DOG"))
        .where(dog["name"] == name("name"))
    )
    return (
        with_(lit("Peter").alias("name"))
        .match(node("Person", name="person", properties={"name": name("name")}))
        .where(count_subquery(inner) == lit(1))
        .returning(node(name="person")["name"].alias("name"))
        .build()
    )


def dogs_named_ozzy_owner() -> Statement:
    """Return the name of every person whose dog is named Ozzy."""
    person = node("Person", name="person")
    dog = node("Dog", name="d")
    dogs = (
        with_(lit("Ozzy").alias("dogName"))
        .match(node(name="person").relationship_to(dog, "HAS_DOG"))
        .where(dog["name"] == name("dogName"))
    )
    return match(person).where(count_subquery(dogs) == lit(1)).returning(person["name"].alias("name")).build()


def dog_count_per_person() -> Statement:
    """Return each person's name with their number of dogs."""
    person = node("Person", name="person")
    dogs = node(name="person").relationship_to(node("Dog"), "HAS_DOG")
    return match(person).returning(person["name"], count_subquery(dogs).alias("howManyDogs")).build()


def store_dog_count() -> Statement:
    """Set Andy's dog count from a COUNT subquery and return the stored value."""
    person = node("Person", name="person")
    dogs = node(name="person").relationship_to(node("Dog"), "HAS_DOG")
    return (
        match(person)
        .where(person["name"] == lit("Andy"))
        .set_(assign(person["howManyDogs"], count_subquery(dogs)))
        .returning(person["howManyDogs"].alias("howManyDogs"))
        .build()
    )


def dog_lover_case() -> Statement:
    """Return each person's name, prefixed when a COUNT subquery finds more than one dog."""
    person = node("Person", name="person")
    dogs = node(name="person").relationship_to(node("Dog"), "HAS_DOG")
    return (
        match(person)
        .returning(
            case(
                case_when(count_subquery(dogs) > lit(1), lit("Doglover ") + person["name"]),
                else_=person["name"],
            ).alias("result")
        )
        .build()
    )


def dog_count_and_average_age() -> Statement:
    """Return each person's dog count and average age, ordered by the count."""
    person = node("Person", name="person")
    dogs = node(name="person").relationship_to(node("Dog"), "HAS_DOG")
    return (
        match(person)
        .returning(count_subquery(dogs).alias("numDogs"), fn("avg", person["age"]).alias("averageAge"))
        .order_by(name("numDogs"))
        .build()
    )


def people_with_one_dog() -> Statement:
    """Return the name of every person with exactly one dog, counted by a RETURN inside the body."""
    person = node("Person", name="person")
    dogs = match(node(name="person").relationship_to(node("Dog"), "HAS_DOG")).returning(person["name"])
    return match(person).where(count_subquery(dogs) == lit(1)).returning(person["name"].alias("name")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "subqueries/count#setup_example_graph": setup_example_graph,
    "subqueries/count#people_with_two_or_more_dogs": people_with_two_or_more_dogs,
    "subqueries/count#people_with_dog_of_the_same_name": people_with_dog_of_the_same_name,
    "subqueries/count#pet_count_per_person": pet_count_per_person,
    "subqueries/count#peter_dogs_named_ozzy": peter_dogs_named_ozzy,
    "subqueries/count#dogs_named_ozzy_owner": dogs_named_ozzy_owner,
    "subqueries/count#dog_count_per_person": dog_count_per_person,
    "subqueries/count#store_dog_count": store_dog_count,
    "subqueries/count#dog_lover_case": dog_lover_case,
    "subqueries/count#dog_count_and_average_age": dog_count_and_average_age,
    "subqueries/count#people_with_one_dog": people_with_one_dog,
}
