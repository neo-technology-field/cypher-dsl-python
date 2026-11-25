"""Direct tests for the layout fragment contract."""

from __future__ import annotations

from cypher_dsl.fragment import Break, Group, Indented, Line, Name, Text, concat


def test_compact_rendering_flattens_every_break() -> None:
    fragment = Group(concat(Text("a" * 119), Line(), Text("b" * 119)))

    assert fragment.render() == "a" * 119 + " " + "b" * 119


def test_group_fit_accounts_for_the_same_line_suffix() -> None:
    fragment = concat(Group(concat(Text("x" * 60), Line(), Text("y" * 50))), Text("z" * 10))

    assert fragment.render(pretty=True) == "x" * 60 + "\n" + "y" * 50 + "z" * 10


def test_a_later_group_keeps_its_break_mode_in_fit_lookahead() -> None:
    first = Group(concat(Text("a" * 60), Line(), Text("b" * 30)))
    second = Group(concat(Text("c" * 15), Line(), Text("d" * 30)))

    fragment = concat(first, Text(" "), second)

    assert fragment.render(pretty=True) == "a" * 60 + " " + "b" * 30 + " " + "c" * 15 + "\n" + "d" * 30


def test_a_zero_width_break_only_breaks_in_pretty_mode() -> None:
    fragment = concat(Text("a" * 60), Break(), Text("b" * 70))

    assert fragment.render() == "a" * 60 + "b" * 70
    assert fragment.render(pretty=True) == "a" * 60 + "\n" + "b" * 70


def test_nested_breaks_indent_relative_to_their_parent() -> None:
    fragment = Group(
        concat(
            Text("x" * 119),
            Indented(concat(Line(), Text("a"))),
            Indented(Indented(concat(Line(), Text("b")))),
        )
    )

    assert fragment.render(pretty=True) == "x" * 119 + "\n  a\n    b"


def test_escaping_changes_the_width_decision() -> None:
    fragment = concat(Group(concat(Text("x" * 100), Name("abc"), Line(), Text("y" * 10))), Text("z" * 5))

    assert fragment.render(pretty=True) == "x" * 100 + "abc " + "y" * 10 + "z" * 5
    assert fragment.render(pretty=True, always_escape_names=True) == ("x" * 100 + "`abc`" + "\n" + "y" * 10 + "z" * 5)
