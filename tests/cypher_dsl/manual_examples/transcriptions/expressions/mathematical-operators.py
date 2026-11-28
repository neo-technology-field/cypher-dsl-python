"""Public-DSL transcriptions for the mathematical operator statements in the Cypher Manual.

Each transcription returns a finalised statement. The power operator and the two precedence
examples that use it carry no transcription because the transcriptions hold no power operator.
"""

from collections.abc import Callable

from cypher_dsl import Statement, assign, create, lit, node, returning


def addition() -> Statement:
    """Add two integers."""
    return returning((lit(10) + 5).alias("result")).build()


def unary_plus() -> Statement:
    """Apply the unary plus."""
    return returning((+lit(5)).alias("result")).build()


def subtraction() -> Statement:
    """Subtract one integer from another."""
    return returning((lit(10) - 5).alias("result")).build()


def unary_minus() -> Statement:
    """Apply the unary minus."""
    return returning((-lit(5)).alias("result")).build()


def multiplication() -> Statement:
    """Multiply two integers."""
    return returning((lit(10) * 5).alias("result")).build()


def division() -> Statement:
    """Divide one integer by another."""
    return returning((lit(10) / 5).alias("result")).build()


def modulo() -> Statement:
    """Take the remainder of a division."""
    return returning((lit(10) % 3).alias("result")).build()


def discounted_price() -> Statement:
    """Write a price reduced by fifteen percent."""
    product = node("Product", name="p", properties={"price": 10})
    discount = product["price"] * (lit(1) - 0.15)
    return (
        create(product)
        .set_(assign(product["discountPrice"], discount))
        .returning(product["discountPrice"].alias("discountPrice"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/mathematical-operators#addition": addition,
    "expressions/mathematical-operators#unary_plus": unary_plus,
    "expressions/mathematical-operators#subtraction": subtraction,
    "expressions/mathematical-operators#unary_minus": unary_minus,
    "expressions/mathematical-operators#multiplication": multiplication,
    "expressions/mathematical-operators#division": division,
    "expressions/mathematical-operators#modulo": modulo,
    "expressions/mathematical-operators#discounted_price": discounted_price,
}
