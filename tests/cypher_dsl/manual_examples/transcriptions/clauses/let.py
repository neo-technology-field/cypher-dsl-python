"""Public-DSL transcriptions for the LET page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page introduces LET, which the transcriptions do
not emit, so the built entries are the setup graph and the two WITH forms the page compares
LET against.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    case,
    case_when,
    create,
    fn,
    match,
    name,
    node,
)


def setup_example_graph() -> Statement:
    """Create the suppliers, products and purchases the LET examples query."""
    tech_corp = node("Supplier", name="techCorp", properties={"name": "TechCorp", "email": "contact@techcorp.com"})
    foodies = node("Supplier", name="foodies", properties={"name": "Foodies Inc.", "email": "info@foodies.com"})
    laptop = node("Product", name="laptop", properties={"name": "Laptop", "price": 1000})
    phone = node("Product", name="phone", properties={"name": "Phone", "price": 500})
    headphones = node("Product", name="headphones", properties={"name": "Headphones", "price": 250})
    chocolate = node("Product", name="chocolate", properties={"name": "Chocolate", "price": 5})
    coffee = node("Product", name="coffee", properties={"name": "Coffee", "price": 10})
    amir = node(
        "Customer",
        name="amir",
        properties={
            "firstName": "Amir",
            "lastName": "Rahman",
            "email": "amir.rahman@example.com",
            "discount": 0.1,
        },
    )
    keisha = node(
        "Customer",
        name="keisha",
        properties={
            "firstName": "Keisha",
            "lastName": "Nguyen",
            "email": "keisha.nguyen@example.com",
            "discount": 0.2,
        },
    )
    mateo = node(
        "Customer",
        name="mateo",
        properties={
            "firstName": "Mateo",
            "lastName": "Ortega",
            "email": "mateo.ortega@example.com",
            "discount": 0.05,
        },
    )
    hannah = node(
        "Customer",
        name="hannah",
        properties={
            "firstName": "Hannah",
            "lastName": "Connor",
            "email": "hannah.connor@example.com",
            "discount": 0.15,
        },
    )
    leila = node(
        "Customer",
        name="leila",
        properties={
            "firstName": "Leila",
            "lastName": "Haddad",
            "email": "leila.haddad@example.com",
            "discount": 0.1,
        },
    )
    niko = node(
        "Customer",
        name="niko",
        properties={
            "firstName": "Niko",
            "lastName": "Petrov",
            "email": "niko.petrov@example.com",
            "discount": 0.25,
        },
    )
    yusuf = node(
        "Customer",
        name="yusuf",
        properties={
            "firstName": "Yusuf",
            "lastName": "Abdi",
            "email": "yusuf.abdi@example.com",
            "discount": 0.1,
        },
    )
    return create(
        tech_corp,
        foodies,
        laptop,
        phone,
        headphones,
        chocolate,
        coffee,
        amir,
        keisha,
        mateo,
        hannah,
        leila,
        niko,
        yusuf,
        _buys(amir, laptop, "2024-10-09"),
        _buys(amir, chocolate, "2025-01-10"),
        _buys(keisha, headphones, "2023-07-09"),
        _buys(mateo, chocolate, "2025-03-05"),
        _buys(mateo, coffee, "2025-03-05"),
        _buys(mateo, laptop, "2024-04-11"),
        _buys(hannah, coffee, "2023-12-11"),
        _buys(hannah, headphones, "2024-06-02"),
        _buys(leila, laptop, "2023-05-17"),
        _buys(niko, phone, "2025-02-27"),
        _buys(niko, headphones, "2024-08-23"),
        _buys(niko, coffee, "2024-12-24"),
        _buys(yusuf, chocolate, "2024-12-24"),
        _buys(yusuf, laptop, "2025-01-02"),
        tech_corp.relationship_to(laptop, "SUPPLIES"),
        tech_corp.relationship_to(phone, "SUPPLIES"),
        tech_corp.relationship_to(headphones, "SUPPLIES"),
        foodies.relationship_to(chocolate, "SUPPLIES"),
        foodies.relationship_to(coffee, "SUPPLIES"),
    ).build()


def _buys(customer, product, day: str):
    """Return a BUYS relationship carrying the purchase date."""
    return customer.relationship_to(product, "BUYS", properties={"date": fn("date", day)})


def with_case_categories() -> Statement:
    """Derive two predicates and a category through successive WITH clauses."""
    product = node("Product", name="p")
    expensive = product["price"] >= 500
    affordable = ~name("isExpensive")
    category = case(case_when(name("isExpensive"), "High-end"), else_="Budget")
    return (
        match(product)
        .with_(product, expensive.alias("isExpensive"))
        .with_(name("p"), name("isExpensive"), affordable.alias("isAffordable"))
        .with_(
            name("p"),
            name("isExpensive"),
            name("isAffordable"),
            category.alias("discountCategory"),
        )
        .returning(
            product["name"].alias("product"),
            product["price"].alias("price"),
            name("isAffordable"),
            name("discountCategory"),
        )
        .order_by("price")
        .build()
    )


def with_distinct_total_spent() -> Statement:
    """Total each customer's spending through a distinct WITH projection."""
    customer = node("Customer", name="c")
    product = node("Product", name="p")
    return (
        match(customer.relationship_to(product, "BUYS"))
        .with_(customer, fn("sum", product["price"]).alias("totalSpent"))
        .distinct()
        .returning(customer["firstName"].alias("customer"), name("totalSpent"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/let#setup_example_graph": setup_example_graph,
    "clauses/let#with_case_categories": with_case_categories,
    "clauses/let#with_distinct_total_spent": with_distinct_total_spent,
}
