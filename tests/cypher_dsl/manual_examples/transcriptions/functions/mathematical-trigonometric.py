"""Public-DSL transcriptions for the mathematical and trigonometric functions page.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/mathematical-trigonometric.json``; these transcriptions do not restate
it. Every example on the page is an ordinary call the library renders through ``fn``.
"""

from collections.abc import Callable

from cypher_dsl import Statement, create, fn, lit, node, returning


def acos() -> Statement:
    """Return the arccosine of a value."""
    return returning(fn("acos", 0.5)).build()


def asin() -> Statement:
    """Return the arcsine of a value."""
    return returning(fn("asin", 0.5)).build()


def atan() -> Statement:
    """Return the arctangent of a value."""
    return returning(fn("atan", 0.5)).build()


def atan2() -> Statement:
    """Return the arctangent of two coordinates."""
    return returning(fn("atan2", 0.5, 0.6)).build()


def cos() -> Statement:
    """Return the cosine of a value."""
    return returning(fn("cos", 0.5)).build()


def cosh() -> Statement:
    """Return the hyperbolic cosine of a value."""
    return returning(fn("cosh", 0.7)).build()


def cot() -> Statement:
    """Return the cotangent of a value."""
    return returning(fn("cot", 0.5)).build()


def coth() -> Statement:
    """Return the hyperbolic cotangent of a value."""
    return returning(fn("coth", 0.7)).build()


def degrees() -> Statement:
    """Return radians converted to degrees."""
    return returning(fn("degrees", 3.14159)).build()


def haversin() -> Statement:
    """Return the haversine of a value."""
    return returning(fn("haversin", 0.5)).build()


def haversine_distance() -> Statement:
    """Create two cities and return their great-circle distance in kilometres."""
    berlin = node("City", name="ber", properties={"lat": 52.5, "lon": 13.4})
    san_francisco = node("City", name="sm", properties={"lat": 37.5, "lon": -122.3})
    distance = (
        lit(2)
        * lit(6371)
        * fn(
            "asin",
            fn(
                "sqrt",
                fn("haversin", fn("radians", san_francisco["lat"] - berlin["lat"]))
                + fn("cos", fn("radians", san_francisco["lat"]))
                * fn("cos", fn("radians", berlin["lat"]))
                * fn("haversin", fn("radians", san_francisco["lon"] - berlin["lon"])),
            ),
        )
    )
    return create(berlin, san_francisco).returning(distance.alias("dist")).build()


def pi() -> Statement:
    """Return the constant pi."""
    return returning(fn("pi")).build()


def radians() -> Statement:
    """Return degrees converted to radians."""
    return returning(fn("radians", 180)).build()


def sin() -> Statement:
    """Return the sine of a value."""
    return returning(fn("sin", 0.5)).build()


def sinh() -> Statement:
    """Return the hyperbolic sine of a value."""
    return returning(fn("sinh", 0.7)).build()


def tan() -> Statement:
    """Return the tangent of a value."""
    return returning(fn("tan", 0.5)).build()


def tanh() -> Statement:
    """Return the hyperbolic tangent of a value."""
    return returning(fn("tanh", 0.7)).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/mathematical-trigonometric#acos": acos,
    "functions/mathematical-trigonometric#asin": asin,
    "functions/mathematical-trigonometric#atan": atan,
    "functions/mathematical-trigonometric#atan2": atan2,
    "functions/mathematical-trigonometric#cos": cos,
    "functions/mathematical-trigonometric#cosh": cosh,
    "functions/mathematical-trigonometric#cot": cot,
    "functions/mathematical-trigonometric#coth": coth,
    "functions/mathematical-trigonometric#degrees": degrees,
    "functions/mathematical-trigonometric#haversin": haversin,
    "functions/mathematical-trigonometric#haversine_distance": haversine_distance,
    "functions/mathematical-trigonometric#pi": pi,
    "functions/mathematical-trigonometric#radians": radians,
    "functions/mathematical-trigonometric#sin": sin,
    "functions/mathematical-trigonometric#sinh": sinh,
    "functions/mathematical-trigonometric#tan": tan,
    "functions/mathematical-trigonometric#tanh": tanh,
}
