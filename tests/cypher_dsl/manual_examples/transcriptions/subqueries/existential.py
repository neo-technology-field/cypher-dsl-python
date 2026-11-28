"""Public-DSL transcriptions for the EXISTS subquery page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/subqueries/existential.json``; these transcriptions do not restate it. The example
that sets up the manual's graph gets a transcription too, because it is an ordinary query the
library builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    exists,
    lit,
    match,
    name,
    node,
    union,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people, pets and toys the EXISTS examples query."""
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


def person_has_dog() -> Statement:
    """Return the name of every person with a dog, tested by an EXISTS pattern body."""
    person = node("Person", name="person")
    dogs = node(name="person").relationship_to(node("Dog"), "HAS_DOG")
    return match(person).where(exists(dogs)).returning(person["name"].alias("name")).build()


def person_has_dog_of_the_same_name() -> Statement:
    """Return the name of every person with a dog that shares their name."""
    person = node("Person", name="person")
    dog = node("Dog", name="dog")
    same_named = match(node(name="person").relationship_to(dog, "HAS_DOG")).where(person["name"] == dog["name"])
    return match(person).where(exists(same_named)).returning(person["name"].alias("name")).build()


def person_has_dog_with_banana_toy() -> Statement:
    """Return the name of every person whose dog has a toy named Banana, tested by nested EXISTS bodies."""
    person = node("Person", name="person")
    dog = node("Dog", name="dog")
    toy = node("Toy", name="toy")
    toy_named_banana = match(node(name="dog").relationship_to(toy, "HAS_TOY")).where(toy["name"] == lit("Banana"))
    dog_with_banana = match(node(name="person").relationship_to(dog, "HAS_DOG")).where(exists(toy_named_banana))
    return match(person).where(exists(dog_with_banana)).returning(person["name"].alias("name")).build()


def has_dog_per_person() -> Statement:
    """Return each person's name with whether an EXISTS body finds a dog for them."""
    person = node("Person", name="person")
    dogs = match(node(name="person").relationship_to(node("Dog"), "HAS_DOG"))
    return match(person).returning(person["name"].alias("name"), exists(dogs).alias("hasDog")).build()


def has_dog_or_cat_per_person() -> Statement:
    """Return each person's name with whether an EXISTS union body finds a dog or a cat for them."""
    person = node("Person", name="person")
    dogs = match(node(name="person").relationship_to(node("Dog"), "HAS_DOG"))
    cats = match(node(name="person").relationship_to(node("Cat"), "HAS_CAT"))
    return match(person).returning(person["name"].alias("name"), exists(union(dogs, cats)).alias("hasPet")).build()


def peter_dogs_named_ozzy() -> Statement:
    """Return Peter's name when an EXISTS body binds its own name and finds his dog Ozzy."""
    dog = node("Dog", name="d")
    inner = (
        with_(lit("Ozzy").alias("name"))
        .match(node(name="person").relationship_to(dog, "HAS_DOG"))
        .where(dog["name"] == name("name"))
    )
    return (
        with_(lit("Peter").alias("name"))
        .match(node("Person", name="person", properties={"name": name("name")}))
        .where(exists(inner))
        .returning(node(name="person")["name"].alias("name"))
        .build()
    )


def dogs_named_ozzy_owner() -> Statement:
    """Return the name of every person whose dog is named Ozzy, tested by an EXISTS body."""
    person = node("Person", name="person")
    dog = node("Dog", name="d")
    dogs = (
        with_(lit("Ozzy").alias("dogName"))
        .match(node(name="person").relationship_to(dog, "HAS_DOG"))
        .where(dog["name"] == name("dogName"))
    )
    return match(person).where(exists(dogs)).returning(person["name"].alias("name")).build()


def person_has_dog_with_return() -> Statement:
    """Return the name of every person whose EXISTS body matches a dog and returns their name."""
    person = node("Person", name="person")
    dogs = match(node(name="person").relationship_to(node("Dog"), "HAS_DOG")).returning(person["name"])
    return match(person).where(exists(dogs)).returning(person["name"].alias("name")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "subqueries/existential#setup_example_graph": setup_example_graph,
    "subqueries/existential#person_has_dog": person_has_dog,
    "subqueries/existential#person_has_dog_of_the_same_name": person_has_dog_of_the_same_name,
    "subqueries/existential#person_has_dog_with_banana_toy": person_has_dog_with_banana_toy,
    "subqueries/existential#has_dog_per_person": has_dog_per_person,
    "subqueries/existential#has_dog_or_cat_per_person": has_dog_or_cat_per_person,
    "subqueries/existential#peter_dogs_named_ozzy": peter_dogs_named_ozzy,
    "subqueries/existential#dogs_named_ozzy_owner": dogs_named_ozzy_owner,
    "subqueries/existential#person_has_dog_with_return": person_has_dog_with_return,
}
