"""Finalised statements, their unions, and the body walk nested queries share."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
from cypher_dsl.clauses.return_ import ReturnClause
from cypher_dsl.clauses.walk import require_clause_sequence
from cypher_dsl.errors import DslError
from cypher_dsl.fragment import CypherWriter, Group, Line, Text, concat
from cypher_dsl.parameters import BindingSnapshot, Requirement, WalkState
from cypher_dsl.scope import Scope
from cypher_dsl.statement import CompiledQuery, Statement

if TYPE_CHECKING:
    from cypher_dsl.builder import Builder, QueryDraft


class UnionSyntax(AstNode):
    """Two or more query branches combined with UNION or UNION ALL.

    The branches must all end in `RETURN` or none may, and each branch holds at least one
    clause. Column agreement across branches is Neo4j's check, not this library's.
    """

    parts: tuple[QueryDraft | Statement, ...]
    all: bool

    __slots__ = ("parts", "all")

    def __init__(self, parts: tuple[Builder | QueryDraft | Statement, ...], all: bool = False) -> None:
        if not isinstance(parts, tuple):
            raise DslError(f"UNION branches must be a tuple, not {type(parts).__name__}.")
        from cypher_dsl.builder import Builder

        self.parts = tuple(part.as_draft() if isinstance(part, Builder) else part for part in parts)
        self.all = all
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(parts={self.parts!r}, all={self.all!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the branches in order."""
        return self.parts

    def _validate(self) -> None:
        if not isinstance(self.parts, tuple):
            raise DslError(f"UNION branches must be a tuple, not {type(self.parts).__name__}.")
        if len(self.parts) < 2:
            raise DslError("UNION requires at least two statements.")
        from cypher_dsl.builder import QueryDraft

        for part in self.parts:
            if not isinstance(part, (QueryDraft, Statement)):
                raise DslError(f"UNION accepts statements and drafts, not {type(part).__name__}.")
            if not part.clauses:
                raise DslError("UNION requires each part to hold at least one clause.")
            require_clause_sequence(part.clauses)
        returning = [_ends_in_return(part) for part in self.parts]
        if any(returning) and not all(returning):
            raise DslError(
                "UNION branches mix a final RETURN with branches that end without one. "
                "All branches must end with a RETURN clause, or none must."
            )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write each branch under the same incoming scope and join them with UNION."""
        fragments = []
        branch_scopes = []
        for part in self.parts:
            inner = writer.child()
            branch_scopes.append(build_body(part, scope, inner))
            fragments.append(inner.finish())
        keyword = "UNION ALL" if self.all else "UNION"
        separator = concat(Line(), Text(keyword), Line())
        rest = concat(*(concat(separator, fragment) for fragment in fragments[1:]))
        writer.append(Group(concat(fragments[0], rest)))
        outputs = body_output_names(self)
        groups = set(outputs)
        for branch_scope in branch_scopes:
            groups.intersection_update(branch_scope.groups)
        return scope.with_bound(outputs).with_groups(groups)


class UnionDraft(UnionSyntax):
    """A union that stays syntax until it is finalised as a standalone query.

    `Renderer.render` and `Builder.call` accept a draft directly. Call `build()` when you
    need the completed `UnionStatement` rather than a render.
    """

    __slots__ = ()

    def build(self) -> UnionStatement:
        """Finalise the union with one root build.

        Returns:
            A `UnionStatement` with the requirements and binding snapshot its build
                produced.

        Raises:
            DslError: If a branch ends without `RETURN`, because a standalone union needs
                `RETURN` in every branch.
        """
        return UnionStatement(self.parts, self.all)


class UnionStatement(UnionSyntax, CompiledQuery):
    """A finalised union with the metadata its build produced."""

    _requirements: tuple[Requirement, ...]
    _bindings: BindingSnapshot

    __slots__ = ("_requirements", "_bindings")

    def __init__(self, parts: tuple[Builder | QueryDraft | Statement, ...], all: bool = False) -> None:
        super().__init__(parts, all)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(parts={self.parts!r}, all={self.all!r})"

    def _validate(self) -> None:
        super()._validate()
        if not returns_in_every_branch(self):
            raise DslError("A standalone UNION needs RETURN in every branch.")
        state = WalkState()
        writer = CypherWriter(state)
        self.build_cypher(Scope.root(), writer)
        self._requirements = tuple(state.requirements)
        self._bindings = state.parameters.snapshot()

    @property
    def requirements(self) -> tuple[Requirement, ...]:
        """Return the syntax requirements recorded at finalisation."""
        return self._requirements

    @property
    def parameters(self) -> dict[str, object]:
        """Return a fresh dictionary of bound parameter values."""
        return self._bindings.parameters()

    @property
    def unbound_parameters(self) -> frozenset[str]:
        """Return the parameter names this union leaves unbound."""
        return self._bindings.unbound


def build_body(source: QueryDraft | Statement | UnionSyntax, scope: Scope, writer: CypherWriter) -> Scope:
    """Write one nested query body under the scope its attachment supplies."""
    return source.build_cypher(scope, writer)


def body_output_names(source: QueryDraft | Statement | UnionSyntax) -> tuple[str, ...]:
    """Return the names a nested body exports, which is nothing unless it ends in RETURN."""
    if isinstance(source, UnionSyntax):
        final = _last_clause(source.parts[0])
        return final.output_names() if isinstance(final, ReturnClause) else ()
    final = _last_clause(source)
    return final.output_names() if isinstance(final, ReturnClause) else ()


def returns_in_every_branch(source: QueryDraft | Statement | UnionSyntax) -> bool:
    """Return whether every branch ends in RETURN."""
    parts = source.parts if isinstance(source, UnionSyntax) else (source,)
    return all(_ends_in_return(part) for part in parts)


def union(*parts: Builder | QueryDraft | Statement, all: bool = False) -> UnionDraft:
    """Combine query branches with UNION, or UNION ALL when ``all`` is set.

    The result is a `UnionDraft`, not a finalised query. Render it directly, pass it as a
    `CALL` body, or call `build()`.

    Example:
        >>> from cypher_dsl import Configuration, match, node, union
        >>> people = match(node("Person", name="n")).returning(node("Person", name="n"))
        >>> films = match(node("Movie", name="n")).returning(node("Movie", name="n"))
        >>> union(people, films).build().render(Configuration(server_version="5.26")).cypher
        'MATCH (n:Person) RETURN n UNION MATCH (n:Movie) RETURN n'

    The branches must all end in `RETURN` or none may. The library does not compare the
    branches, so column agreement across them is Neo4j's check.
    """
    return UnionDraft(tuple(parts), all)


def _ends_in_return(source: QueryDraft | Statement) -> bool:
    return isinstance(_last_clause(source), ReturnClause)


def _last_clause(source: QueryDraft | Statement) -> Clause | None:
    return source.clauses[-1] if source.clauses else None


__all__ = [
    "UnionDraft",
    "UnionStatement",
    "body_output_names",
    "build_body",
    "returns_in_every_branch",
    "union",
]
