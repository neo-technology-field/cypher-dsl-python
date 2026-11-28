"""Public-DSL transcriptions for the string function page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/string.json``; these transcriptions do not restate it. An operand the
library does not model, such as the normalization form or the character set of ``trim``, is passed
through ``raw`` while the call itself stays a ``fn`` invocation.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    fn,
    lit,
    raw,
    returning,
)


def btrim_whitespace_and_characters() -> Statement:
    """Remove leading and trailing spaces, or every leading and trailing character of a set."""
    return returning(fn("btrim", "   hello    "), fn("btrim", "xxyyhelloxyxy", "xy")).build()


def left_of_string() -> Statement:
    """Return the leftmost characters of a string."""
    return returning(fn("left", "hello", 3)).build()


def lower_string() -> Statement:
    """Return a string in lower case."""
    return returning(fn("lower", "HELLO")).build()


def ltrim_whitespace_and_characters() -> Statement:
    """Remove leading spaces, or every leading character of a set."""
    return returning(fn("ltrim", "   hello"), fn("ltrim", "xxyyhelloxyxy", "xy")).build()


def normalize_unicode_escape() -> Statement:
    """Compare a normalised string with a precomposed character."""
    return returning((fn("normalize", "\u212b") == "\u00c5").alias("result")).build()


def normalize_nfkc() -> Statement:
    """Compare a string normalised to NFKC with its compatibility equivalent."""
    return returning((fn("normalize", "\ufe64", raw("NFKC")) == "\u003c").alias("result")).build()


def replace_all_occurrences() -> Statement:
    """Replace every occurrence of a substring."""
    return returning(fn("replace", "hello", "l", "w")).build()


def replace_first_occurrence() -> Statement:
    """Replace one occurrence of a substring."""
    return returning(fn("replace", "hello", "l", "w", 1)).build()


def reverse_string() -> Statement:
    """Return a string with its characters reversed."""
    return returning(fn("reverse", "palindrome")).build()


def right_of_string() -> Statement:
    """Return the rightmost characters of a string."""
    return returning(fn("right", "hello", 3)).build()


def rtrim_whitespace_and_characters() -> Statement:
    """Remove trailing spaces, or every trailing character of a set."""
    return returning(fn("rtrim", "hello   "), fn("rtrim", "xxyyhelloxyxy", "xy")).build()


def split_string() -> Statement:
    """Split a string around a delimiter."""
    return returning(fn("split", "one,two", ",")).build()


def index_of_substring() -> Statement:
    """Return the position of the first occurrence of a substring."""
    return returning(fn("string.indexOf", "hello", "l")).build()


def join_list() -> Statement:
    """Join the elements of a list with a delimiter."""
    return returning(fn("string.join", lit(["one", "two"]), ", ")).build()


def regex_replace() -> Statement:
    """Replace the parts of a string that match a regular expression."""
    return returning(fn("string.regexReplace", "hello", "l.", "w")).build()


def substring_forms() -> Statement:
    """Take a substring by start position and length, and by start position alone."""
    return returning(fn("substring", "hello", 1, 3), fn("substring", "hello", 2)).build()


def to_lower_string() -> Statement:
    """Return a string in lower case through the alias function name."""
    return returning(fn("toLower", "HELLO")).build()


def to_string_values() -> Statement:
    """Return the string form of a number, a string, a boolean and temporal and container values."""
    stockholm = {
        "year": 1984,
        "month": 10,
        "day": 11,
        "hour": 12,
        "minute": 31,
        "second": 14,
        "millisecond": 341,
        "timezone": "Europe/Stockholm",
    }
    return returning(
        fn("toString", 11.5),
        fn("toString", "already a string"),
        fn("toString", True),
        fn("toString", fn("date", lit({"year": 1984, "month": 10, "day": 11}))).alias("dateString"),
        fn("toString", fn("datetime", lit(stockholm))).alias("datetimeString"),
        fn("toString", fn("duration", lit({"minutes": 12, "seconds": -60}))).alias("durationString"),
        fn("toString", lit([1, "a", True])).alias("listString"),
        fn("toString", lit({"a": 1, "b": "hi"})).alias("mapString"),
        fn("toString", lit(None)).alias("nullValue"),
    ).build()


def to_string_or_null_values() -> Statement:
    """Return the string form of several value types without failing on a value that has none."""
    stockholm = {
        "year": 1984,
        "month": 10,
        "day": 11,
        "hour": 12,
        "minute": 31,
        "second": 14,
        "millisecond": 341,
        "timezone": "Europe/Stockholm",
    }
    return returning(
        fn("toStringOrNull", 11.5),
        fn("toStringOrNull", "already a string"),
        fn("toStringOrNull", True),
        fn("toStringOrNull", fn("date", lit({"year": 1984, "month": 10, "day": 11}))).alias("dateString"),
        fn("toStringOrNull", fn("datetime", lit(stockholm))).alias("datetimeString"),
        fn("toStringOrNull", fn("duration", lit({"minutes": 12, "seconds": -60}))).alias("durationString"),
        fn("toStringOrNull", lit([1, "a", True])).alias("list"),
        fn("toStringOrNull", lit({"a": 1, "b": "hi"})).alias("map"),
        fn("toStringOrNull", lit(None)).alias("nullValue"),
    ).build()


def to_upper_string() -> Statement:
    """Return a string in upper case through the alias function name."""
    return returning(fn("toUpper", "hello")).build()


def trim_whitespace_and_characters() -> Statement:
    """Remove surrounding spaces, or a named character from both ends of a string."""
    return returning(fn("trim", "   hello   "), fn("trim", raw("BOTH 'x' FROM 'xxxhelloxxx'"))).build()


def upper_string() -> Statement:
    """Return a string in upper case."""
    return returning(fn("upper", "hello")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/string#btrim_whitespace_and_characters": btrim_whitespace_and_characters,
    "functions/string#left_of_string": left_of_string,
    "functions/string#lower_string": lower_string,
    "functions/string#ltrim_whitespace_and_characters": ltrim_whitespace_and_characters,
    "functions/string#normalize_unicode_escape": normalize_unicode_escape,
    "functions/string#normalize_nfkc": normalize_nfkc,
    "functions/string#replace_all_occurrences": replace_all_occurrences,
    "functions/string#replace_first_occurrence": replace_first_occurrence,
    "functions/string#reverse_string": reverse_string,
    "functions/string#right_of_string": right_of_string,
    "functions/string#rtrim_whitespace_and_characters": rtrim_whitespace_and_characters,
    "functions/string#split_string": split_string,
    "functions/string#index_of_substring": index_of_substring,
    "functions/string#join_list": join_list,
    "functions/string#regex_replace": regex_replace,
    "functions/string#substring_forms": substring_forms,
    "functions/string#to_lower_string": to_lower_string,
    "functions/string#to_string_values": to_string_values,
    "functions/string#to_string_or_null_values": to_string_or_null_values,
    "functions/string#to_upper_string": to_upper_string,
    "functions/string#trim_whitespace_and_characters": trim_whitespace_and_characters,
    "functions/string#upper_string": upper_string,
}
