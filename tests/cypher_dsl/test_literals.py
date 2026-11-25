"""Quoting, escaping and literal forms.

A value never becomes Cypher text, and an identifier is quoted structurally rather than
trusted. These checks pin the exact text for the cases a caller can reach through the
public factories: literal values, names, parameter names and map keys.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from cypher_dsl import Configuration, Literal, Renderer, lit, match, node, param, returning
from cypher_dsl.errors import InvalidIdentifierError, InvalidLiteralError
from cypher_dsl.literals import escape_string, quote_identifier, quote_parameter_name, render_literal
from cypher_dsl.parameters import freeze_value

PLAIN = Renderer.get(Configuration(server_version="5.26"))


def test_a_string_escapes_backslashes_quotes_and_control_characters() -> None:
    assert escape_string("a\\b'c\"d\n\t\r\b\f") == r"'a\\b\'c\"d\n\t\r\b\f'"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", "''"),
        (" \t ", r"' \t '"),
        ("Nothing to escape", "'Nothing to escape'"),
        ("' \" '", r"'\' \" \''"),
    ],
)
def test_a_string_quotes_only_what_needs_escaping(value: str, expected: str) -> None:
    assert escape_string(value) == expected


def test_a_control_character_uses_a_unicode_escape() -> None:
    assert escape_string("a\x00b\x1fc\x7f") == r"'a\u0000b\u001fc\u007f'"


def test_a_quoted_literal_stays_one_value() -> None:
    assert PLAIN.render(returning(lit("' RETURN 1 //"))).cypher == r"RETURN '\' RETURN 1 //'"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ABC", "ABC"),
        ("A C", "`A C`"),
        ("A` C", "`A`` C`"),
        ("A`` C", "`A```` C`"),
        ("A `Label", "`A ``Label`"),
        ("`A `Label", "```A ``Label`"),
        ("Spring Data Neo4j", "`Spring Data Neo4j`"),
        ("Foo `", "`Foo ```"),
        ("`a`b`c`", "```a``b``c```"),
    ],
)
def test_an_identifier_is_plain_only_when_its_shape_allows_it(raw: str, expected: str) -> None:
    assert quote_identifier(raw) == expected


def test_always_escape_quotes_an_identifier_that_needs_no_quoting() -> None:
    assert quote_identifier("ALabel", always_escape=True) == "`ALabel`"


@pytest.mark.parametrize("raw", ["true", "false", "null", "TRUE", "Null", "match", "and", "count"])
def test_a_reserved_word_is_quoted_as_an_identifier(raw: str) -> None:
    assert quote_identifier(raw) == f"`{raw}`"


@pytest.mark.parametrize("raw", ["data", "match", "count"])
def test_a_parameter_name_is_not_quoted_for_a_reserved_word(raw: str) -> None:
    assert quote_parameter_name(raw) == raw


@pytest.mark.parametrize("raw", ["", "\x00", "\n", "a\nb", "a\x00b", "\x1f"])
def test_an_invalid_identifier_is_refused(raw: str) -> None:
    with pytest.raises(InvalidIdentifierError):
        quote_identifier(raw)


@pytest.mark.parametrize("raw", [r"x\u0060, 2 AS injected //", r"\u0060", r"x\U00000060y"])
def test_an_encoded_escape_is_refused_in_an_identifier(raw: str) -> None:
    with pytest.raises(InvalidIdentifierError, match="escape"):
        quote_identifier(raw)


@pytest.mark.parametrize("raw", [r"bad\u0000name", r"bad\u001fname"])
def test_an_encoded_control_character_is_refused_in_an_identifier(raw: str) -> None:
    with pytest.raises(InvalidIdentifierError, match="control"):
        quote_identifier(raw)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "null"),
        (False, "false"),
        (True, "true"),
        (0, "0"),
        (1, "1"),
        (1.5, "1.5"),
        (-2.25, "-2.25"),
        ("plain", "'plain'"),
    ],
)
def test_a_scalar_renders_its_literal_form(value: object, expected: str) -> None:
    assert render_literal(freeze_value(value)) == expected


def test_a_list_and_a_map_render_their_own_syntax() -> None:
    rendered = PLAIN.render(returning(lit([1, "a", [True], {"b": None, "a": 2}])))
    assert rendered.cypher == "RETURN [1, 'a', [true], {b: null, a: 2}]"
    assert PLAIN.render(returning(lit({"true": 1}))).cypher == "RETURN {`true`: 1}"

    escaped = Renderer.get(Configuration(server_version="5.26", always_escape_names=True))
    assert escaped.render(returning(lit({"key 1": True}))).cypher == "RETURN {`key 1`: true}"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (date(2021, 3, 10), "date('2021-03-10')"),
        (datetime(2021, 3, 10, 15, 13), "localdatetime('2021-03-10T15:13:00')"),
        (
            datetime(2021, 3, 10, 15, 41, tzinfo=ZoneInfo("Europe/Berlin")),
            "datetime('2021-03-10T15:41:00+01:00[Europe/Berlin]')",
        ),
        (time(15, 42), "localtime('15:42:00')"),
        (time(15, 15, tzinfo=timezone(timedelta(hours=2))), "time('15:15:00+02:00')"),
        (time(1, 2, 3, 4, tzinfo=UTC), "time('01:02:03.000004+00:00')"),
    ],
)
def test_a_temporal_value_renders_its_constructor_form(value: object, expected: str) -> None:
    assert PLAIN.render(returning(lit(value))).cypher == f"RETURN {expected}"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (timedelta(days=1), "duration('PT24H')"),
        (timedelta(hours=1), "duration('PT1H')"),
        (timedelta(minutes=61), "duration('PT1H1M')"),
        (timedelta(seconds=61), "duration('PT1M1S')"),
        (timedelta(seconds=61, milliseconds=1123), "duration('PT1M2.123S')"),
        (timedelta(seconds=61, microseconds=1), "duration('PT1M1.000001S')"),
        (timedelta(hours=23, minutes=61, seconds=120), "duration('PT24H3M')"),
        (timedelta(days=364, hours=47, minutes=59, seconds=61, milliseconds=1001), "duration('PT8784H2.001S')"),
        (timedelta(seconds=-1), "duration('-PT1S')"),
        (timedelta(hours=-1, minutes=-30), "duration('-PT1H30M')"),
        (timedelta(0), "duration('PT0S')"),
    ],
)
def test_a_duration_renders_absolute_components_with_one_sign(value: timedelta, expected: str) -> None:
    assert PLAIN.render(returning(lit(value))).cypher == f"RETURN {expected}"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_a_non_finite_float_is_refused(value: float) -> None:
    with pytest.raises(InvalidLiteralError):
        PLAIN.render(returning(Literal(value)))


def test_inline_bytes_are_refused_and_bound_bytes_stay_a_parameter() -> None:
    with pytest.raises(InvalidLiteralError, match="param"):
        PLAIN.render(returning(lit(b"\x00\x01")))

    rendered = PLAIN.render(returning(param("data", b"\x00\x01")))
    assert rendered.cypher == "RETURN $data"
    assert rendered.parameters == {"data": b"\x00\x01"}


def test_a_reserved_name_renders_quoted_in_a_statement() -> None:
    reserved = node("Person", name="match")

    assert PLAIN.render(match(reserved).returning(reserved)).cypher == "MATCH (`match`:Person) RETURN `match`"


def test_a_reserved_alias_and_map_key_render_quoted_in_a_statement() -> None:
    assert PLAIN.render(returning(lit(1).alias("null"))).cypher == "RETURN 1 AS `null`"
    assert PLAIN.render(returning(lit({"true": 1}))).cypher == "RETURN {`true`: 1}"
    assert PLAIN.render(returning(lit(1).alias("das ist ein Alias"))).cypher == "RETURN 1 AS `das ist ein Alias`"
