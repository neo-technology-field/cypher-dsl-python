"""Public-DSL transcriptions for the ORDER BY page statements in the Cypher Manual.

Each transcription returns a finalised statement. ORDER BY, SKIP and LIMIT belong to a WITH or
RETURN projection, so the page's three statements that attach them to MATCH carry no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    asc,
    concat,
    count_subquery,
    create,
    desc,
    element_id,
    fn,
    match,
    name,
    node,
)


def setup_example_graph() -> Statement:
    """Create the orders, items and their CONTAINS relationships."""
    first = node(
        "Order",
        name="o1",
        properties={
            "id": "ORD-001",
            "orderDate": fn("datetime", "2024-05-01T10:00:00"),
            "total": 550,
            "status": "shipped",
        },
    )
    second = node(
        "Order",
        name="o2",
        properties={
            "id": "ORD-002",
            "orderDate": fn("datetime", "2024-05-02T14:30:00"),
            "total": 1000,
            "status": "pending",
        },
    )
    third = node(
        "Order",
        name="o3",
        properties={
            "id": "ORD-003",
            "orderDate": fn("datetime", "2024-05-03T09:15:00"),
            "total": 550,
            "status": "pending",
        },
    )
    fourth = node(
        "Order",
        name="o4",
        properties={"id": "ORD-004", "orderDate": fn("datetime", "2024-05-04T12:45:00"), "total": 200},
    )
    fifth = node(
        "Order",
        name="o5",
        properties={
            "id": "ORD-005",
            "orderDate": fn("datetime", "2024-05-05T15:00:00"),
            "total": 800,
            "status": "shipped",
        },
    )
    phone = node("Item", name="i1", properties={"name": "Phone", "price": 500})
    laptop = node("Item", name="i2", properties={"name": "Laptop", "price": 1000})
    headphones = node("Item", name="i3", properties={"name": "Headphones", "price": 250})
    charger = node("Item", name="i4", properties={"name": "Charger", "price": 50})
    keyboard = node("Item", name="i5", properties={"name": "Keyboard", "price": 200})
    return create(
        first,
        second,
        third,
        fourth,
        fifth,
        phone,
        laptop,
        headphones,
        charger,
        keyboard,
        first.relationship_to(phone, "CONTAINS"),
        first.relationship_to(charger, "CONTAINS"),
        second.relationship_to(laptop, "CONTAINS"),
        third.relationship_to(phone, "CONTAINS"),
        third.relationship_to(charger, "CONTAINS"),
        fourth.relationship_to(keyboard, "CONTAINS"),
        fifth.relationship_to(phone, "CONTAINS"),
        fifth.relationship_to(headphones, "CONTAINS"),
        fifth.relationship_to(charger, "CONTAINS"),
    ).build()


def by_total() -> Statement:
    """Order the orders by their total."""
    order = node("Order", name="o")
    return match(order).returning(order["id"].alias("order"), order["total"].alias("total")).order_by("total").build()


def by_total_then_date() -> Statement:
    """Order the orders by total, then by order date."""
    order = node("Order", name="o")
    return (
        match(order)
        .returning(
            order["id"].alias("order"),
            order["total"].alias("total"),
            order["orderDate"].alias("orderDate"),
        )
        .order_by(name("total"), name("orderDate"))
        .build()
    )


def by_element_id() -> Statement:
    """Order the orders by their element identifier."""
    order = node("Order", name="o")
    return (
        match(order)
        .returning(order["id"].alias("order"), element_id(order).alias("elementId"))
        .order_by("elementId")
        .build()
    )


def by_discounted_total() -> Statement:
    """Order the orders by a computed discounted total."""
    order = node("Order", name="o")
    return (
        match(order)
        .returning(order["id"].alias("order"), (order["total"] * 0.9).alias("discountedTotal"))
        .order_by("discountedTotal")
        .build()
    )


def by_counted_items() -> Statement:
    """Order the orders by the counted items in a subquery."""
    order = node("Order", name="o")
    items = match(node(name="o").relationship_to(node("Item"), "CONTAINS"))
    return (
        match(order)
        .returning(order["id"].alias("order"), count_subquery(items).alias("itemCount"))
        .order_by("itemCount")
        .build()
    )


def by_count_subquery() -> Statement:
    """Order the orders by an unaliased COUNT subquery."""
    order = node("Order", name="o")
    items = match(node(name="o").relationship_to(node("Item"), "CONTAINS"))
    return match(order).returning(order["id"].alias("order")).order_by(count_subquery(items)).build()


def by_total_ascending() -> Statement:
    """Order the orders by total, spelling out the ascending direction."""
    order = node("Order", name="o")
    return (
        match(order)
        .returning(order["id"].alias("order"), order["total"].alias("total"))
        .order_by(asc(name("total")))
        .build()
    )


def by_total_descending() -> Statement:
    """Order the orders by total, highest first."""
    order = node("Order", name="o")
    return (
        match(order)
        .returning(order["id"].alias("order"), order["total"].alias("total"))
        .order_by(desc(name("total")))
        .build()
    )


def by_two_directions() -> Statement:
    """Order the orders by total descending, then by date ascending."""
    order = node("Order", name="o")
    return (
        match(order)
        .returning(
            order["id"].alias("order"),
            order["total"].alias("total"),
            order["orderDate"].alias("orderDate"),
        )
        .order_by(desc(name("total")), asc(name("orderDate")))
        .build()
    )


def by_status_descending() -> Statement:
    """Order the orders by status, highest first."""
    order = node("Order", name="o")
    return (
        match(order)
        .returning(order["id"].alias("order"), order["status"].alias("status"))
        .order_by(desc(name("status")))
        .build()
    )


def items_in_price_order() -> Statement:
    """Collect each order's item names after ordering the rows by price."""
    order = node("Order", name="o")
    item = node("Item", name="i")
    described = concat(concat(concat(item["name"], " ($"), fn("toString", item["price"])), ")")
    return (
        match(order.relationship_to(item, "CONTAINS"))
        .with_(name("o"), name("i"))
        .order_by(desc(item["price"]))
        .returning(order["id"].alias("order"), fn("collect", described).alias("orderedListOfItems"))
        .build()
    )


def order_by_date_after_projection() -> Statement:
    """Order projected rows by a property the projection does not export."""
    order = node("Order", name="o")
    item = node("Item", name="i")
    return (
        match(order.relationship_to(item, "CONTAINS"))
        .with_(order["id"].alias("order"), item["name"].alias("item"))
        .order_by(order["orderDate"])
        .returning(name("order"), name("item"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "clauses/order-by#setup_example_graph": setup_example_graph,
    "clauses/order-by#by_total": by_total,
    "clauses/order-by#by_total_then_date": by_total_then_date,
    "clauses/order-by#by_element_id": by_element_id,
    "clauses/order-by#by_discounted_total": by_discounted_total,
    "clauses/order-by#by_counted_items": by_counted_items,
    "clauses/order-by#by_count_subquery": by_count_subquery,
    "clauses/order-by#by_total_ascending": by_total_ascending,
    "clauses/order-by#by_total_descending": by_total_descending,
    "clauses/order-by#by_two_directions": by_two_directions,
    "clauses/order-by#by_status_descending": by_status_descending,
    "clauses/order-by#items_in_price_order": items_in_price_order,
    "clauses/order-by#order_by_date_after_projection": order_by_date_after_projection,
}
