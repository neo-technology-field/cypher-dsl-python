"""Public-DSL transcriptions for the temporal value statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/values-and-types/temporal.json``; these transcriptions do not restate it. The
page repeats a handful of statement shapes, so the shared shapes live in private helpers and
the public API names the value each example constructs.
"""

from collections.abc import Callable

from cypher_dsl import (
    Builder,
    Expression,
    ExpressionInput,
    Statement,
    assign,
    case,
    case_when,
    create,
    fn,
    list_,
    lit,
    name,
    node,
    returning,
    with_,
)


def _created_temporal(property_name: str, value: ExpressionInput) -> Builder:
    """Create the label node, set one temporal property, and report its value type under the property name."""
    labelled = node("Label", name="n")
    projected = labelled[property_name]
    return (
        create(labelled)
        .set_(assign(projected, value))
        .returning(projected.alias(property_name), fn("valueType", projected).alias("temporalValueType"))
    )


def _temporal_components(variable: str, value: Expression, *components: str) -> Builder:
    """Bind one temporal value to a variable and return the named components."""
    bound = name(variable)
    return with_(value.alias(variable)).returning(*(bound[component] for component in components))


def _truncated(function_name: str, unit: str, alias: str, *arguments: ExpressionInput) -> Builder:
    """Return one temporal value truncated to a unit, with any field overrides."""
    return returning(fn(function_name, unit, *arguments).alias(alias))


def _duration_of(text: str) -> Builder:
    """Return one duration parsed from its ISO 8601 text."""
    return returning(fn("duration", text).alias("theDuration"))


def create_date_from_string() -> Statement:
    """Create a date from an ISO 8601 string."""
    return _created_temporal("date", fn("date", "2025-02-18")).build()


def create_date_from_map() -> Statement:
    """Create a date from a calendar map."""
    return _created_temporal("date", fn("date", lit({"year": 2025, "month": 2, "day": 18}))).build()


def return_date_from_week_string() -> Statement:
    """Return the date of a week date with an ordinal day."""
    return returning(fn("date", "+2015-W13-4").alias("theDate")).build()


def date_components() -> Statement:
    """Return every calendar component of a date."""
    return _temporal_components(
        "d",
        fn("date", lit({"year": 1984, "month": 10, "day": 11})),
        "year",
        "quarter",
        "month",
        "week",
        "weekYear",
        "day",
        "ordinalDay",
        "dayOfWeek",
        "dayOfQuarter",
    ).build()


def create_local_time_from_string() -> Statement:
    """Create a local time from a string."""
    return _created_temporal("localTime", fn("localtime", "12:34:56.789")).build()


def create_local_time_from_map() -> Statement:
    """Create a local time from a time map."""
    return _created_temporal(
        "localTime", fn("localtime", lit({"hour": 12, "minute": 34, "second": 56, "millisecond": 789}))
    ).build()


def local_time_components() -> Statement:
    """Return the time components of a local time."""
    return _temporal_components(
        "t",
        fn("localtime", lit({"hour": 12, "minute": 34, "second": 56, "millisecond": 789})),
        "hour",
        "minute",
        "second",
        "millisecond",
    ).build()


def create_time_from_string() -> Statement:
    """Create a zoned time from a string with an offset."""
    return _created_temporal("zonedTime", fn("time", "12:34:56.789+02:00")).build()


def create_time_from_map() -> Statement:
    """Create a zoned time from a time map with a named time zone."""
    return _created_temporal(
        "zonedTime",
        fn(
            "time",
            lit({"hour": 12, "minute": 34, "second": 56, "millisecond": 789, "timezone": "Europe/Stockholm"}),
        ),
    ).build()


def time_components() -> Statement:
    """Return the time components and offset of a zoned time."""
    return _temporal_components(
        "t",
        fn("time", "12:34:56.789+02:00"),
        "hour",
        "minute",
        "second",
        "millisecond",
        "offset",
    ).build()


def create_local_datetime_from_map() -> Statement:
    """Create a local datetime from a calendar map with a fraction."""
    return _created_temporal(
        "localDateTime",
        fn(
            "localdatetime",
            lit(
                {
                    "year": 2025,
                    "month": 2,
                    "day": 18,
                    "hour": 12,
                    "minute": 34,
                    "second": 56,
                    "millisecond": 789,
                }
            ),
        ),
    ).build()


def return_local_datetime_from_ordinal_string() -> Statement:
    """Return the local datetime of an ordinal date and time string."""
    return returning(fn("localdatetime", "2015185T19:32:24").alias("theLocalDateTime")).build()


def local_datetime_components() -> Statement:
    """Return the date and time components of a local datetime."""
    return _temporal_components(
        "t",
        fn(
            "localdatetime",
            lit(
                {
                    "year": 2025,
                    "month": 2,
                    "day": 19,
                    "hour": 12,
                    "minute": 34,
                    "second": 56,
                    "millisecond": 789,
                }
            ),
        ),
        "year",
        "month",
        "day",
        "hour",
        "minute",
        "second",
        "millisecond",
    ).build()


def create_datetime_from_string() -> Statement:
    """Create a zoned datetime from a string with an offset."""
    return _created_temporal("zonedDateTime", fn("datetime", "2025-02-18T12:34:56.789+02:00")).build()


def create_datetime_from_map() -> Statement:
    """Create a zoned datetime from a calendar map with a named time zone, without an alias."""
    labelled = node("Label", name="n")
    projected = labelled["zonedDateTime"]
    moment = fn(
        "datetime",
        lit(
            {
                "year": 2025,
                "month": 2,
                "day": 18,
                "hour": 12,
                "minute": 34,
                "second": 56,
                "millisecond": 789,
                "timezone": "Europe/Stockholm",
            }
        ),
    )
    return (
        create(labelled)
        .set_(assign(projected, moment))
        .returning(projected, fn("valueType", projected).alias("temporalValueType"))
        .build()
    )


def create_datetime_from_time_zone() -> Statement:
    """Create the current zoned datetime in a named time zone."""
    return _created_temporal("zonedDateTime", fn("datetime", lit({"timezone": "Europe/Stockholm"}))).build()


def return_datetime_from_string() -> Statement:
    """Return the datetime of a string with a compact offset."""
    return returning(fn("datetime", "2015-06-24T12:50:35.556+0100").alias("theDateTime")).build()


def _datetime_with_nanoseconds() -> Expression:
    """Return the datetime map the component examples share."""
    return fn(
        "datetime",
        lit(
            {
                "year": 1984,
                "month": 11,
                "day": 11,
                "hour": 12,
                "minute": 31,
                "second": 14,
                "nanosecond": 645876123,
                "timezone": "Europe/Stockholm",
            }
        ),
    )


def datetime_date_components() -> Statement:
    """Return every calendar component of a datetime."""
    return _temporal_components(
        "d",
        _datetime_with_nanoseconds(),
        "year",
        "quarter",
        "month",
        "week",
        "weekYear",
        "day",
        "ordinalDay",
        "dayOfWeek",
        "dayOfQuarter",
    ).build()


def datetime_time_components() -> Statement:
    """Return every time component of a datetime, down to the nanosecond."""
    return _temporal_components(
        "d",
        _datetime_with_nanoseconds(),
        "hour",
        "minute",
        "second",
        "millisecond",
        "microsecond",
        "nanosecond",
    ).build()


def datetime_zone_components() -> Statement:
    """Return the time zone and epoch components of a datetime."""
    return _temporal_components(
        "d",
        _datetime_with_nanoseconds(),
        "timezone",
        "offset",
        "offsetMinutes",
        "epochSeconds",
        "epochMillis",
    ).build()


def truncate_date_to_year() -> Statement:
    """Truncate the current date to the first day of its year."""
    return _truncated("date.truncate", "year", "firstDay").build()


def truncate_date_to_week() -> Statement:
    """Truncate a date to the Thursday of its week."""
    return _truncated("date.truncate", "week", "thursday", fn("date", "2019-10-01"), lit({"dayOfWeek": 4})).build()


def truncate_local_time_to_minute() -> Statement:
    """Truncate a local time to the minute."""
    return _truncated("localtime.truncate", "minute", "truncatedMinute", fn("localtime", "12:34:56.789")).build()


def truncate_local_time_to_second() -> Statement:
    """Truncate the current local time to the second."""
    return _truncated("localtime.truncate", "second", "currentSecond").build()


def truncate_time_to_minute() -> Statement:
    """Truncate a zoned time to the minute."""
    return _truncated("time.truncate", "minute", "truncatedMinute", fn("time", "12:34:56.789+02:00")).build()


def truncate_current_time_to_minute() -> Statement:
    """Truncate the current zoned time to the minute."""
    return _truncated("time.truncate", "minute", "currentTime", fn("time")).build()


def truncate_local_datetime_to_hour() -> Statement:
    """Truncate a local datetime to the hour."""
    return _truncated(
        "localdatetime.truncate", "hour", "truncatedHour", fn("localdatetime", "2025-02-18T12:34:56.789")
    ).build()


def truncate_local_datetime_to_month() -> Statement:
    """Truncate the current local datetime to the month."""
    return _truncated("localdatetime.truncate", "month", "truncatedMonth").build()


def truncate_datetime_to_minute() -> Statement:
    """Truncate a zoned datetime to the minute."""
    return _truncated(
        "datetime.truncate", "minute", "truncatedZonedDateTime", fn("datetime", "2025-02-18T12:34:56.789+02:00")
    ).build()


def truncate_datetime_to_week() -> Statement:
    """Truncate the current datetime to the Wednesday of its week."""
    return _truncated("datetime.truncate", "week", "startOfWednesday", fn("datetime"), lit({"dayOfWeek": 3})).build()


def duration_from_day_time_string() -> Statement:
    """Return a duration parsed from a day and time string."""
    return _duration_of("P14DT16H12M").build()


def duration_from_month_day_string() -> Statement:
    """Return a duration parsed from a month and day string with a fraction."""
    return _duration_of("P5M1.5D").build()


def duration_from_minutes_string() -> Statement:
    """Return a duration parsed from a fractional minute string."""
    return _duration_of("PT0.75M").build()


def duration_from_week_string() -> Statement:
    """Return a duration parsed from a fractional week string."""
    return _duration_of("P2.5W").build()


def duration_year_components() -> Statement:
    """Return the year and month components of a duration."""
    return _temporal_components(
        "d",
        fn("duration", lit({"years": 1, "months": 5, "days": 111, "minutes": 42})),
        "years",
        "quarters",
        "quartersOfYear",
        "months",
        "monthsOfYear",
        "monthsOfQuarter",
    ).build()


def duration_day_components() -> Statement:
    """Return the week and day components of a duration."""
    return _temporal_components(
        "d",
        fn("duration", lit({"months": 5, "days": 25, "hours": 1})),
        "weeks",
        "days",
        "daysOfWeek",
    ).build()


def duration_time_components() -> Statement:
    """Return the hour and sub-second components of a duration."""
    return _temporal_components(
        "d",
        fn(
            "duration",
            lit(
                {
                    "years": 1,
                    "months": 1,
                    "days": 1,
                    "hours": 1,
                    "minutes": 1,
                    "seconds": 1,
                    "nanoseconds": 111111111,
                }
            ),
        ),
        "hours",
        "minutes",
        "seconds",
        "milliseconds",
        "microseconds",
        "nanoseconds",
    ).build()


def duration_sub_second_components() -> Statement:
    """Return the within-unit components of a duration."""
    return _temporal_components(
        "d",
        fn(
            "duration",
            lit(
                {
                    "years": 1,
                    "months": 1,
                    "days": 1,
                    "hours": 1,
                    "minutes": 1,
                    "seconds": 1,
                    "nanoseconds": 111111111,
                }
            ),
        ),
        "minutesOfHour",
        "secondsOfMinute",
        "millisecondsOfSecond",
        "microsecondsOfSecond",
        "nanosecondsOfSecond",
    ).build()


def duration_from_map() -> Statement:
    """Return a duration built from a day and hour map."""
    return _duration_of(lit({"days": 1, "hours": 12})).build()


def duration_between_dates() -> Statement:
    """Return the duration between two dates."""
    return returning(
        fn("duration.between", fn("date", "1984-10-11"), fn("date", "2015-06-24")).alias("theDuration")
    ).build()


def duration_in_days() -> Statement:
    """Return the whole-day duration between two dates."""
    return returning(
        fn("duration.inDays", fn("date", "2014-10-11"), fn("date", "2015-08-06")).alias("theDuration")
    ).build()


def date_last_day_of_month() -> Statement:
    """Return the last day of the month two months from now."""
    return returning(
        (fn("date.truncate", "month", fn("date") + fn("duration", "P2M")) - fn("duration", "P1D")).alias("lastDay")
    ).build()


def add_duration_to_time() -> Statement:
    """Add a day and twelve hours to a zoned time."""
    return returning((fn("time", "13:42:19") + fn("duration", lit({"days": 1, "hours": 12}))).alias("theTime")).build()


def add_durations() -> Statement:
    """Add two durations."""
    return returning(
        (fn("duration", lit({"days": 2, "hours": 7})) + fn("duration", lit({"months": 1, "hours": 18}))).alias(
            "theDuration"
        )
    ).build()


def multiply_duration() -> Statement:
    """Scale a duration by fourteen."""
    return returning((fn("duration", lit({"hours": 5, "minutes": 21})) * 14).alias("theDuration")).build()


def divide_duration() -> Statement:
    """Divide a duration by two."""
    return returning((fn("duration", lit({"hours": 3, "minutes": 16})) / 2).alias("theDuration")).build()


def datetimes_less_than_one_day_apart() -> Statement:
    """Test whether two datetimes are less than one day apart."""
    earlier = name("date1")
    later = name("date2")
    day = fn("duration", "P1D")
    apart = case(
        case_when(earlier < later, earlier + day > later),
        else_=later + day > earlier,
    )
    return (
        with_(
            fn("datetime", "2015-07-21T21:40:32.142+0100").alias("date1"),
            fn("datetime", "2015-07-21T17:12:56.333+0100").alias("date2"),
        )
        .returning(apart.alias("lessThanOneDayApart"))
        .build()
    )


def month_name() -> Statement:
    """Return the name of the current month by indexing a list."""
    months = list_(
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    )
    return returning(months[fn("date")["month"] - 1].alias("month")).build()


def format_datetime() -> Statement:
    """Format one datetime for a US and a European date pattern."""
    return (
        with_(fn("datetime", "1986-11-18T6:04:45.123456789+01:00[Europe/Berlin]").alias("dt"))
        .returning(
            fn("format", name("dt"), "MM/dd/yyyy").alias("US"),
            fn("format", name("dt"), "dd/MM/yyyy").alias("EU"),
        )
        .build()
    )


def format_duration() -> Statement:
    """Format a duration with a pattern naming each component."""
    return (
        with_(
            fn(
                "duration",
                lit(
                    {
                        "years": 1,
                        "months": 4,
                        "weeks": 3,
                        "days": 4,
                        "hours": 5,
                        "minutes": 6,
                        "seconds": 7,
                        "milliseconds": 8,
                        "microseconds": 9,
                        "nanoseconds": 10,
                    }
                ),
            ).alias("d")
        )
        .returning(
            fn(
                "format",
                name("d"),
                "y 'years' q 'quarters' M 'months' w 'weeks' d 'days' h 'hours' m 'minutes' s 'seconds' N 'nanos'",
            ).alias("x")
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "values-and-types/temporal#create_date_from_string": create_date_from_string,
    "values-and-types/temporal#create_date_from_map": create_date_from_map,
    "values-and-types/temporal#return_date_from_week_string": return_date_from_week_string,
    "values-and-types/temporal#date_components": date_components,
    "values-and-types/temporal#create_local_time_from_string": create_local_time_from_string,
    "values-and-types/temporal#create_local_time_from_map": create_local_time_from_map,
    "values-and-types/temporal#local_time_components": local_time_components,
    "values-and-types/temporal#create_time_from_string": create_time_from_string,
    "values-and-types/temporal#create_time_from_map": create_time_from_map,
    "values-and-types/temporal#time_components": time_components,
    "values-and-types/temporal#create_local_datetime_from_map": create_local_datetime_from_map,
    "values-and-types/temporal#return_local_datetime_from_ordinal_string": return_local_datetime_from_ordinal_string,
    "values-and-types/temporal#local_datetime_components": local_datetime_components,
    "values-and-types/temporal#create_datetime_from_string": create_datetime_from_string,
    "values-and-types/temporal#create_datetime_from_map": create_datetime_from_map,
    "values-and-types/temporal#create_datetime_from_time_zone": create_datetime_from_time_zone,
    "values-and-types/temporal#return_datetime_from_string": return_datetime_from_string,
    "values-and-types/temporal#datetime_date_components": datetime_date_components,
    "values-and-types/temporal#datetime_time_components": datetime_time_components,
    "values-and-types/temporal#datetime_zone_components": datetime_zone_components,
    "values-and-types/temporal#truncate_date_to_year": truncate_date_to_year,
    "values-and-types/temporal#truncate_date_to_week": truncate_date_to_week,
    "values-and-types/temporal#truncate_local_time_to_minute": truncate_local_time_to_minute,
    "values-and-types/temporal#truncate_local_time_to_second": truncate_local_time_to_second,
    "values-and-types/temporal#truncate_time_to_minute": truncate_time_to_minute,
    "values-and-types/temporal#truncate_current_time_to_minute": truncate_current_time_to_minute,
    "values-and-types/temporal#truncate_local_datetime_to_hour": truncate_local_datetime_to_hour,
    "values-and-types/temporal#truncate_local_datetime_to_month": truncate_local_datetime_to_month,
    "values-and-types/temporal#truncate_datetime_to_minute": truncate_datetime_to_minute,
    "values-and-types/temporal#truncate_datetime_to_week": truncate_datetime_to_week,
    "values-and-types/temporal#duration_from_day_time_string": duration_from_day_time_string,
    "values-and-types/temporal#duration_from_month_day_string": duration_from_month_day_string,
    "values-and-types/temporal#duration_from_minutes_string": duration_from_minutes_string,
    "values-and-types/temporal#duration_from_week_string": duration_from_week_string,
    "values-and-types/temporal#duration_year_components": duration_year_components,
    "values-and-types/temporal#duration_day_components": duration_day_components,
    "values-and-types/temporal#duration_time_components": duration_time_components,
    "values-and-types/temporal#duration_sub_second_components": duration_sub_second_components,
    "values-and-types/temporal#duration_from_map": duration_from_map,
    "values-and-types/temporal#duration_between_dates": duration_between_dates,
    "values-and-types/temporal#duration_in_days": duration_in_days,
    "values-and-types/temporal#date_last_day_of_month": date_last_day_of_month,
    "values-and-types/temporal#add_duration_to_time": add_duration_to_time,
    "values-and-types/temporal#add_durations": add_durations,
    "values-and-types/temporal#multiply_duration": multiply_duration,
    "values-and-types/temporal#divide_duration": divide_duration,
    "values-and-types/temporal#datetimes_less_than_one_day_apart": datetimes_less_than_one_day_apart,
    "values-and-types/temporal#month_name": month_name,
    "values-and-types/temporal#format_datetime": format_datetime,
    "values-and-types/temporal#format_duration": format_duration,
}
