"""Public-DSL transcriptions for the logarithmic functions page in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/mathematical-logarithmic.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import Statement, fn, returning


def euler_number() -> Statement:
    """Return Euler's number."""
    return returning(fn("e")).build()


def exponential() -> Statement:
    """Return e raised to the given power."""
    return returning(fn("exp", 2)).build()


def logarithm_base_10() -> Statement:
    """Return the base 10 logarithm of 27."""
    return returning(fn("log", 27)).build()


def natural_logarithm() -> Statement:
    """Return the natural logarithm of 27."""
    return returning(fn("ln", 27)).build()


def logarithm_base_10_alias() -> Statement:
    """Return the base 10 logarithm of 27 through the synonym ``log10``."""
    return returning(fn("log10", 27)).build()


def square_root() -> Statement:
    """Return the square root of 256."""
    return returning(fn("sqrt", 256)).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/mathematical-logarithmic#euler_number": euler_number,
    "functions/mathematical-logarithmic#exponential": exponential,
    "functions/mathematical-logarithmic#logarithm_base_10": logarithm_base_10,
    "functions/mathematical-logarithmic#natural_logarithm": natural_logarithm,
    "functions/mathematical-logarithmic#logarithm_base_10_alias": logarithm_base_10_alias,
    "functions/mathematical-logarithmic#square_root": square_root,
}
