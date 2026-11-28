"""Public-DSL transcriptions for the temporal operator statements in the Cypher Manual.

Each transcription returns a finalised statement. Temporal values combine with arithmetic the same
way numbers do, so the transcriptions use the ordinary operators.
"""

from collections.abc import Callable

from cypher_dsl import Statement, fn, lit, name, returning, with_


def add_and_subtract_a_duration() -> Statement:
    """Add one duration to a datetime and subtract it again."""
    moment = name("aDateTime")
    span = name("aDuration")
    return (
        with_(
            fn(
                "localdatetime",
                lit({"year": 1984, "month": 10, "day": 11, "hour": 12, "minute": 31, "second": 14}),
            ).alias("aDateTime"),
            fn("duration", lit({"years": 12, "nanoseconds": 2})).alias("aDuration"),
        )
        .returning((moment + span).alias("addition"), (moment - span).alias("subtraction"))
        .build()
    )


def add_a_month_to_a_date() -> Statement:
    """Add one month to a date."""
    return returning((fn("date", "2011-01-31") + fn("duration", "P1M")).alias("truncatedDate")).build()


def add_months_with_and_without_parentheses() -> Statement:
    """Group two date additions differently."""
    date = fn("date", "2011-01-31")
    month = fn("duration", "P1M")
    year = fn("duration", "P12M")
    return returning(
        ((date + month) + year).alias("date1"),
        (date + (month + year)).alias("date2"),
    ).build()


def add_and_subtract_from_a_date() -> Statement:
    """Add one duration to a date and subtract it again."""
    day = name("aDate")
    span = name("aDuration")
    return (
        with_(
            fn("date", lit({"year": 1984, "month": 10, "day": 11})).alias("aDate"),
            fn("duration", lit({"years": 12, "nanoseconds": 2})).alias("aDuration"),
        )
        .returning((day + span).alias("addition"), (day - span).alias("subtraction"))
        .build()
    )


def multiply_and_divide_a_duration() -> Statement:
    """Scale a duration up and down."""
    span = name("aDuration")
    return (
        with_(fn("duration", lit({"days": 14, "minutes": 12, "seconds": 70, "nanoseconds": 1})).alias("aDuration"))
        .returning(span, (span * 2).alias("multipliedDuration"), (span / 3).alias("dividedDuration"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/temporal-operators#add_and_subtract_a_duration": add_and_subtract_a_duration,
    "expressions/temporal-operators#add_a_month_to_a_date": add_a_month_to_a_date,
    "expressions/temporal-operators#add_months_with_and_without_parentheses": (add_months_with_and_without_parentheses),
    "expressions/temporal-operators#add_and_subtract_from_a_date": add_and_subtract_from_a_date,
    "expressions/temporal-operators#multiply_and_divide_a_duration": multiply_and_divide_a_duration,
}
