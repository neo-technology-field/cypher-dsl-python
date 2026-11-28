"""Public-DSL transcriptions for the duration function statements in the Cypher Manual.

Each transcription returns a finalised statement. The duration functions are ordinary function
calls, so the transcriptions use ``fn`` and let the renderer apply its literal rules.
"""

from collections.abc import Callable

from cypher_dsl import Statement, fn, list_, lit, name, returning, unwind


def duration_from_maps() -> Statement:
    """Build durations from maps that mix date and time components."""
    values = list_(
        fn("duration", lit({"days": 14, "hours": 16, "minutes": 12})),
        fn("duration", lit({"months": 5, "days": 1.5})),
        fn("duration", lit({"months": 0.75})),
        fn("duration", lit({"weeks": 2.5})),
        fn(
            "duration",
            lit(
                {
                    "minutes": 1.5,
                    "seconds": 1,
                    "milliseconds": 123,
                    "microseconds": 456,
                    "nanoseconds": 789,
                }
            ),
        ),
        fn("duration", lit({"minutes": 1.5, "seconds": 1, "nanoseconds": 123456789})),
    )
    span = name("aDuration")
    return unwind(values, span).returning(span).build()


def duration_from_strings() -> Statement:
    """Build durations from ISO 8601 strings and from a formatted string."""
    values = list_(
        fn("duration", "P14DT16H12M"),
        fn("duration", "P5M1.5D"),
        fn("duration", "P0.75M"),
        fn("duration", "PT0.75M"),
        fn("duration", "P2012-02-02T14:37:21.545"),
        fn("duration", "5 hours 6 minutes", "h 'hours' m 'minutes'"),
    )
    span = name("aDuration")
    return unwind(values, span).returning(span).build()


def durations_between_temporal_values() -> Statement:
    """Build the duration between pairs of dates, times and datetimes."""
    values = list_(
        fn("duration.between", fn("date", "1984-10-11"), fn("date", "1985-11-25")),
        fn("duration.between", fn("date", "1985-11-25"), fn("date", "1984-10-11")),
        fn("duration.between", fn("date", "1984-10-11"), fn("datetime", "1984-10-12T21:40:32.142+0100")),
        fn("duration.between", fn("date", "2015-06-24"), fn("localtime", "14:30")),
        fn("duration.between", fn("localtime", "14:30"), fn("time", "16:30+0100")),
        fn(
            "duration.between",
            fn("localdatetime", "2015-07-21T21:40:32.142"),
            fn("localdatetime", "2016-07-21T21:45:22.142"),
        ),
        fn(
            "duration.between",
            fn(
                "datetime",
                lit({"year": 2017, "month": 10, "day": 29, "hour": 0, "timezone": "Europe/Stockholm"}),
            ),
            fn(
                "datetime",
                lit({"year": 2017, "month": 10, "day": 29, "hour": 0, "timezone": "Europe/London"}),
            ),
        ),
    )
    span = name("aDuration")
    return unwind(values, span).returning(span).build()


def duration_between_function() -> Statement:
    """Call the duration_between function with two dates."""
    return returning(
        fn("duration_between", fn("date", "1984-10-11"), fn("date", "1985-11-25")).alias("aDuration")
    ).build()


def durations_in_days() -> Statement:
    """Build the whole days between pairs of dates, times and datetimes."""
    values = list_(
        fn("duration.inDays", fn("date", "1984-10-11"), fn("date", "1985-11-25")),
        fn("duration.inDays", fn("date", "1985-11-25"), fn("date", "1984-10-11")),
        fn("duration.inDays", fn("date", "1984-10-11"), fn("datetime", "1984-10-12T21:40:32.142+0100")),
        fn("duration.inDays", fn("date", "2015-06-24"), fn("localtime", "14:30")),
        fn(
            "duration.inDays",
            fn("localdatetime", "2015-07-21T21:40:32.142"),
            fn("localdatetime", "2016-07-21T21:45:22.142"),
        ),
        fn(
            "duration.inDays",
            fn(
                "datetime",
                lit({"year": 2017, "month": 10, "day": 29, "hour": 0, "timezone": "Europe/Stockholm"}),
            ),
            fn(
                "datetime",
                lit({"year": 2017, "month": 10, "day": 29, "hour": 0, "timezone": "Europe/London"}),
            ),
        ),
    )
    span = name("aDuration")
    return unwind(values, span).returning(span).build()


def durations_in_months() -> Statement:
    """Build the whole months between pairs of dates, times and datetimes."""
    values = list_(
        fn("duration.inMonths", fn("date", "1984-10-11"), fn("date", "1985-11-25")),
        fn("duration.inMonths", fn("date", "1985-11-25"), fn("date", "1984-10-11")),
        fn("duration.inMonths", fn("date", "1984-10-11"), fn("datetime", "1984-10-12T21:40:32.142+0100")),
        fn("duration.inMonths", fn("date", "2015-06-24"), fn("localtime", "14:30")),
        fn(
            "duration.inMonths",
            fn("localdatetime", "2015-07-21T21:40:32.142"),
            fn("localdatetime", "2016-07-21T21:45:22.142"),
        ),
        fn(
            "duration.inMonths",
            fn(
                "datetime",
                lit({"year": 2017, "month": 10, "day": 29, "hour": 0, "timezone": "Europe/Stockholm"}),
            ),
            fn(
                "datetime",
                lit({"year": 2017, "month": 10, "day": 29, "hour": 0, "timezone": "Europe/London"}),
            ),
        ),
    )
    span = name("aDuration")
    return unwind(values, span).returning(span).build()


def durations_in_seconds() -> Statement:
    """Build the whole seconds between pairs of dates and datetimes."""
    values = list_(
        fn("duration.inSeconds", fn("date", "1984-10-11"), fn("date", "1984-10-12")),
        fn("duration.inSeconds", fn("date", "1984-10-12"), fn("date", "1984-10-11")),
        fn("duration.inSeconds", fn("date", "1984-10-11"), fn("datetime", "1984-10-12T01:00:32.142+0100")),
        fn("duration.inSeconds", fn("date", "2015-06-24"), fn("localtime", "14:30")),
        fn(
            "duration.inSeconds",
            fn(
                "datetime",
                lit({"year": 2017, "month": 10, "day": 29, "hour": 0, "timezone": "Europe/Stockholm"}),
            ),
            fn(
                "datetime",
                lit({"year": 2017, "month": 10, "day": 29, "hour": 0, "timezone": "Europe/London"}),
            ),
        ),
    )
    span = name("aDuration")
    return unwind(values, span).returning(span).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/temporal/duration#duration_from_maps": duration_from_maps,
    "functions/temporal/duration#duration_from_strings": duration_from_strings,
    "functions/temporal/duration#durations_between_temporal_values": durations_between_temporal_values,
    "functions/temporal/duration#duration_between_function": duration_between_function,
    "functions/temporal/duration#durations_in_days": durations_in_days,
    "functions/temporal/duration#durations_in_months": durations_in_months,
    "functions/temporal/duration#durations_in_seconds": durations_in_seconds,
}
