"""Public-DSL transcriptions for the SET GRAPH TYPE page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page's own subject, graph type management,
is outside the library's scope, so the built entries are the graph setup and the queries
that demonstrate how the graph type constrains them.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    create,
    fn,
    match,
    node,
)


def create_residents_pets_and_cities() -> Statement:
    """Create two people, two pets and two cities, and where they live."""
    alice = node("Person", name="alice", properties={"name": "Alice Carlyle", "ssn": 987654321}).with_labels("Resident")
    ben = node("Person", name="ben", properties={"name": "Benjamin Davis", "ssn": 456789123}).with_labels("Resident")
    ozzy = node(
        "Pet",
        name="ozzy",
        properties={"insuranceNumber": 876543210, "healthCertificate": "HC789123", "name": "Ozzy"},
    ).with_labels("Resident", "Animal")
    zoey = node(
        "Pet",
        name="zoey",
        properties={"insuranceNumber": 564738291, "name": "Zoey"},
    ).with_labels("Resident", "Animal")
    nyc = node("City", name="nyc", properties={"name": "New York City", "population": 8097282})
    la = node("City", name="la", properties={"name": "Los Angeles"})
    return create(
        alice,
        ben,
        ozzy,
        zoey,
        nyc,
        la,
        alice.relationship_to(nyc, "LIVES_IN", properties={"since": fn("date", "2018-06-15")}),
        ozzy.relationship_to(nyc, "LIVES_IN", properties={"since": fn("date", "2022-08-09")}),
        ben.relationship_to(la, "LIVES_IN", properties={"since": fn("date", "1999-10-17")}),
        zoey.relationship_to(la, "LIVES_IN", properties={"since": fn("date", "2015-08-11")}),
    ).build()


def create_person_pet_and_city_with_extra_properties() -> Statement:
    """Create a person, a pet and a city holding properties the graph type does not declare."""
    carl = node(
        "Person",
        name="carl",
        properties={"name": "Carl Ericson", "ssn": 162734679, "born": fn("date", "1998-08-08")},
    ).with_labels("Resident")
    molly = node(
        "Pet",
        name="molly",
        properties={
            "name": "Molly",
            "insuranceNumber": 672829172,
            "healthCertificate": "HT654987",
            "breed": "Alsatian",
        },
    ).with_labels("Resident", "Animal")
    atlanta = node("City", name="atlanta", properties={"name": "Atlanta", "population": 2794356, "country": "USA"})
    lived_in = carl.relationship_to(
        atlanta,
        "LIVES_IN",
        properties={"since": fn("date", "2020-09-15"), "address": "101, Jasper Avenue"},
    ).relationship_from(molly, "LIVES_IN", properties={"since": fn("date", "2022-10-22")})
    return create(carl, molly, atlanta, lived_in).build()


def create_stray_animal_and_robot() -> Statement:
    """Create a stray animal and a robot whose labels the graph type does not declare."""
    return create(
        node(
            "StrayAnimal",
            properties={"id": "24.09-172898"},
        ).with_labels("Animal", "Resident"),
        node(
            "Robot",
            properties={"name": "Gary", "application": "Veterinary medicine"},
        ).with_labels("Resident"),
    ).build()


def link_person_pet_and_company() -> Statement:
    """Match a person, a pet and a robot, and create their ownership and employment relationships."""
    ben = node("Person", name="ben", properties={"name": "Benjamin Davis"})
    zoey = node("Pet", name="zoey", properties={"name": "Zoey"})
    gary = node("Robot", name="gary", properties={"name": "Gary"})
    healthy_pets = node(
        "Company",
        name="healthyPets",
        properties={
            "name": "Healthy Pets Inc.",
            "address": "4567 Wellness Drive, Los Angeles, CA 90001",
        },
    )
    return (
        match(ben, zoey, gary)
        .create(
            ben.relationship_to(zoey, "OWNER_OF", properties={"ownershipId": "GTHD-985"}),
            ben.relationship_to(
                healthy_pets,
                "WORKS_FOR",
                properties={"role": "Product Manager"},
            ),
            gary.relationship_to(healthy_pets, "INSTALLED_AT"),
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "schema/graph-types/set-graph-types#create_residents_pets_and_cities": create_residents_pets_and_cities,
    "schema/graph-types/set-graph-types#create_person_pet_and_city_with_extra_properties": (
        create_person_pet_and_city_with_extra_properties
    ),
    "schema/graph-types/set-graph-types#create_stray_animal_and_robot": create_stray_animal_and_robot,
    "schema/graph-types/set-graph-types#link_person_pet_and_company": link_person_pet_and_company,
}
