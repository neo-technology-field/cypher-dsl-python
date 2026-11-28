"""Public-DSL transcriptions for the temporal function page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/temporal/index.json``; these transcriptions do not restate it.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    fn,
    list_,
    map_,
    name,
    returning,
    unwind,
    with_,
)


def current_date() -> Statement:
    """Return the current date."""
    return returning(fn("date").alias("currentDate")).build()


def current_date_in_los_angeles() -> Statement:
    """Return the current date in a named time zone."""
    return returning(fn("date", map_({"timezone": "America/Los Angeles"})).alias("currentDateInLA")).build()


def date_from_calendar_date() -> Statement:
    """Build dates from a calendar year, month and day, or from a shorter prefix."""
    values = list_(
        fn("date", map_({"year": 1984, "month": 10, "day": 11})),
        fn("date", map_({"year": 1984, "month": 10})),
        fn("date", map_({"year": 1984})),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def date_from_week_date() -> Statement:
    """Build dates from a year and week, with an optional day of the week."""
    values = list_(
        fn("date", map_({"year": 1984, "week": 10, "dayOfWeek": 3})),
        fn("date", map_({"year": 1984, "week": 10})),
        fn("date", map_({"year": 1984})),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def date_from_quarter_date() -> Statement:
    """Build dates from a year and quarter, with an optional day of the quarter."""
    values = list_(
        fn("date", map_({"year": 1984, "quarter": 3, "dayOfQuarter": 45})),
        fn("date", map_({"year": 1984, "quarter": 3})),
        fn("date", map_({"year": 1984})),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def date_from_ordinal_date() -> Statement:
    """Build dates from a year and an ordinal day, or from the year alone."""
    values = list_(
        fn("date", map_({"year": 1984, "ordinalDay": 202})),
        fn("date", map_({"year": 1984})),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def date_from_other_temporal() -> Statement:
    """Build dates from a date, a local datetime and a datetime value."""
    values = list_(
        fn("date", map_({"year": 1984, "month": 11, "day": 11})),
        fn(
            "localdatetime",
            map_({"year": 1984, "month": 11, "day": 11, "hour": 12, "minute": 31, "second": 14}),
        ),
        fn("datetime", map_({"year": 1984, "month": 11, "day": 11, "hour": 12, "timezone": "+01:00"})),
    )
    return (
        unwind(values, name("dd"))
        .returning(
            fn("date", map_({"date": name("dd")})).alias("dateOnly"),
            fn("date", map_({"date": name("dd"), "day": 28})).alias("dateDay"),
        )
        .build()
    )


def date_from_string() -> Statement:
    """Build dates from strings in the supported calendar, week, ordinal and format forms."""
    values = list_(
        fn("date", "2015-07-21"),
        fn("date", "2015-07"),
        fn("date", "201507"),
        fn("date", "2015-W30-2"),
        fn("date", "2015202"),
        fn("date", "2015"),
        fn("date", "11/18/1986", "MM/dd/yyyy"),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def date_realtime() -> Statement:
    """Return the date at the start of the statement."""
    return returning(fn("date.realtime").alias("currentDate")).build()


def date_realtime_zone() -> Statement:
    """Return the date at the start of the statement in a named time zone."""
    return returning(fn("date.realtime", "America/Los Angeles").alias("currentDateInLA")).build()


def date_statement() -> Statement:
    """Return the date at the start of the statement."""
    return returning(fn("date.statement").alias("currentDate")).build()


def date_transaction() -> Statement:
    """Return the date at the start of the transaction."""
    return returning(fn("date.transaction").alias("currentDate")).build()


def date_truncate() -> Statement:
    """Truncate a datetime to each supported date unit."""
    moment = fn(
        "datetime",
        map_(
            {
                "year": 2017,
                "month": 11,
                "day": 11,
                "hour": 12,
                "minute": 31,
                "second": 14,
                "nanosecond": 645876123,
                "timezone": "+01:00",
            }
        ),
    )
    d = name("d")
    return (
        with_(moment.alias("d"))
        .returning(
            fn("date.truncate", "millennium", d).alias("truncMillenium"),
            fn("date.truncate", "century", d).alias("truncCentury"),
            fn("date.truncate", "decade", d).alias("truncDecade"),
            fn("date.truncate", "year", d, map_({"day": 5})).alias("truncYear"),
            fn("date.truncate", "weekYear", d).alias("truncWeekYear"),
            fn("date.truncate", "quarter", d).alias("truncQuarter"),
            fn("date.truncate", "month", d).alias("truncMonth"),
            fn("date.truncate", "week", d, map_({"dayOfWeek": 2})).alias("truncWeek"),
            fn("date.truncate", "day", d).alias("truncDay"),
        )
        .build()
    )


def current_datetime() -> Statement:
    """Return the current datetime."""
    return returning(fn("datetime").alias("currentDateTime")).build()


def current_datetime_in_los_angeles() -> Statement:
    """Return the current datetime in a named time zone."""
    return returning(fn("datetime", map_({"timezone": "America/Los Angeles"})).alias("currentDateTimeInLA")).build()


def datetime_from_calendar() -> Statement:
    """Build datetimes from calendar fields, with optional fractions and time zone."""
    values = list_(
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "month": 10,
                    "day": 11,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "millisecond": 123,
                    "microsecond": 456,
                    "nanosecond": 789,
                }
            ),
        ),
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "month": 10,
                    "day": 11,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "millisecond": 645,
                    "timezone": "+01:00",
                }
            ),
        ),
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "month": 10,
                    "day": 11,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "nanosecond": 645876123,
                    "timezone": "Europe/Stockholm",
                }
            ),
        ),
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "month": 10,
                    "day": 11,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "timezone": "+01:00",
                }
            ),
        ),
        fn(
            "datetime",
            map_({"year": 1984, "month": 10, "day": 11, "hour": 12, "minute": 31, "second": 14}),
        ),
        fn(
            "datetime",
            map_({"year": 1984, "month": 10, "day": 11, "hour": 12, "minute": 31, "timezone": "Europe/Stockholm"}),
        ),
        fn("datetime", map_({"year": 1984, "month": 10, "day": 11, "hour": 12, "timezone": "+01:00"})),
        fn("datetime", map_({"year": 1984, "month": 10, "day": 11, "timezone": "Europe/Stockholm"})),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def datetime_from_week() -> Statement:
    """Build datetimes from week-date fields, with optional fractions and time zone."""
    values = list_(
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "week": 10,
                    "dayOfWeek": 3,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "millisecond": 645,
                }
            ),
        ),
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "week": 10,
                    "dayOfWeek": 3,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "microsecond": 645876,
                    "timezone": "+01:00",
                }
            ),
        ),
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "week": 10,
                    "dayOfWeek": 3,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "nanosecond": 645876123,
                    "timezone": "Europe/Stockholm",
                }
            ),
        ),
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "week": 10,
                    "dayOfWeek": 3,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "timezone": "Europe/Stockholm",
                }
            ),
        ),
        fn(
            "datetime",
            map_({"year": 1984, "week": 10, "dayOfWeek": 3, "hour": 12, "minute": 31, "second": 14}),
        ),
        fn(
            "datetime",
            map_({"year": 1984, "week": 10, "dayOfWeek": 3, "hour": 12, "timezone": "+01:00"}),
        ),
        fn("datetime", map_({"year": 1984, "week": 10, "dayOfWeek": 3, "timezone": "Europe/Stockholm"})),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def datetime_from_quarter() -> Statement:
    """Build datetimes from quarter-date fields, with optional fractions and time zone."""
    values = list_(
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "quarter": 3,
                    "dayOfQuarter": 45,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "microsecond": 645876,
                }
            ),
        ),
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "quarter": 3,
                    "dayOfQuarter": 45,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "timezone": "+01:00",
                }
            ),
        ),
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "quarter": 3,
                    "dayOfQuarter": 45,
                    "hour": 12,
                    "timezone": "Europe/Stockholm",
                }
            ),
        ),
        fn("datetime", map_({"year": 1984, "quarter": 3, "dayOfQuarter": 45})),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def datetime_from_ordinal() -> Statement:
    """Build datetimes from an ordinal day, with optional fractions and time zone."""
    values = list_(
        fn(
            "datetime",
            map_(
                {
                    "year": 1984,
                    "ordinalDay": 202,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "millisecond": 645,
                }
            ),
        ),
        fn(
            "datetime",
            map_({"year": 1984, "ordinalDay": 202, "hour": 12, "minute": 31, "second": 14, "timezone": "+01:00"}),
        ),
        fn("datetime", map_({"year": 1984, "ordinalDay": 202, "timezone": "Europe/Stockholm"})),
        fn("datetime", map_({"year": 1984, "ordinalDay": 202})),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def datetime_from_string() -> Statement:
    """Build datetimes from strings in the supported calendar, week, ordinal and format forms."""
    values = list_(
        fn("datetime", "2015-07-21T21:40:32.142+0100"),
        fn("datetime", "2015-W30-2T214032.142Z"),
        fn("datetime", "2015T214032-0100"),
        fn("datetime", "20150721T21:40-01:30"),
        fn("datetime", "2015-W30T2140-02"),
        fn("datetime", "2015202T21+18:00"),
        fn("datetime", "2015-07-21T21:40:32.142[Europe/London]"),
        fn("datetime", "2015-07-21T21:40:32.142-04[America/New_York]"),
        fn("datetime", "Tuesday, November 18, AD 1986", "EEEE, MMMM d, G uuuu"),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def datetime_from_date() -> Statement:
    """Build datetimes from a date and the time fields supplied alongside it."""
    dd = name("dd")
    return (
        with_(fn("date", map_({"year": 1984, "month": 10, "day": 11})).alias("dd"))
        .returning(
            fn(
                "datetime",
                map_({"date": dd, "hour": 10, "minute": 10, "second": 10}),
            ).alias("dateHHMMSS"),
            fn(
                "datetime",
                map_({"date": dd, "hour": 10, "minute": 10, "second": 10, "timezone": "+05:00"}),
            ).alias("dateHHMMSSTimezone"),
            fn(
                "datetime",
                map_({"date": dd, "day": 28, "hour": 10, "minute": 10, "second": 10}),
            ).alias("dateDDHHMMSS"),
            fn(
                "datetime",
                map_({"date": dd, "day": 28, "hour": 10, "minute": 10, "second": 10, "timezone": "Pacific/Honolulu"}),
            ).alias("dateDDHHMMSSTimezone"),
        )
        .build()
    )


def datetime_from_date_and_time() -> Statement:
    """Build datetimes from a date and a time value."""
    tt = name("tt")
    return (
        with_(
            fn(
                "time", map_({"hour": 12, "minute": 31, "second": 14, "microsecond": 645876, "timezone": "+01:00"})
            ).alias("tt")
        )
        .returning(
            fn("datetime", map_({"year": 1984, "month": 10, "day": 11, "time": tt})).alias("YYYYMMDDTime"),
            fn(
                "datetime",
                map_({"year": 1984, "month": 10, "day": 11, "time": tt, "timezone": "+05:00"}),
            ).alias("YYYYMMDDTimeTimezone"),
            fn(
                "datetime",
                map_({"year": 1984, "month": 10, "day": 11, "time": tt, "second": 42}),
            ).alias("YYYYMMDDTimeSS"),
            fn(
                "datetime",
                map_({"year": 1984, "month": 10, "day": 11, "time": tt, "second": 42, "timezone": "Pacific/Honolulu"}),
            ).alias("YYYYMMDDTimeSSTimezone"),
        )
        .build()
    )


def datetime_from_date_and_local_time() -> Statement:
    """Build datetimes from a date and a local time value."""
    dd = name("dd")
    tt = name("tt")
    return (
        with_(
            fn("date", map_({"year": 1984, "month": 10, "day": 11})).alias("dd"),
            fn("localtime", map_({"hour": 12, "minute": 31, "second": 14, "millisecond": 645})).alias("tt"),
        )
        .returning(
            fn("datetime", map_({"date": dd, "time": tt})).alias("dateTime"),
            fn("datetime", map_({"date": dd, "time": tt, "timezone": "+05:00"})).alias("dateTimeTimezone"),
            fn("datetime", map_({"date": dd, "time": tt, "day": 28, "second": 42})).alias("dateTimeDDSS"),
            fn(
                "datetime",
                map_({"date": dd, "time": tt, "day": 28, "second": 42, "timezone": "Pacific/Honolulu"}),
            ).alias("dateTimeDDSSTimezone"),
        )
        .build()
    )


def datetime_from_datetime() -> Statement:
    """Build datetimes from another datetime, replacing selected fields."""
    dd = name("dd")
    return (
        with_(
            fn(
                "datetime",
                map_({"year": 1984, "month": 10, "day": 11, "hour": 12, "timezone": "Europe/Stockholm"}),
            ).alias("dd")
        )
        .returning(
            fn("datetime", map_({"datetime": dd})).alias("dateTime"),
            fn("datetime", map_({"datetime": dd, "timezone": "+05:00"})).alias("dateTimeTimezone"),
            fn("datetime", map_({"datetime": dd, "day": 28, "second": 42})).alias("dateTimeDDSS"),
            fn(
                "datetime",
                map_({"datetime": dd, "day": 28, "second": 42, "timezone": "Pacific/Honolulu"}),
            ).alias("dateTimeDDSSTimezone"),
        )
        .build()
    )


def datetime_from_epoch_seconds() -> Statement:
    """Build a datetime from epoch seconds plus a nanosecond field."""
    return returning(
        fn("datetime", map_({"epochSeconds": fn("timestamp") / 1000, "nanosecond": 23})).alias("theDate")
    ).build()


def datetime_from_epoch_millis() -> Statement:
    """Build a datetime from epoch milliseconds."""
    return returning(fn("datetime", map_({"epochMillis": 424797300000})).alias("theDate")).build()


def zoned_datetime_from_string() -> Statement:
    """Build a zoned datetime from a string."""
    return returning(fn("zoned_datetime", "2022-06-14T10:02:30Z").alias("theDateTime")).build()


def datetime_from_epoch() -> Statement:
    """Build a datetime from epoch seconds and a nanosecond field."""
    return (
        with_(fn("datetime.fromEpoch", 1683000000, 123456789).alias("dateTimeFromEpoch"))
        .returning(name("dateTimeFromEpoch"))
        .build()
    )


def datetime_from_epoch_millis_function() -> Statement:
    """Build a datetime from epoch milliseconds with the fromEpochMillis function."""
    return (
        with_(fn("datetime.fromEpochMillis", 1724198400000).alias("dateTimeFromMillis"))
        .returning(name("dateTimeFromMillis"))
        .build()
    )


def datetime_realtime() -> Statement:
    """Return the datetime at the start of the statement."""
    return returning(fn("datetime.realtime").alias("currentDateTime")).build()


def datetime_statement() -> Statement:
    """Return the datetime at the start of the statement."""
    return returning(fn("datetime.statement").alias("currentDateTime")).build()


def datetime_transaction() -> Statement:
    """Return the datetime at the start of the transaction."""
    return returning(fn("datetime.transaction").alias("currentDateTime")).build()


def datetime_transaction_in_los_angeles() -> Statement:
    """Return the datetime at the start of the transaction in a named time zone."""
    return returning(fn("datetime.transaction", "America/Los Angeles").alias("currentDateTimeInLA")).build()


def datetime_truncate() -> Statement:
    """Truncate a datetime to each supported unit, with an optional time zone."""
    moment = fn(
        "datetime",
        map_(
            {
                "year": 2017,
                "month": 11,
                "day": 11,
                "hour": 12,
                "minute": 31,
                "second": 14,
                "nanosecond": 645876123,
                "timezone": "+03:00",
            }
        ),
    )
    d = name("d")
    return (
        with_(moment.alias("d"))
        .returning(
            fn("datetime.truncate", "millennium", d, map_({"timezone": "Europe/Stockholm"})).alias("truncMillenium"),
            fn("datetime.truncate", "year", d, map_({"day": 5})).alias("truncYear"),
            fn("datetime.truncate", "month", d).alias("truncMonth"),
            fn("datetime.truncate", "day", d, map_({"millisecond": 2})).alias("truncDay"),
            fn("datetime.truncate", "hour", d).alias("truncHour"),
            fn("datetime.truncate", "second", d).alias("truncSecond"),
        )
        .build()
    )


def local_datetime_now() -> Statement:
    """Return the current local datetime."""
    return returning(fn("localdatetime").alias("now")).build()


def local_datetime_now_in_los_angeles() -> Statement:
    """Return the current local datetime in a named time zone."""
    return returning(fn("localdatetime", map_({"timezone": "America/Los Angeles"})).alias("now")).build()


def local_datetime_from_calendar() -> Statement:
    """Build a local datetime from calendar fields and fractions."""
    return returning(
        fn(
            "localdatetime",
            map_(
                {
                    "year": 1984,
                    "month": 10,
                    "day": 11,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "millisecond": 123,
                    "microsecond": 456,
                    "nanosecond": 789,
                }
            ),
        ).alias("theDate")
    ).build()


def local_datetime_from_week() -> Statement:
    """Build a local datetime from week-date fields and a fraction."""
    return returning(
        fn(
            "localdatetime",
            map_(
                {
                    "year": 1984,
                    "week": 10,
                    "dayOfWeek": 3,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "millisecond": 645,
                }
            ),
        ).alias("theDate")
    ).build()


def local_datetime_from_quarter() -> Statement:
    """Build a local datetime from quarter-date fields and a fraction."""
    return returning(
        fn(
            "localdatetime",
            map_(
                {
                    "year": 1984,
                    "quarter": 3,
                    "dayOfQuarter": 45,
                    "hour": 12,
                    "minute": 31,
                    "second": 14,
                    "nanosecond": 645876123,
                }
            ),
        ).alias("theDate")
    ).build()


def local_datetime_from_ordinal() -> Statement:
    """Build a local datetime from an ordinal day and a fraction."""
    return returning(
        fn(
            "localdatetime",
            map_({"year": 1984, "ordinalDay": 202, "hour": 12, "minute": 31, "second": 14, "microsecond": 645876}),
        ).alias("theDate")
    ).build()


def local_datetime_from_strings() -> Statement:
    """Build local datetimes from strings in the supported calendar, week, ordinal and format forms."""
    values = list_(
        fn("localdatetime", "2015-07-21T21:40:32.142"),
        fn("localdatetime", "2015-W30-2T214032.142"),
        fn("localdatetime", "2015-202T21:40:32"),
        fn("localdatetime", "2015202T21"),
        fn("localdatetime", "Tuesday, November 18, AD 1986", "EEEE, MMMM d, G uuuu"),
    )
    return unwind(values, name("theDate")).returning(name("theDate")).build()


def local_datetime_from_date() -> Statement:
    """Build local datetimes from a date and the time fields supplied alongside it."""
    dd = name("dd")
    return (
        with_(fn("date", map_({"year": 1984, "month": 10, "day": 11})).alias("dd"))
        .returning(
            fn("localdatetime", map_({"date": dd, "hour": 10, "minute": 10, "second": 10})).alias("dateHHMMSS"),
            fn(
                "localdatetime",
                map_({"date": dd, "day": 28, "hour": 10, "minute": 10, "second": 10}),
            ).alias("dateDDHHMMSS"),
        )
        .build()
    )


def local_datetime_from_date_and_time() -> Statement:
    """Build local datetimes from a date and a zoned time value."""
    tt = name("tt")
    return (
        with_(
            fn(
                "time", map_({"hour": 12, "minute": 31, "second": 14, "microsecond": 645876, "timezone": "+01:00"})
            ).alias("tt")
        )
        .returning(
            fn("localdatetime", map_({"year": 1984, "month": 10, "day": 11, "time": tt})).alias("YYYYMMDDTime"),
            fn(
                "localdatetime",
                map_({"year": 1984, "month": 10, "day": 11, "time": tt, "second": 42}),
            ).alias("YYYYMMDDTimeSS"),
        )
        .build()
    )


def local_datetime_from_date_and_local_time() -> Statement:
    """Build local datetimes from a date and a local time value."""
    dd = name("dd")
    tt = name("tt")
    return (
        with_(
            fn("date", map_({"year": 1984, "month": 10, "day": 11})).alias("dd"),
            fn(
                "time", map_({"hour": 12, "minute": 31, "second": 14, "microsecond": 645876, "timezone": "+01:00"})
            ).alias("tt"),
        )
        .returning(
            fn("localdatetime", map_({"date": dd, "time": tt})).alias("dateTime"),
            fn("localdatetime", map_({"date": dd, "time": tt, "day": 28, "second": 42})).alias("dateTimeDDSS"),
        )
        .build()
    )


def local_datetime_from_datetime() -> Statement:
    """Build local datetimes from another datetime, replacing selected fields."""
    dd = name("dd")
    return (
        with_(
            fn(
                "datetime",
                map_({"year": 1984, "month": 10, "day": 11, "hour": 12, "timezone": "+01:00"}),
            ).alias("dd")
        )
        .returning(
            fn("localdatetime", map_({"datetime": dd})).alias("dateTime"),
            fn("localdatetime", map_({"datetime": dd, "day": 28, "second": 42})).alias("dateTimeDDSS"),
        )
        .build()
    )


def local_datetime_from_string() -> Statement:
    """Build a local datetime from a string with the local_datetime function."""
    return returning(fn("local_datetime", "2015-07-21T21:40:32.142").alias("theDateTime")).build()


def local_datetime_realtime() -> Statement:
    """Return the local datetime at the start of the statement."""
    return returning(fn("localdatetime.realtime").alias("now")).build()


def local_datetime_realtime_zone() -> Statement:
    """Return the local datetime at the start of the statement in a named time zone."""
    return returning(fn("localdatetime.realtime", "America/Los Angeles").alias("nowInLA")).build()


def local_datetime_statement() -> Statement:
    """Return the local datetime at the start of the statement."""
    return returning(fn("localdatetime.statement").alias("now")).build()


def local_datetime_transaction() -> Statement:
    """Return the local datetime at the start of the transaction."""
    return returning(fn("localdatetime.transaction").alias("now")).build()


def local_datetime_truncate() -> Statement:
    """Truncate a local datetime to each supported unit."""
    d = name("d")
    moment = fn(
        "localdatetime",
        map_(
            {
                "year": 2017,
                "month": 11,
                "day": 11,
                "hour": 12,
                "minute": 31,
                "second": 14,
                "nanosecond": 645876123,
            }
        ),
    )
    return (
        with_(moment.alias("d"))
        .returning(
            fn("localdatetime.truncate", "millennium", d).alias("truncMillenium"),
            fn("localdatetime.truncate", "year", d, map_({"day": 2})).alias("truncYear"),
            fn("localdatetime.truncate", "month", d).alias("truncMonth"),
            fn("localdatetime.truncate", "day", d).alias("truncDay"),
            fn("localdatetime.truncate", "hour", d, map_({"nanosecond": 2})).alias("truncHour"),
            fn("localdatetime.truncate", "second", d).alias("truncSecond"),
        )
        .build()
    )


def local_time_now() -> Statement:
    """Return the current local time."""
    return returning(fn("localtime").alias("now")).build()


def local_time_now_in_los_angeles() -> Statement:
    """Return the current local time in a named time zone."""
    return returning(fn("localtime", map_({"timezone": "America/Los Angeles"})).alias("nowInLA")).build()


def local_time_from_fields() -> Statement:
    """Build local times from time fields and fractions."""
    values = list_(
        fn(
            "localtime",
            map_({"hour": 12, "minute": 31, "second": 14, "nanosecond": 789, "millisecond": 123, "microsecond": 456}),
        ),
        fn("localtime", map_({"hour": 12, "minute": 31, "second": 14})),
        fn("localtime", map_({"hour": 12})),
    )
    return unwind(values, name("theTime")).returning(name("theTime")).build()


def local_time_from_strings() -> Statement:
    """Build local times from strings and a format string."""
    values = list_(
        fn("localtime", "21:40:32.142"),
        fn("localtime", "214032.142"),
        fn("localtime", "21:40"),
        fn("localtime", "21"),
        fn("localtime", "6:04", "k:mm"),
    )
    return unwind(values, name("theTime")).returning(name("theTime")).build()


def local_time_from_time() -> Statement:
    """Build local times from a zoned time value, replacing the second."""
    tt = name("tt")
    return (
        with_(
            fn(
                "time", map_({"hour": 12, "minute": 31, "second": 14, "microsecond": 645876, "timezone": "+01:00"})
            ).alias("tt")
        )
        .returning(
            fn("localtime", map_({"time": tt})).alias("timeOnly"),
            fn("localtime", map_({"time": tt, "second": 42})).alias("timeSS"),
        )
        .build()
    )


def local_time_from_string() -> Statement:
    """Build a local time from a string with the local_time function."""
    return returning(fn("local_time", "21:40:32.142").alias("theTime")).build()


def local_time_realtime() -> Statement:
    """Return the local time at the start of the statement."""
    return returning(fn("localtime.realtime").alias("now")).build()


def local_time_statement() -> Statement:
    """Return the local time at the start of the statement."""
    return returning(fn("localtime.statement").alias("now")).build()


def local_time_statement_zone() -> Statement:
    """Return the local time at the start of the statement in a named time zone."""
    return returning(fn("localtime.statement", "America/Los Angeles").alias("nowInLA")).build()


def local_time_transaction() -> Statement:
    """Return the local time at the start of the transaction."""
    return returning(fn("localtime.transaction").alias("now")).build()


def local_time_truncate() -> Statement:
    """Truncate a zoned time to each supported unit."""
    t = name("t")
    moment = fn("time", map_({"hour": 12, "minute": 31, "second": 14, "nanosecond": 645876123, "timezone": "-01:00"}))
    return (
        with_(moment.alias("t"))
        .returning(
            fn("localtime.truncate", "day", t).alias("truncDay"),
            fn("localtime.truncate", "hour", t).alias("truncHour"),
            fn("localtime.truncate", "minute", t, map_({"millisecond": 2})).alias("truncMinute"),
            fn("localtime.truncate", "second", t).alias("truncSecond"),
            fn("localtime.truncate", "millisecond", t).alias("truncMillisecond"),
            fn("localtime.truncate", "microsecond", t).alias("truncMicrosecond"),
        )
        .build()
    )


def current_time() -> Statement:
    """Return the current time."""
    return returning(fn("time").alias("currentTime")).build()


def current_time_in_los_angeles() -> Statement:
    """Return the current time in a named time zone."""
    return returning(fn("time", map_({"timezone": "America/Los Angeles"})).alias("currentTimeInLA")).build()


def time_from_fields() -> Statement:
    """Build times from time fields, fractions and an optional time zone."""
    values = list_(
        fn(
            "time",
            map_({"hour": 12, "minute": 31, "second": 14, "millisecond": 123, "microsecond": 456, "nanosecond": 789}),
        ),
        fn("time", map_({"hour": 12, "minute": 31, "second": 14, "nanosecond": 645876123})),
        fn("time", map_({"hour": 12, "minute": 31, "second": 14, "microsecond": 645876, "timezone": "+01:00"})),
        fn("time", map_({"hour": 12, "minute": 31, "timezone": "+01:00"})),
        fn("time", map_({"hour": 12, "timezone": "+01:00"})),
    )
    return unwind(values, name("theTime")).returning(name("theTime")).build()


def time_from_strings() -> Statement:
    """Build times from strings with and without a time zone or format string."""
    values = list_(
        fn("time", "21:40:32.142+0100"),
        fn("time", "214032.142Z"),
        fn("time", "21:40:32+01:00"),
        fn("time", "214032-0100"),
        fn("time", "21:40-01:30"),
        fn("time", "2140-00:00"),
        fn("time", "2140-02"),
        fn("time", "22+18:00"),
        fn("time", "6:04", "k:mm"),
    )
    return unwind(values, name("theTime")).returning(name("theTime")).build()


def time_from_local_time() -> Statement:
    """Build times from a local time value, adding a time zone or replacing the second."""
    tt = name("tt")
    return (
        with_(fn("localtime", map_({"hour": 12, "minute": 31, "second": 14, "microsecond": 645876})).alias("tt"))
        .returning(
            fn("time", map_({"time": tt})).alias("timeOnly"),
            fn("time", map_({"time": tt, "timezone": "+05:00"})).alias("timeTimezone"),
            fn("time", map_({"time": tt, "second": 42})).alias("timeSS"),
            fn("time", map_({"time": tt, "second": 42, "timezone": "+05:00"})).alias("timeSSTimezone"),
        )
        .build()
    )


def zoned_time_from_string() -> Statement:
    """Build a zoned time from a string."""
    return returning(fn("zoned_time", "21:40:32.142+01:00").alias("theTime")).build()


def time_realtime() -> Statement:
    """Return the time at the start of the statement."""
    return returning(fn("time.realtime").alias("currentTime")).build()


def time_statement() -> Statement:
    """Return the time at the start of the statement."""
    return returning(fn("time.statement").alias("currentTime")).build()


def time_statement_zone() -> Statement:
    """Return the time at the start of the statement in a named time zone."""
    return returning(fn("time.statement", "America/Los Angeles").alias("currentTimeInLA")).build()


def time_transaction() -> Statement:
    """Return the time at the start of the transaction."""
    return returning(fn("time.transaction").alias("currentTime")).build()


def time_truncate() -> Statement:
    """Truncate a zoned time to each supported unit."""
    t = name("t")
    moment = fn("time", map_({"hour": 12, "minute": 31, "second": 14, "nanosecond": 645876123, "timezone": "-01:00"}))
    return (
        with_(moment.alias("t"))
        .returning(
            fn("time.truncate", "day", t).alias("truncDay"),
            fn("time.truncate", "hour", t).alias("truncHour"),
            fn("time.truncate", "minute", t).alias("truncMinute"),
            fn("time.truncate", "second", t).alias("truncSecond"),
            fn("time.truncate", "millisecond", t, map_({"nanosecond": 2})).alias("truncMillisecond"),
            fn("time.truncate", "microsecond", t).alias("truncMicrosecond"),
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/temporal/index#current_date": current_date,
    "functions/temporal/index#current_date_in_los_angeles": current_date_in_los_angeles,
    "functions/temporal/index#date_from_calendar_date": date_from_calendar_date,
    "functions/temporal/index#date_from_week_date": date_from_week_date,
    "functions/temporal/index#date_from_quarter_date": date_from_quarter_date,
    "functions/temporal/index#date_from_ordinal_date": date_from_ordinal_date,
    "functions/temporal/index#date_from_other_temporal": date_from_other_temporal,
    "functions/temporal/index#date_from_string": date_from_string,
    "functions/temporal/index#date_realtime": date_realtime,
    "functions/temporal/index#date_realtime_zone": date_realtime_zone,
    "functions/temporal/index#date_statement": date_statement,
    "functions/temporal/index#date_transaction": date_transaction,
    "functions/temporal/index#date_truncate": date_truncate,
    "functions/temporal/index#current_datetime": current_datetime,
    "functions/temporal/index#current_datetime_in_los_angeles": current_datetime_in_los_angeles,
    "functions/temporal/index#datetime_from_calendar": datetime_from_calendar,
    "functions/temporal/index#datetime_from_week": datetime_from_week,
    "functions/temporal/index#datetime_from_quarter": datetime_from_quarter,
    "functions/temporal/index#datetime_from_ordinal": datetime_from_ordinal,
    "functions/temporal/index#datetime_from_string": datetime_from_string,
    "functions/temporal/index#datetime_from_date": datetime_from_date,
    "functions/temporal/index#datetime_from_date_and_time": datetime_from_date_and_time,
    "functions/temporal/index#datetime_from_date_and_local_time": datetime_from_date_and_local_time,
    "functions/temporal/index#datetime_from_datetime": datetime_from_datetime,
    "functions/temporal/index#datetime_from_epoch_seconds": datetime_from_epoch_seconds,
    "functions/temporal/index#datetime_from_epoch_millis": datetime_from_epoch_millis,
    "functions/temporal/index#zoned_datetime_from_string": zoned_datetime_from_string,
    "functions/temporal/index#datetime_from_epoch": datetime_from_epoch,
    "functions/temporal/index#datetime_from_epoch_millis_function": datetime_from_epoch_millis_function,
    "functions/temporal/index#datetime_realtime": datetime_realtime,
    "functions/temporal/index#datetime_statement": datetime_statement,
    "functions/temporal/index#datetime_transaction": datetime_transaction,
    "functions/temporal/index#datetime_transaction_in_los_angeles": datetime_transaction_in_los_angeles,
    "functions/temporal/index#datetime_truncate": datetime_truncate,
    "functions/temporal/index#local_datetime_now": local_datetime_now,
    "functions/temporal/index#local_datetime_now_in_los_angeles": local_datetime_now_in_los_angeles,
    "functions/temporal/index#local_datetime_from_calendar": local_datetime_from_calendar,
    "functions/temporal/index#local_datetime_from_week": local_datetime_from_week,
    "functions/temporal/index#local_datetime_from_quarter": local_datetime_from_quarter,
    "functions/temporal/index#local_datetime_from_ordinal": local_datetime_from_ordinal,
    "functions/temporal/index#local_datetime_from_strings": local_datetime_from_strings,
    "functions/temporal/index#local_datetime_from_date": local_datetime_from_date,
    "functions/temporal/index#local_datetime_from_date_and_time": local_datetime_from_date_and_time,
    "functions/temporal/index#local_datetime_from_date_and_local_time": local_datetime_from_date_and_local_time,
    "functions/temporal/index#local_datetime_from_datetime": local_datetime_from_datetime,
    "functions/temporal/index#local_datetime_from_string": local_datetime_from_string,
    "functions/temporal/index#local_datetime_realtime": local_datetime_realtime,
    "functions/temporal/index#local_datetime_realtime_zone": local_datetime_realtime_zone,
    "functions/temporal/index#local_datetime_statement": local_datetime_statement,
    "functions/temporal/index#local_datetime_transaction": local_datetime_transaction,
    "functions/temporal/index#local_datetime_truncate": local_datetime_truncate,
    "functions/temporal/index#local_time_now": local_time_now,
    "functions/temporal/index#local_time_now_in_los_angeles": local_time_now_in_los_angeles,
    "functions/temporal/index#local_time_from_fields": local_time_from_fields,
    "functions/temporal/index#local_time_from_strings": local_time_from_strings,
    "functions/temporal/index#local_time_from_time": local_time_from_time,
    "functions/temporal/index#local_time_from_string": local_time_from_string,
    "functions/temporal/index#local_time_realtime": local_time_realtime,
    "functions/temporal/index#local_time_statement": local_time_statement,
    "functions/temporal/index#local_time_statement_zone": local_time_statement_zone,
    "functions/temporal/index#local_time_transaction": local_time_transaction,
    "functions/temporal/index#local_time_truncate": local_time_truncate,
    "functions/temporal/index#current_time": current_time,
    "functions/temporal/index#current_time_in_los_angeles": current_time_in_los_angeles,
    "functions/temporal/index#time_from_fields": time_from_fields,
    "functions/temporal/index#time_from_strings": time_from_strings,
    "functions/temporal/index#time_from_local_time": time_from_local_time,
    "functions/temporal/index#zoned_time_from_string": zoned_time_from_string,
    "functions/temporal/index#time_realtime": time_realtime,
    "functions/temporal/index#time_statement": time_statement,
    "functions/temporal/index#time_statement_zone": time_statement_zone,
    "functions/temporal/index#time_transaction": time_transaction,
    "functions/temporal/index#time_truncate": time_truncate,
}
