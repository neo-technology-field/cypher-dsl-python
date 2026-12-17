"""Layout fragments and the writer that accumulates them with relative nesting."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from cypher_dsl.literals import quote_identifier, quote_parameter_name
from cypher_dsl.parameters import FrozenValue, WalkState, render_frozen_value

if TYPE_CHECKING:
    from cypher_dsl.scope import Scope

WIDTH: Final = 120
INDENT_WIDTH: Final = 2

_FLAT: Final = "FLAT"
_BREAK: Final = "BREAK"


class CypherFragment:
    """One layout fragment; rendering applies the target and the chosen layout.

    A fragment carries break opportunities rather than finished text. `render` turns it
    into a string, in one line by default or with the break-mode layout when ``pretty`` is
    set.
    """

    __slots__ = ()

    def render(self, pretty: bool = False, always_escape_names: bool = False) -> str:
        """Render the fragment as flat text, or with breaks when ``pretty`` is set.

        Args:
            pretty: Start in break mode, so a bare `Line` or `Break` renders as a newline.
                A `Group` stays flat while it fits the 120-column width.
            always_escape_names: Backtick every identifier, not only the ones that need it.

        Returns:
            The query text for this fragment.
        """
        return _layout(self, pretty, always_escape_names)


@dataclass(frozen=True, slots=True)
class Text(CypherFragment):
    """Literal query text that needs no target-dependent quoting."""

    text: str


@dataclass(frozen=True, slots=True)
class Name(CypherFragment):
    """A name leaf, quoted when the fragment is rendered."""

    value: str
    parameter: bool = False


@dataclass(frozen=True, slots=True)
class LiteralValue(CypherFragment):
    """A frozen literal leaf, rendered with the target's quoting rules."""

    value: FrozenValue


@dataclass(frozen=True, slots=True)
class Concatenation(CypherFragment):
    """Fragments written next to each other without a separator."""

    parts: tuple[CypherFragment, ...]


@dataclass(frozen=True, slots=True)
class Line(CypherFragment):
    """A break opportunity that prints one space while flat."""


@dataclass(frozen=True, slots=True)
class Break(CypherFragment):
    """A break opportunity that prints nothing while flat, for text written without a separator."""


@dataclass(frozen=True, slots=True)
class Indented(CypherFragment):
    """A fragment whose breaks indent one level deeper than its parent."""

    fragment: CypherFragment


@dataclass(frozen=True, slots=True)
class Group(CypherFragment):
    """A fragment kept flat while it fits the remaining width."""

    fragment: CypherFragment


def concat(*parts: CypherFragment) -> CypherFragment:
    """Write fragments in order without a separator."""
    if len(parts) == 1:
        return parts[0]
    return Concatenation(tuple(parts))


def join(parts: Iterable[CypherFragment], separator: CypherFragment) -> CypherFragment:
    """Write fragments in order with one separator between them."""
    items = list(parts)
    if not items:
        return Text("")
    combined: list[CypherFragment] = [items[0]]
    for item in items[1:]:
        combined.extend((separator, item))
    return concat(*combined)


def listed(head: str, items: Iterable[CypherFragment]) -> CypherFragment:
    """Write a head and its comma-separated items, breaking later items one level deeper."""
    item_list = list(items)
    if not item_list:
        return Text(head.rstrip())
    rest = concat(*(concat(Text(","), Line(), item) for item in item_list[1:]))
    return concat(Text(head), Group(concat(item_list[0], Indented(rest))))


def _layout(fragment: CypherFragment, pretty: bool, always_escape_names: bool) -> str:
    output: list[str] = []
    column = 0
    stack: list[tuple[int, str, CypherFragment]] = [(0, _BREAK if pretty else _FLAT, fragment)]
    while stack:
        indent, mode, current = stack.pop()
        if isinstance(current, Text):
            output.append(current.text)
            column += len(current.text)
        elif isinstance(current, Name):
            text = _name_text(current, always_escape_names)
            output.append(text)
            column += len(text)
        elif isinstance(current, LiteralValue):
            text = render_frozen_value(current.value, always_escape_names)
            output.append(text)
            column += len(text)
        elif isinstance(current, Concatenation):
            for part in reversed(current.parts):
                stack.append((indent, mode, part))
        elif isinstance(current, Group):
            child_mode = mode
            if mode == _BREAK:
                candidate = (indent, current.fragment)
                child_mode = _FLAT if _fits(WIDTH - column, stack, candidate, always_escape_names) else _BREAK
            stack.append((indent, child_mode, current.fragment))
        elif isinstance(current, Indented):
            stack.append((indent + 1, mode, current.fragment))
        elif isinstance(current, Line):
            if mode == _FLAT:
                output.append(" ")
                column += 1
            else:
                output.append("\n" + " " * (indent * INDENT_WIDTH))
                column = indent * INDENT_WIDTH
        elif isinstance(current, Break):
            if mode == _BREAK:
                output.append("\n" + " " * (indent * INDENT_WIDTH))
                column = indent * INDENT_WIDTH
        else:
            raise TypeError(f"Unknown fragment {type(current).__name__}.")
    return "".join(output)


def _name_text(fragment: Name, always_escape_names: bool) -> str:
    if fragment.parameter:
        return quote_parameter_name(fragment.value, always_escape_names)
    return quote_identifier(fragment.value, always_escape_names)


def _fits(
    remaining: int,
    pending: list[tuple[int, str, CypherFragment]],
    candidate: tuple[int, CypherFragment],
    always_escape_names: bool,
) -> bool:
    """Return whether the candidate stays flat within the remaining width before a later break ends the line."""
    stack = list(pending)
    stack.append((candidate[0], _FLAT, candidate[1]))
    while stack:
        indent, mode, current = stack.pop()
        if isinstance(current, Text):
            remaining -= len(current.text)
        elif isinstance(current, Name):
            remaining -= len(_name_text(current, always_escape_names))
        elif isinstance(current, LiteralValue):
            remaining -= len(render_frozen_value(current.value, always_escape_names))
        elif isinstance(current, Concatenation):
            for part in reversed(current.parts):
                stack.append((indent, mode, part))
            continue
        elif isinstance(current, Group):
            stack.append((indent, mode, current.fragment))
            continue
        elif isinstance(current, Indented):
            stack.append((indent + 1, mode, current.fragment))
            continue
        elif isinstance(current, Line):
            if mode == _BREAK:
                return True
            remaining -= 1
        elif isinstance(current, Break):
            if mode == _BREAK:
                return True
        else:
            raise TypeError(f"Unknown fragment {type(current).__name__}.")
        if remaining < 0:
            return False
    return True


class WriteContext:
    """The names one write pattern clause has written so far, advanced as endpoints render."""

    __slots__ = ("bound",)

    def __init__(self, bound: Iterable[str] = ()) -> None:
        self.bound: set[str] = set(bound)

    def is_bound(self, name: str) -> bool:
        """Return whether an earlier endpoint in this clause already wrote the name."""
        return name in self.bound

    def bind(self, name: str) -> None:
        """Record a name this clause has written."""
        self.bound.add(name)


class CypherWriter:
    """
    Accumulate fragments for one node and share the walk state with child writers.

    A node receives a writer, appends its text and child fragments, and returns the scope
    it leaves. `child` shares the parameter collector, the write context and the read frame,
    while `expression` shares the parameter collector and the read frame but not the write
    context, because an expression cannot write a graph pattern. `isolated` starts a new
    read frame for a lexical child, so names read inside it do not join the enclosing
    clause. `finish` returns the accumulated fragment for the parent to append.
    """

    __slots__ = ("_collects", "_parts", "_reads", "state", "write_context")

    def __init__(
        self,
        state: WalkState | None = None,
        write_context: WriteContext | None = None,
        reads: set[str] | None = None,
        collects: bool = True,
    ) -> None:
        self.state = state if state is not None else WalkState()
        self.write_context = write_context
        self._parts: list[CypherFragment] = []
        self._reads: set[str] = set() if reads is None else reads
        self._collects = collects

    def child(self, write_context: WriteContext | None = None) -> CypherWriter:
        """Return a writer for a nested fragment, sharing the walk state and the write context."""
        return CypherWriter(
            self.state,
            self.write_context if write_context is None else write_context,
            self._reads,
            self._collects,
        )

    def expression(self) -> CypherWriter:
        """Return a writer for an expression child, sharing the walk state but not the write context."""
        return CypherWriter(self.state, reads=self._reads, collects=self._collects)

    def isolated(self) -> CypherWriter:
        """Return a writer for a lexical child frame, whose reads do not join this frame."""
        return CypherWriter(self.state, collects=self._collects)

    def read(self, scope: Scope, name: str) -> None:
        """Resolve a name this clause reads directly and record it as a local contribution."""
        scope.resolve(name)
        if self._collects:
            self._reads.add(name)

    @property
    def reads(self) -> frozenset[str]:
        """Return the names this frame read directly."""
        return frozenset(self._reads)

    def append(self, fragment: CypherFragment) -> None:
        """Append one fragment."""
        self._parts.append(fragment)

    def text(self, text: str) -> None:
        """Append plain query text."""
        self._parts.append(Text(text))

    def finish(self) -> CypherFragment:
        """Return the fragment accumulated so far."""
        if not self._parts:
            return Text("")
        if len(self._parts) == 1:
            return self._parts[0]
        return Concatenation(tuple(self._parts))


__all__ = [
    "INDENT_WIDTH",
    "WIDTH",
    "Break",
    "Concatenation",
    "CypherFragment",
    "CypherWriter",
    "Group",
    "Indented",
    "Line",
    "LiteralValue",
    "Name",
    "Text",
    "WriteContext",
    "concat",
    "join",
    "listed",
]
