"""Public-DSL transcriptions for the WITH page statements in the Cypher Manual.

Each transcription returns a finalised statement. The page's ``WITH ALL`` filler form carries no
transcription, and one statement fails on purpose because its projection drops a name it reads.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    case,
    case_when,
    concat,
    count,
    create,
    desc,
    fn,
    lit,
    match,
    name,
    node,
    raw,
    type_,
    unwind,
    with_,
)


def _graph() -> Statement:
    """Create the suppliers, products and purchases the WITH examples query."""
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
        properties={"firstName": "Amir", "lastName": "Rahman", "email": "amir.rahman@example.com", "discount": 0.1},
    )
    keisha = node(
        "Customer",
        name="keisha",
        properties={"firstName": "Keisha", "lastName": "Nguyen", "email": "keisha.nguyen@example.com", "discount": 0.2},
    )
    mateo = node(
        "Customer",
        name="mateo",
        properties={"firstName": "Mateo", "lastName": "Ortega", "email": "mateo.ortega@example.com", "discount": 0.05},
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
        properties={"firstName": "Leila", "lastName": "Haddad", "email": "leila.haddad@example.com", "discount": 0.1},
    )
    niko = node(
        "Customer",
        name="niko",
        properties={"firstName": "Niko", "lastName": "Petrov", "email": "niko.petrov@example.com", "discount": 0.25},
    )
    yusuf = node(
        "Customer",
        name="yusuf",
        properties={"firstName": "Yusuf", "lastName": "Abdi", "email": "yusuf.abdi@example.com", "discount": 0.1},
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


def setup_example_graph() -> Statement:
    """Create the suppliers, products and purchases the WITH examples query."""
    return _graph()


def with_a_literal_list() -> Statement:
    """Project a list literal into the next query part."""
    return with_(lit([1, 2, 3]).alias("list")).returning(name("list")).build()


def with_one_variable_renamed() -> Statement:
    """Rename a matched node and read one of its properties."""
    customer = node("Customer", name="c")
    product = node("Product", properties={"name": "Chocolate"})
    return (
        match(customer.relationship_to(product, "BUYS"))
        .with_(name("c").alias("customers"))
        .returning(name("customers")["firstName"].alias("chocolateCustomers"))
        .build()
    )


def with_everything() -> Statement:
    """Pass every bound name into the next query part."""
    supplier = node("Supplier", name="supplier")
    product = node("Product", name="product")
    return (
        match(supplier.relationship_to(product, name="r"))
        .with_(raw("*"))
        .returning(
            supplier["name"].alias("company"),
            type_(name("r")).alias("relType"),
            product["name"].alias("product"),
        )
        .build()
    )


def call_a_subquery_reading_x() -> Statement:
    """Run a CALL subquery that multiplies an imported value."""
    body = unwind(lit([2, 3]), name("y")).with_(name("y")).returning((name("x") * name("y")).alias("a"))
    return with_(lit(11).alias("x")).call(body, imports=("x",)).returning(name("x"), name("a")).build()


def with_computed_strings_and_numbers() -> Statement:
    """Project a concatenated name and a discounted price."""
    customer = node("Customer", name="customer")
    chocolate = node("Product", name="chocolate", properties={"name": "Chocolate"})
    full_name = concat(concat(customer["firstName"], " "), customer["lastName"])
    net_price = chocolate["price"] * (1 - customer["discount"])
    return (
        match(customer.relationship_to(chocolate, "BUYS"))
        .with_(full_name.alias("customerFullName"), net_price.alias("chocolateNetPrice"))
        .returning(name("customerFullName"), name("chocolateNetPrice"))
        .build()
    )


def with_case_categories() -> Statement:
    """Derive two predicates and a category through successive WITH clauses."""
    product = node("Product", name="p")
    expensive = product["price"] >= 500
    category = case(case_when(name("isExpensive"), "High-end"), else_="Budget")
    return (
        match(product)
        .with_(product, expensive.alias("isExpensive"))
        .with_(name("p"), name("isExpensive"), (~name("isExpensive")).alias("isAffordable"))
        .with_(name("p"), name("isExpensive"), name("isAffordable"), category.alias("discountCategory"))
        .returning(
            product["name"].alias("product"),
            product["price"].alias("price"),
            name("isAffordable"),
            name("discountCategory"),
        )
        .order_by("price")
        .build()
    )


def with_aggregates() -> Statement:
    """Total and collect each customer's purchases."""
    customer = node("Customer", name="c")
    product = node("Product", name="p")
    return (
        match(customer.relationship_to(product, "BUYS"))
        .with_(
            customer["firstName"].alias("customer"),
            fn("sum", product["price"]).alias("totalSpent"),
            fn("collect", product["name"]).alias("productsBought"),
        )
        .returning(name("customer"), name("totalSpent"), name("productsBought"))
        .order_by(desc(name("totalSpent")))
        .build()
    )


def with_distinct_discount_rates() -> Statement:
    """Project each distinct discount rate."""
    customer = node("Customer", name="c")
    return (
        match(customer)
        .with_(customer["discount"].alias("discountRates"))
        .distinct()
        .returning(name("discountRates"))
        .order_by(name("discountRates"))
        .build()
    )


def with_order_by() -> Statement:
    """Order each customer's total spending before returning it."""
    customer = node("Customer", name="c")
    product = node("Product", name="p")
    return (
        match(customer.relationship_to(product, "BUYS"))
        .with_(name("c"), fn("sum", product["price"]).alias("totalSpent"))
        .order_by(desc(name("totalSpent")))
        .returning(customer["firstName"].alias("customer"), name("totalSpent"))
        .build()
    )


def with_order_by_and_limit_then_set() -> Statement:
    """Keep the three biggest spenders and mark them."""
    customer = node("Customer", name="c")
    product = node("Product", name="p")
    return (
        match(customer.relationship_to(product, "BUYS"))
        .with_(name("c"), fn("sum", product["price"]).alias("totalSpent"))
        .order_by(desc(name("totalSpent")))
        .limit(3)
        .set_(assign(name("c")["topSpender"], True))
        .returning(
            customer["firstName"].alias("customer"),
            name("totalSpent"),
            name("c")["topSpender"].alias("topSpender"),
        )
        .build()
    )


def with_order_by_and_skip_then_set() -> Statement:
    """Skip the three biggest spenders and clear the mark on the rest."""
    customer = node("Customer", name="c")
    product = node("Product", name="p")
    return (
        match(customer.relationship_to(product, "BUYS"))
        .with_(name("c"), fn("sum", product["price"]).alias("totalSpent"))
        .order_by(desc(name("totalSpent")))
        .skip(3)
        .set_(assign(name("c")["topSpender"], False))
        .returning(
            customer["firstName"].alias("customer"),
            name("totalSpent"),
            name("c")["topSpender"].alias("topSpender"),
        )
        .build()
    )


def with_order_by_and_limit_then_match() -> Statement:
    """Pick the most expensive supplied product, then list its buyers."""
    supplier = node("Supplier", properties={"name": "Foodies Inc."})
    product = node("Product", name="p")
    first = match(supplier.relationship_to(product, "SUPPLIES")).with_(name("p"))
    second = node(name="p").relationship_from(node("Customer", name="c"), "BUYS")
    return (
        first.order_by(desc(name("p")["price"]))
        .limit(1)
        .match(second)
        .returning(
            name("p")["name"].alias("product"),
            name("p")["price"].alias("price"),
            fn("collect", name("c")["firstName"]).alias("customers"),
        )
        .build()
    )


def unwind_with_where() -> Statement:
    """Filter unwound rows through a WHERE on the WITH that follows them."""
    row = name("x")
    return unwind(lit([1, 2, 3, 4, 5, 6]), row).with_(row).where(row > 2).returning(row).build()


def with_aggregate_filter() -> Statement:
    """Keep suppliers whose total sales exceed a threshold."""
    supplier = node("Supplier", name="s")
    product = node("Product", name="p")
    customer = node("Customer", name="c")
    return (
        match(supplier.relationship_to(product, "SUPPLIES").relationship_from(customer, "BUYS"))
        .with_(
            name("s"),
            fn("sum", product["price"]).alias("totalSales"),
            count(name("c"), distinct=True).alias("uniqueCustomers"),
        )
        .where(name("totalSales") > 1000)
        .returning(
            supplier["name"].alias("supplier"),
            name("totalSales"),
            name("uniqueCustomers"),
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/with#setup_example_graph": setup_example_graph,
    "clauses/with#with_a_literal_list": with_a_literal_list,
    "clauses/with#with_one_variable_renamed": with_one_variable_renamed,
    "clauses/with#with_everything": with_everything,
    "clauses/with#call_a_subquery_reading_x": call_a_subquery_reading_x,
    "clauses/with#with_computed_strings_and_numbers": with_computed_strings_and_numbers,
    "clauses/with#with_case_categories": with_case_categories,
    "clauses/with#with_aggregates": with_aggregates,
    "clauses/with#with_distinct_discount_rates": with_distinct_discount_rates,
    "clauses/with#with_order_by": with_order_by,
    "clauses/with#with_order_by_and_limit_then_set": with_order_by_and_limit_then_set,
    "clauses/with#with_order_by_and_skip_then_set": with_order_by_and_skip_then_set,
    "clauses/with#with_order_by_and_limit_then_match": with_order_by_and_limit_then_match,
    "clauses/with#unwind_with_where": unwind_with_where,
    "clauses/with#with_aggregate_filter": with_aggregate_filter,
}
