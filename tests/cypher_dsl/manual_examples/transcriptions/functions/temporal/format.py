"""Public-DSL transcriptions for the format function page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream source in
``data/functions/temporal/format.json``; these transcriptions do not restate it. Every example binds the
temporal value through ``WITH`` and formats it in the following ``RETURN``.
"""

from collections.abc import Callable

from cypher_dsl import Statement, fn, lit, name, with_

DATETIME = "1986-11-18T6:04:45.123456789+01:00[Europe/Berlin]"


def us_and_eu_dates() -> Statement:
    """Format one datetime as a month-first and a day-first date."""
    dt = name("dt")
    return (
        with_(fn("datetime", DATETIME).alias("dt"))
        .returning(fn("format", dt, "MM/dd/yyyy").alias("US"), fn("format", dt, "dd/MM/yyyy").alias("EU"))
        .build()
    )


def long_date() -> Statement:
    """Format a datetime with the weekday, month name, era and year."""
    dt = name("dt")
    return (
        with_(fn("datetime", DATETIME).alias("dt"))
        .returning(fn("format", dt, "EEEE, MMMM d, G uuuu").alias("instanceString"))
        .build()
    )


def day_of_year_and_week() -> Statement:
    """Format a datetime with the day of the year and the day of the week, each with a literal suffix."""
    dt = name("dt")
    return (
        with_(fn("datetime", DATETIME).alias("dt"))
        .returning(fn("format", dt, "DDD'nd day of the year,' c'rd day of the week'").alias("instanceString"))
        .build()
    )


def hours_and_offsets() -> Statement:
    """Format a datetime with a 24-hour and a 12-hour clock, each with its zone."""
    dt = name("dt")
    return (
        with_(fn("datetime", DATETIME).alias("dt"))
        .returning(fn("format", dt, "k:mm z").alias("CET"), fn("format", dt, "K:mm O").alias("GMT"))
        .build()
    )


def minute_second_and_millisecond() -> Statement:
    """Format a datetime with a named month, the minute and second of the hour, and the millisecond of the day."""
    dt = name("dt")
    return (
        with_(fn("datetime", DATETIME).alias("dt"))
        .returning(
            fn("format", dt, "LLL d,' minute 'm', second 's', millisecond of the day 'A").alias("instanceString")
        )
        .build()
    )


def padded_year() -> Statement:
    """Format a datetime with a padded year."""
    dt = name("dt")
    return (
        with_(fn("datetime", DATETIME).alias("dt")).returning(fn("format", dt, "pppYY").alias("instanceString")).build()
    )


def duration_years_and_months() -> Statement:
    """Format a duration with and without its years."""
    d = name("d")
    return (
        with_(fn("duration", lit({"years": 1, "months": 4})).alias("d"))
        .returning(
            fn("format", d, "y 'years' q 'quarters' M 'months'").alias("withYears"),
            fn("format", d, "q 'quarters' M 'months'").alias("withoutYears"),
        )
        .build()
    )


def duration_weeks_and_days() -> Statement:
    """Format a duration with and without its weeks."""
    d = name("d")
    return (
        with_(fn("duration", lit({"weeks": 3, "days": 4})).alias("d"))
        .returning(
            fn("format", d, "w 'weeks' d 'days'").alias("withWeeks"), fn("format", d, "d 'days'").alias("withoutWeeks")
        )
        .build()
    )


def duration_hours_and_minutes() -> Statement:
    """Format a duration with and without its hours."""
    d = name("d")
    return (
        with_(fn("duration", lit({"days": 4, "hours": 5, "minutes": 6, "seconds": 7})).alias("d"))
        .returning(
            fn("format", d, "h 'hours' m 'minutes'").alias("withHours"),
            fn("format", d, "m 'minutes'").alias("withoutHours"),
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/temporal/format#us_and_eu_dates": us_and_eu_dates,
    "functions/temporal/format#long_date": long_date,
    "functions/temporal/format#day_of_year_and_week": day_of_year_and_week,
    "functions/temporal/format#hours_and_offsets": hours_and_offsets,
    "functions/temporal/format#minute_second_and_millisecond": minute_second_and_millisecond,
    "functions/temporal/format#padded_year": padded_year,
    "functions/temporal/format#duration_years_and_months": duration_years_and_months,
    "functions/temporal/format#duration_weeks_and_days": duration_weeks_and_days,
    "functions/temporal/format#duration_hours_and_minutes": duration_hours_and_minutes,
}
