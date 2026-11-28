"""Lexical scope: the names a clause may read during one build walk."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace

from cypher_dsl.errors import DslError


@dataclass(frozen=True, slots=True)
class Scope:
    """The names a clause may read at one point in the build.

    A scope is a value, not a mutable environment. Each node receives the scope for its
    position and returns the scope the next node reads. A position is one point in that
    order: before the first clause, between two clauses, or inside a nested body. A name is
    bound at a position when the scope there lists it.

    A clause returns the names it received plus the names it introduces. Only a projection
    boundary removes names: `closed` is that boundary, and `WITH` calls it. A nested body
    starts from its imports or correlated names, never from the enclosing scope.

    `Scope.root()` is the empty scope a standalone statement starts from. `resolve` is the
    only read check.

    The fields partition the names by why they are or are not readable:

    - `names`: readable here, in first-declaration order.
    - `masked`: present in the statement, but rejected here.
    - `reserved`: imported names a nested body must not declare again.
    - `carried`: readable only by the filter attached to a `WITH`.
    - `outer`: fixed by an enclosing query; survives an inner projection.
    - `unknown`: the output names are not known, so any name resolves.
    - `read_only_outer`: fixed names this query part may read but does not contribute, so a
      wildcard does not project them.

    Example:
        >>> from cypher_dsl.scope import Scope
        >>> Scope.root().with_bound(("p",)).resolve("p")
        >>> Scope.root().resolve("p")
        Traceback (most recent call last):
        ...
        cypher_dsl.errors.DslError: Name 'p' is not bound at this position.
    """

    names: tuple[str, ...] = ()  # readable here, in first-declaration order
    masked: frozenset[str] = frozenset()  # present, but not readable here
    reserved: frozenset[str] = frozenset()  # imported names a nested body must not declare
    carried: frozenset[str] = frozenset()  # readable only by the filter attached to a WITH
    outer: frozenset[str] = frozenset()  # fixed by an enclosing query
    unknown: bool = False  # the output names are unknown, so any name resolves
    read_only_outer: frozenset[str] = frozenset()  # fixed names readable but not contributed here

    @classmethod
    def root(cls) -> Scope:
        """Return the scope before the first clause of a standalone statement."""
        return cls()

    def resolve(self, name: str) -> None:
        """Reject a name this scope does not make readable."""
        if name in self.masked:
            raise DslError(f"Name {name!r} is masked at this position and cannot be read.")
        if name in self.names or name in self.carried:
            return
        if self.unknown:
            return
        raise DslError(f"Name {name!r} is not bound at this position.")

    def with_bound(self, names: Iterable[str]) -> Scope:
        """
        Return this scope with the names added to `names`, keeping first-declaration order.

        A name this query part binds is no longer only readable through an enclosing binding.
        """
        added = tuple(names)
        merged: dict[str, None] = {}
        for name in self.names:
            merged.setdefault(name, None)
        for name in added:
            merged.setdefault(name, None)
        return replace(self, names=tuple(merged), read_only_outer=self.read_only_outer.difference(added))

    def declare(self, names: Iterable[str]) -> Scope:
        """Bind names introduced by one pattern or YIELD list before its own elements are built.

        A masked name cannot be declared, and a reserved name that is not already bound cannot
        be declared either, because that would turn an import into a new binding.
        """
        declared = tuple(names)
        for name in declared:
            if name in self.masked:
                raise DslError(f"Name {name!r} is masked at this position and cannot be declared.")
            if name in self.reserved and name not in self.names:
                raise DslError(f"Name {name!r} is reserved and cannot be rebound.")
        return self.with_bound(declared)

    def closed(self, names: Iterable[str]) -> Scope:
        """Return the scope after a projection, keeping its names and the fixed outer bindings.

        The projected names come first. An `outer` name that was not projected stays visible,
        because it belongs to the enclosing query rather than to this projection. Every other
        name is dropped.
        """
        kept = tuple(names)
        retained = tuple(
            name for name in self.names if name in self.outer and name not in kept and name not in self.masked
        )
        extra = tuple(
            name
            for name in sorted(self.outer)
            if name not in self.names and name not in kept and name not in self.masked
        )
        visible = (*kept, *retained, *extra)
        read_only = (self.read_only_outer.union(retained, extra).difference(kept)).intersection(visible)
        return Scope(
            names=visible,
            reserved=self.reserved,
            outer=self.outer,
            read_only_outer=frozenset(read_only),
        )

    def exported(self, names: Iterable[str]) -> Scope:
        """
        Return the scope a terminal projection leaves: exactly the columns it projects.

        No clause follows a terminal projection in its query part, so the scope owes no
        enclosing binding and keeps no reserved name. An import the projection did not
        project is not a column.
        """
        return Scope(names=tuple(names))

    def with_local(self, names: Iterable[str]) -> Scope:
        """
        Return this scope with the names the current query part contributes.

        A direct read of a fixed name brings it into the query part, so a wildcard projects
        it again. A name this query part already binds is unaffected.
        """
        return replace(self, read_only_outer=self.read_only_outer.difference(names))

    def correlated(self) -> Scope:
        """Return a scope for a nested body where every visible name is also a fixed outer binding."""
        visible = list(self.visible())
        extras = tuple(name for name in sorted(self.carried) if name not in self.masked and name not in visible)
        names = (*visible, *extras)
        return replace(self, names=names, outer=self.outer.union(names))

    def with_carried(self, names: Iterable[str]) -> Scope:
        """Expose names beside the projected ones for the filter attached to a `WITH`.

        The names are readable only by that filter. They are not part of the scope the next
        clause reads.
        """
        return replace(self, carried=self.carried.union(names))

    def with_masked(self, names: Iterable[str]) -> Scope:
        """Reject the given names here, even if an enclosing scope still binds them."""
        masked = tuple(names)
        return replace(self, masked=self.masked.union(masked), read_only_outer=self.read_only_outer.difference(masked))

    def with_locals(self, names: Iterable[str]) -> Scope:
        """Bind names for one nested expression, taking over any mask they had."""
        return replace(self, masked=self.masked.difference(tuple(names))).with_bound(names)

    def visible(self) -> tuple[str, ...]:
        """Return the names this scope currently exposes."""
        return tuple(name for name in self.names if name not in self.masked)


__all__ = ["Scope"]
