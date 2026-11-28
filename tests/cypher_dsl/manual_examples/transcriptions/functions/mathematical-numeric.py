"""Public-DSL transcriptions for the numeric functions page in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/mathematical-numeric.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, fn, lit, match, node, returning


def setup_example_graph() -> Statement:
    """Create the people and relationships the numeric function examples query."""
    alice = node("Developer", name="alice", properties={"name": "Alice", "age": 38, "eyes": "Brown"})
    bob = node("Administrator", name="bob", properties={"name": "Bob", "age": 25, "eyes": "Blue"})
    charlie = node("Administrator", name="charlie", properties={"name": "Charlie", "age": 53, "eyes": "Green"})
    daniel = node("Adminstrator", name="daniel", properties={"name": "Daniel", "age": 54, "eyes": "Brown"})
    eskil = node(
        "Designer",
        name="eskil",
        properties={"name": "Eskil", "age": 41, "eyes": "blue", "likedColors": ["Pink", "Yellow", "Black"]},
    )
    return create(
        alice,
        bob,
        charlie,
        daniel,
        eskil,
        alice.relationship_to(bob, "KNOWS"),
        alice.relationship_to(charlie, "KNOWS"),
        bob.relationship_to(daniel, "KNOWS"),
        charlie.relationship_to(daniel, "KNOWS"),
        bob.relationship_to(eskil, "MARRIED"),
    ).build()


def age_difference() -> Statement:
    """Return both ages and the absolute difference between them."""
    a = node(name="a")
    e = node(name="e")
    return (
        match(a, e)
        .where((a["name"] == "Alice") & (e["name"] == "Eskil"))
        .returning(a["age"], e["age"], fn("abs", a["age"] - e["age"]))
        .build()
    )


def ceil_value() -> Statement:
    """Return the smallest integer no less than 0.1."""
    return returning(fn("ceil", 0.1)).build()


def ceiling_value() -> Statement:
    """Return the smallest integer no less than 0.1 through the synonym ``ceiling``."""
    return returning(fn("ceiling", 0.1)).build()


def floor_value() -> Statement:
    """Return the largest integer no greater than 0.9."""
    return returning(fn("floor", 0.9)).build()


def is_not_a_number() -> Statement:
    """Return whether dividing zero by a floating-point zero gives NaN."""
    return returning(fn("isNaN", lit(0) / lit(0.0))).build()


def random_value() -> Statement:
    """Return a random floating-point number."""
    return returning(fn("rand")).build()


def round_value() -> Statement:
    """Round a positive fractional number to the nearest integer."""
    return returning(fn("round", 3.141592)).build()


def round_negative_value() -> Statement:
    """Round a negative fractional number to the nearest integer."""
    return returning(fn("round", -1.5)).build()


def round_to_three_places() -> Statement:
    """Round a fractional number to three decimal places."""
    return returning(fn("round", 3.141592, 3)).build()


def round_negative_to_integer() -> Statement:
    """Round a negative half to zero decimal places."""
    return returning(fn("round", -1.5, 0)).build()


def round_negative_to_one_place() -> Statement:
    """Round a negative fractional number to one decimal place."""
    return returning(fn("round", -1.55, 1)).build()


def round_up() -> Statement:
    """Round four values away from zero under the ``UP`` mode."""
    return returning(
        fn("round", 1.249, 1, "UP").alias("positive"),
        fn("round", -1.251, 1, "UP").alias("negative"),
        fn("round", 1.25, 1, "UP").alias("positiveTie"),
        fn("round", -1.35, 1, "UP").alias("negativeTie"),
    ).build()


def round_down() -> Statement:
    """Round four values towards zero under the ``DOWN`` mode."""
    return returning(
        fn("round", 1.249, 1, "DOWN").alias("positive"),
        fn("round", -1.251, 1, "DOWN").alias("negative"),
        fn("round", 1.25, 1, "DOWN").alias("positiveTie"),
        fn("round", -1.35, 1, "DOWN").alias("negativeTie"),
    ).build()


def round_ceiling() -> Statement:
    """Round four values towards positive infinity under the ``CEILING`` mode."""
    return returning(
        fn("round", 1.249, 1, "CEILING").alias("positive"),
        fn("round", -1.251, 1, "CEILING").alias("negative"),
        fn("round", 1.25, 1, "CEILING").alias("positiveTie"),
        fn("round", -1.35, 1, "CEILING").alias("negativeTie"),
    ).build()


def round_floor() -> Statement:
    """Round four values towards negative infinity under the ``FLOOR`` mode."""
    return returning(
        fn("round", 1.249, 1, "FLOOR").alias("positive"),
        fn("round", -1.251, 1, "FLOOR").alias("negative"),
        fn("round", 1.25, 1, "FLOOR").alias("positiveTie"),
        fn("round", -1.35, 1, "FLOOR").alias("negativeTie"),
    ).build()


def round_half_up() -> Statement:
    """Round four values away from zero on a tie under the ``HALF_UP`` mode."""
    return returning(
        fn("round", 1.249, 1, "HALF_UP").alias("positive"),
        fn("round", -1.251, 1, "HALF_UP").alias("negative"),
        fn("round", 1.25, 1, "HALF_UP").alias("positiveTie"),
        fn("round", -1.35, 1, "HALF_UP").alias("negativeTie"),
    ).build()


def round_half_down() -> Statement:
    """Round four values towards zero on a tie under the ``HALF_DOWN`` mode."""
    return returning(
        fn("round", 1.249, 1, "HALF_DOWN").alias("positive"),
        fn("round", -1.251, 1, "HALF_DOWN").alias("negative"),
        fn("round", 1.25, 1, "HALF_DOWN").alias("positiveTie"),
        fn("round", -1.35, 1, "HALF_DOWN").alias("negativeTie"),
    ).build()


def round_half_even() -> Statement:
    """Round four values to the even neighbour on a tie under the ``HALF_EVEN`` mode."""
    return returning(
        fn("round", 1.249, 1, "HALF_EVEN").alias("positive"),
        fn("round", -1.251, 1, "HALF_EVEN").alias("negative"),
        fn("round", 1.25, 1, "HALF_EVEN").alias("positiveTie"),
        fn("round", -1.35, 1, "HALF_EVEN").alias("negativeTie"),
    ).build()


def sign_value() -> Statement:
    """Return the sign of a negative and of a positive number."""
    return returning(fn("sign", -17), fn("sign", 0.1)).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/mathematical-numeric#setup_example_graph": setup_example_graph,
    "functions/mathematical-numeric#age_difference": age_difference,
    "functions/mathematical-numeric#ceil_value": ceil_value,
    "functions/mathematical-numeric#ceiling_value": ceiling_value,
    "functions/mathematical-numeric#floor_value": floor_value,
    "functions/mathematical-numeric#is_not_a_number": is_not_a_number,
    "functions/mathematical-numeric#random_value": random_value,
    "functions/mathematical-numeric#round_value": round_value,
    "functions/mathematical-numeric#round_negative_value": round_negative_value,
    "functions/mathematical-numeric#round_to_three_places": round_to_three_places,
    "functions/mathematical-numeric#round_negative_to_integer": round_negative_to_integer,
    "functions/mathematical-numeric#round_negative_to_one_place": round_negative_to_one_place,
    "functions/mathematical-numeric#round_up": round_up,
    "functions/mathematical-numeric#round_down": round_down,
    "functions/mathematical-numeric#round_ceiling": round_ceiling,
    "functions/mathematical-numeric#round_floor": round_floor,
    "functions/mathematical-numeric#round_half_up": round_half_up,
    "functions/mathematical-numeric#round_half_down": round_half_down,
    "functions/mathematical-numeric#round_half_even": round_half_even,
    "functions/mathematical-numeric#sign_value": sign_value,
}
