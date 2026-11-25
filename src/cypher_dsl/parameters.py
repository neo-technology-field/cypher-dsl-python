"""Bound values, parameter collection and per-build requirements."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from math import isfinite
from typing import ClassVar, Final, TypeAlias, cast

from cypher_dsl.errors import ConflictingParameterError, InvalidLiteralError
from cypher_dsl.literals import quote_identifier, render_literal

FrozenScalar: TypeAlias = bool | int | float | str | bytes | date | datetime | time | timedelta | None

_EXACT_SCALAR_TYPES: Final = (type(None), bool, int, float, str, bytes, date, datetime, time, timedelta)


@dataclass(frozen=True, slots=True)
class _FrozenList:
    """Immutable snapshot of a list-like literal value."""

    items: tuple[FrozenValue, ...]

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, _FrozenList):
            return NotImplemented
        return len(self.items) == len(other.items) and all(
            same_binding(left, right) for left, right in zip(self.items, other.items, strict=True)
        )

    __hash__: ClassVar[None] = None  # type: ignore[assignment]


@dataclass(frozen=True, slots=True)
class _FrozenMap:
    """Immutable snapshot of a string-keyed mapping literal."""

    entries: tuple[tuple[str, FrozenValue], ...]

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, _FrozenMap):
            return NotImplemented
        return _frozen_maps_equal(self, other)

    __hash__: ClassVar[None] = None  # type: ignore[assignment]


@dataclass(frozen=True, slots=True)
class _OpaqueValue:
    """A caller-owned binding kept by identity."""

    value: object

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, _OpaqueValue):
            return NotImplemented
        return self.value is other.value

    __hash__: ClassVar[None] = None  # type: ignore[assignment]


FrozenValue: TypeAlias = FrozenScalar | _FrozenList | _FrozenMap | _OpaqueValue


class _Unbound:
    """Sentinel for a parameter whose value is supplied at execution time."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "UNBOUND"


UNBOUND: Final = _Unbound()
Unbound: TypeAlias = _Unbound


def freeze_value(value: object, allow_opaque: bool = False) -> FrozenValue:
    """
    Snapshot a Python value into the frozen representation used by syntax.

    Accepted scalar values are retained as they are. String-keyed mappings and sequences
    are snapshotted recursively. A cyclic container, a non-string mapping key and a
    non-finite float are rejected with `InvalidLiteralError`.
    ``bytes`` freezes but has no literal text, so rendering it raises. With
    ``allow_opaque`` an unsupported object is kept by identity instead of being copied,
    which is what `param` does.

    Example:
        >>> from cypher_dsl import freeze_value, thaw_value
        >>> values = [1, 2]
        >>> frozen = freeze_value(values)
        >>> values.append(3)
        >>> thaw_value(frozen)
        [1, 2]
    """
    return _freeze(value, allow_opaque, frozenset())


def thaw_value(value: FrozenValue) -> object:
    """
    Return an independent Python value for a frozen value.

    Lists and maps are rebuilt, so changing the result does not reach the syntax tree. A
    value kept by identity is returned as the same object.

    Example:
        >>> from cypher_dsl import freeze_value, thaw_value
        >>> frozen = freeze_value({"tags": ["alpha"]})
        >>> thawed = thaw_value(frozen)
        >>> thawed["tags"].append("beta")
        >>> thaw_value(frozen)
        {'tags': ['alpha']}
    """
    if isinstance(value, _FrozenList):
        return [thaw_value(item) for item in value.items]
    if isinstance(value, _FrozenMap):
        return {key: thaw_value(item) for key, item in value.entries}
    if isinstance(value, _OpaqueValue):
        return value.value
    return value


def _freeze(value: object, allow_opaque: bool, active: frozenset[int]) -> FrozenValue:
    if type(value) in _EXACT_SCALAR_TYPES:
        if type(value) is float and not isfinite(value):
            raise InvalidLiteralError(f"Non-finite float {value!r} is not a valid Cypher literal.")
        return cast(FrozenScalar, value)
    if isinstance(value, Mapping):
        if id(value) in active:
            raise InvalidLiteralError("Cyclic mapping cannot be frozen as a literal.")
        nested = active | {id(value)}
        entries: list[tuple[str, FrozenValue]] = []
        for key, item in value.items():
            if not isinstance(key, str):
                raise InvalidLiteralError(f"Map literal keys must be strings, got {type(key).__name__}.")
            entries.append((key, _freeze(item, allow_opaque, nested)))
        return _FrozenMap(tuple(entries))
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        if id(value) in active:
            raise InvalidLiteralError("Cyclic list cannot be frozen as a literal.")
        nested = active | {id(value)}
        return _FrozenList(tuple(_freeze(item, allow_opaque, nested) for item in value))
    if allow_opaque:
        return _OpaqueValue(value)
    raise InvalidLiteralError(
        f"Unsupported literal value of type {type(value).__name__}. Use param() to bind it instead."
    )


def same_binding(left: FrozenValue, right: FrozenValue) -> bool:
    """Return whether two frozen values are the same binding.

    Internal helper. Values compare by exact type as well as value, so ``True`` and ``1``
    are different bindings, temporal values compare by their concrete offset, and a value
    kept by identity compares only with itself.
    """
    if left is right:
        return True
    if type(left) is not type(right):
        return False
    if isinstance(left, _FrozenList) and isinstance(right, _FrozenList):
        return len(left.items) == len(right.items) and all(
            same_binding(left_item, right_item) for left_item, right_item in zip(left.items, right.items, strict=True)
        )
    if isinstance(left, _FrozenMap) and isinstance(right, _FrozenMap):
        return _frozen_maps_equal(left, right)
    if isinstance(left, _OpaqueValue) and isinstance(right, _OpaqueValue):
        return left.value is right.value
    if type(left) in _EXACT_SCALAR_TYPES:
        return left == right
    return False


def _frozen_maps_equal(left: _FrozenMap, right: _FrozenMap) -> bool:
    left_entries = dict(left.entries)
    right_entries = dict(right.entries)
    if len(left_entries) != len(left.entries) or len(right_entries) != len(right.entries):
        return False
    if left_entries.keys() != right_entries.keys():
        return False
    return all(same_binding(value, right_entries[key]) for key, value in left_entries.items())


def render_frozen_value(value: FrozenValue, always_escape_names: bool = False) -> str:
    """Render a frozen value, including the containers the shared literal renderer does not own."""
    if isinstance(value, _FrozenList):
        return "[" + ", ".join(render_frozen_value(item, always_escape_names) for item in value.items) + "]"
    if isinstance(value, _FrozenMap):
        entries = (
            f"{quote_identifier(key, always_escape_names)}: {render_frozen_value(item, always_escape_names)}"
            for key, item in value.entries
        )
        return "{" + ", ".join(entries) + "}"
    if isinstance(value, _OpaqueValue):
        raise InvalidLiteralError("An opaque binding cannot be rendered as an inline literal. Bind it with param().")
    return render_literal(value)


@dataclass(frozen=True, slots=True)
class BindingSnapshot:
    """The immutable parameter table of one finalised statement.

    `bound` holds one `(name, frozen value)` pair per bound parameter, in the order the
    build first recorded it. `unbound` names the parameters left to the execution layer. A
    value was frozen when its `Parameter` was built, so a later change to the caller's
    container cannot reach this snapshot.
    """

    bound: tuple[tuple[str, FrozenValue], ...]
    unbound: frozenset[str]

    def parameters(self) -> dict[str, object]:
        """Return a new dictionary with new containers for every bound value.

        A frozen list or map becomes a new list or dictionary on each call, so changing the
        result cannot reach this snapshot or another call. A value kept by identity is
        returned as the same object.
        """
        return {name: thaw_value(value) for name, value in self.bound}


class ParameterCollector:
    """Collect the parameter occurrences of one build.

    A parameter is one `$name` occurrence. `param("p", value)` attaches a binding when the
    parameter is built, and `param("p")` leaves it unbound for the execution layer. Every
    occurrence of one name shares one binding: a bound occurrence fills in an unbound one,
    and two different bound values raise `ConflictingParameterError`.

    The collector is mutable and lives for the build. `snapshot` copies its state into a
    `BindingSnapshot` for the finished statement.
    """

    __slots__ = ("_bound", "_unbound")

    def __init__(self) -> None:
        self._bound: dict[str, FrozenValue] = {}
        self._unbound: set[str] = set()

    def record(self, parameter_name: str, binding: FrozenValue | Unbound) -> None:
        """Record one occurrence, rejecting a different bound value for the same name.

        An unbound occurrence is recorded only when the name has no bound value yet. A bound
        occurrence stores the value and clears any unbound mark for the name.
        """
        if isinstance(binding, _Unbound):
            if parameter_name not in self._bound:
                self._unbound.add(parameter_name)
            return
        if parameter_name in self._bound and not same_binding(self._bound[parameter_name], binding):
            raise ConflictingParameterError(f"Conflicting bindings for ${parameter_name}")
        self._bound[parameter_name] = binding
        self._unbound.discard(parameter_name)

    @property
    def parameters(self) -> dict[str, object]:
        """Return a fresh dictionary of thawed bound values."""
        return self.snapshot().parameters()

    @property
    def unbound_parameters(self) -> frozenset[str]:
        """Return the names no occurrence in this build bound."""
        return frozenset(self._unbound)

    def snapshot(self) -> BindingSnapshot:
        """Return an immutable copy of the current bound and unbound names."""
        return BindingSnapshot(tuple(self._bound.items()), frozenset(self._unbound))


@dataclass(frozen=True, slots=True)
class Requirement:
    """One syntax requirement stated by a node during its build.

    `minimum_version` is a release tuple such as ``(2026, 7)``. `language` pins a Cypher
    language when the syntax needs one. `Statement.requirements` exposes the collected
    values; `Renderer` checks them against the configuration.
    """

    capability: str
    minimum_version: tuple[int, ...]
    language: str | None = None


class WalkState:
    """The mutable state of one build walk, shared by every writer in it.

    It is not the statement `Builder`. It holds the parameter collector and the capability
    requirements recorded by nodes during the walk, so a node records either without adding
    a parameter to every `build_cypher` signature. `CypherWriter` creates one when none is
    supplied.
    """

    __slots__ = ("_requirements", "parameters")

    def __init__(self) -> None:
        self.parameters = ParameterCollector()
        self._requirements: dict[tuple[str, str | None], Requirement] = {}

    def require(self, capability: str, minimum_version: tuple[int, ...], language: str | None = None) -> None:
        """Record a capability, keeping the highest minimum for one capability and language."""
        key = (capability, language)
        existing = self._requirements.get(key)
        if existing is None or minimum_version > existing.minimum_version:
            self._requirements[key] = Requirement(capability, minimum_version, language)

    @property
    def requirements(self) -> tuple[Requirement, ...]:
        """Return the recorded requirements in first-seen order."""
        return tuple(self._requirements.values())


__all__ = [
    "UNBOUND",
    "BindingSnapshot",
    "FrozenValue",
    "ParameterCollector",
    "Requirement",
    "Unbound",
    "WalkState",
    "freeze_value",
    "render_frozen_value",
    "thaw_value",
]
