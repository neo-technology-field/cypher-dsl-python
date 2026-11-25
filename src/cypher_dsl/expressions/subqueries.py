"""Subquery expressions that evaluate a nested query body."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, TypeVar

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.return_ import ReturnClause
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.fragment import Group, Indented, Line, concat
from cypher_dsl.patterns.nodes import PatternElement
from cypher_dsl.statements.composition import UnionSyntax, build_body, returns_in_every_branch

if TYPE_CHECKING:
    from cypher_dsl.builder import Builder, QueryDraft
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope
    from cypher_dsl.statement import Statement


class SubqueryExpression(Expression):
    """Base for an expression whose value comes from a nested query body."""

    keyword: ClassVar[str] = ""

    subquery: QueryDraft | Statement | UnionSyntax

    __slots__ = ("subquery",)

    def __init__(self, subquery: QueryDraft | Statement | UnionSyntax) -> None:
        self.subquery = subquery
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(subquery={self.subquery!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the subquery body."""
        return (self.subquery,)

    def _validate(self) -> None:
        if not self.keyword:
            raise DslError(
                "A subquery expression subclass must state its keyword, "
                "for example through exists(), count_subquery() or collect_subquery()."
            )
        from cypher_dsl.builder import QueryDraft
        from cypher_dsl.statement import Statement

        if not isinstance(self.subquery, (QueryDraft, Statement, UnionSyntax)):
            raise DslError(
                f"{self.keyword} needs a statement, a union or a query draft, not {type(self.subquery).__name__}."
            )
        if isinstance(self.subquery, (QueryDraft, Statement)) and not self.subquery.clauses:
            raise DslError(f"{self.keyword} needs a body with at least one clause.")

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child()
        inner.text(self.keyword)
        inner.text(" {")
        body = writer.child()
        build_body(self.subquery, scope.correlated(), body)
        inner.append(Indented(concat(Line(), body.finish())))
        inner.append(Line())
        inner.text("}")
        writer.append(Group(inner.finish()))
        return scope


class ExistsExpression(SubqueryExpression, Condition):
    """Test whether a nested query body produces at least one row."""

    keyword: ClassVar[str] = "EXISTS"

    __slots__ = ()


class CountExpression(SubqueryExpression):
    """Count the rows a nested query body produces."""

    keyword: ClassVar[str] = "COUNT"

    __slots__ = ()

    def _validate(self) -> None:
        super()._validate()
        if (
            isinstance(self.subquery, UnionSyntax)
            and not self.subquery.all
            and not returns_in_every_branch(self.subquery)
        ):
            raise DslError(
                "COUNT accepts a UNION ALL body without RETURN, not a UNION body. "
                "Add RETURN to every branch, or combine them with UNION ALL."
            )


class CollectExpression(SubqueryExpression):
    """Collect the single column a nested query body returns into a list."""

    keyword: ClassVar[str] = "COLLECT"

    __slots__ = ()

    def _validate(self) -> None:
        super()._validate()
        for branch in _branches(self.subquery):
            final = branch.clauses[-1] if branch.clauses else None
            if not isinstance(final, ReturnClause):
                raise DslError(f"COLLECT takes a body that ends in RETURN, not {type(final).__name__}.")
            if len(final.expressions) != 1:
                raise DslError(f"COLLECT takes a RETURN with exactly one column, not {len(final.expressions)}.")


TSubquery = TypeVar("TSubquery", bound=SubqueryExpression)


def _subquery_expression(
    kind: type[TSubquery],
    keyword: str,
    body: Builder | QueryDraft | Statement | UnionSyntax | PatternElement,
) -> TSubquery:
    """Finalise one body for the subquery expression kind."""
    from cypher_dsl.builder import Builder, QueryDraft
    from cypher_dsl.statement import Statement

    if isinstance(body, PatternElement):
        body = Builder().match(body)
    if isinstance(body, Builder):
        body = body.as_draft()
    if isinstance(body, (QueryDraft, Statement, UnionSyntax)):
        return kind(body)
    raise DslError(
        f"{keyword} accepts statements, unions, statement builders and pattern elements, not {type(body).__name__}."
    )


def exists(body: Builder | Statement | UnionSyntax | PatternElement) -> ExistsExpression:
    """Build ``EXISTS { ... }`` from a nested query body.

    The body is a statement builder, a draft, a finalised statement or a single pattern
    element. It is written under a correlated scope, so it reads the enclosing names
    without an import clause, and the names it binds stay inside the expression.

    A body that reads an enclosing name is normally passed as a builder, because building
    it alone would find that name unbound.

    Example:
        >>> from cypher_dsl import Configuration, exists, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(
        ...     exists(node(name="p").relationship_to(node("Dog"), "HAS_DOG"))
        ... ).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE EXISTS { MATCH (p)-[:HAS_DOG]->(:Dog) } RETURN p'
    """
    return _subquery_expression(ExistsExpression, "EXISTS", body)


def count_subquery(body: Builder | Statement | UnionSyntax | PatternElement) -> CountExpression:
    """
    Build ``COUNT { ... }`` from a nested query body.

    The body counts its rows, so a final ``RETURN`` is optional. A plain ``UNION`` body
    needs ``RETURN`` in every branch, while a ``UNION ALL`` body does not.

    Example:
        >>> from cypher_dsl import Configuration, count_subquery, lit, match, node
        >>> person = node("Person", name="p")
        >>> walked = match(node(name="p").relationship_to(node("Dog"), "WALKS"))
        >>> statement = match(person).where(count_subquery(walked) > lit(1)).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE COUNT { MATCH (p)-[:WALKS]->(:Dog) } > 1 RETURN p'
    """
    return _subquery_expression(CountExpression, "COUNT", body)


def collect_subquery(body: Builder | Statement | UnionSyntax | PatternElement) -> CollectExpression:
    """
    Build ``COLLECT { ... }`` from a nested query body.

    Every branch must end in a ``RETURN`` with exactly one explicit column. ``RETURN *``
    is one projection item to the DSL, but Neo4j 5.26 rejects it here.

    Example:
        >>> from cypher_dsl import Configuration, collect_subquery, in_, lit, match, node
        >>> person = node("Person", name="p")
        >>> dog = node("Dog", name="d")
        >>> walked = match(node(name="p").relationship_to(dog, "WALKS")).returning(dog["name"])
        >>> statement = match(person).where(in_(lit("Ozzy"), collect_subquery(walked))).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) WHERE 'Ozzy' IN COLLECT { MATCH (p)-[:WALKS]->(d:Dog) RETURN d.`name` } RETURN p"
    """
    return _subquery_expression(CollectExpression, "COLLECT", body)


def _branches(source: QueryDraft | Statement | UnionSyntax) -> tuple[QueryDraft | Statement, ...]:
    return source.parts if isinstance(source, UnionSyntax) else (source,)


__all__ = [
    "CollectExpression",
    "CountExpression",
    "ExistsExpression",
    "SubqueryExpression",
    "collect_subquery",
    "count_subquery",
    "exists",
]
