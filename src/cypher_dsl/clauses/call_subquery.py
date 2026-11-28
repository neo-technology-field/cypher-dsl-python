"""The CALL clause in its subquery form."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
from cypher_dsl.clauses.in_transactions import InTransactions
from cypher_dsl.clauses.walk import require_clause_sequence
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.values import SymbolicName, Variable, validate_name
from cypher_dsl.fragment import CypherFragment, Group, Indented, Line, Name, Text, concat, join
from cypher_dsl.scope import Scope
from cypher_dsl.statements.composition import UnionSyntax, build_body, returns_in_every_branch

if TYPE_CHECKING:
    from cypher_dsl.builder import Builder, QueryDraft
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.statement import Statement


class SubqueryCallClause(Clause):
    """
    A CALL subquery holding a nested body, its imports and its transaction modifier.

    The body is a builder, a finalised statement or a union draft. It is written under a
    seed scope that binds the imports and reserves them, so it reads no enclosing name it
    did not import. The clause finalises a statement only when the body does not return and
    the modifier reports no status, because a returning body and a reported status each
    need a subsequent clause. A reported status name joins the outer scope after the call,
    so it must be new to the enclosing scope and must not repeat a body export.
    """

    subquery: QueryDraft | Statement | UnionSyntax
    imports: tuple[Variable, ...]
    import_all: bool
    optional: bool
    in_transactions: InTransactions | None

    __slots__ = ("subquery", "imports", "import_all", "optional", "in_transactions")

    def __init__(
        self,
        subquery: Builder | QueryDraft | Statement | UnionSyntax,
        imports: tuple[Variable, ...] = (),
        import_all: bool = False,
        optional: bool = False,
        in_transactions: InTransactions | None = None,
    ) -> None:
        from cypher_dsl.builder import Builder

        self.subquery = subquery.as_draft() if isinstance(subquery, Builder) else subquery
        self.imports = imports
        self.import_all = import_all
        self.optional = optional
        self.in_transactions = in_transactions
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(subquery={self.subquery!r}, imports={self.imports!r}, "
            f"import_all={self.import_all!r}, optional={self.optional!r}, "
            f"in_transactions={self.in_transactions!r})"
        )

    def _validate(self) -> None:
        from cypher_dsl.builder import QueryDraft
        from cypher_dsl.statement import Statement

        if not isinstance(self.subquery, (QueryDraft, Statement, UnionSyntax)):
            raise DslError(f"CALL needs a statement, a union or a query draft, not {type(self.subquery).__name__}.")
        if not isinstance(self.imports, tuple):
            raise DslError(f"CALL imports must be a tuple, not {type(self.imports).__name__}.")
        for variable in self.imports:
            if not isinstance(variable, Variable):
                raise DslError(f"CALL imports need variables, not {type(variable).__name__}.")
            validate_name(variable.symbol.value)
        if self.import_all and self.imports:
            raise DslError("CALL takes either named imports or (*), not both.")
        for field_name in ("import_all", "optional"):
            field_value = getattr(self, field_name)
            if not isinstance(field_value, bool):
                raise DslError(f"CALL {field_name} is a boolean choice, not {type(field_value).__name__}.")
        if self.in_transactions is not None and not isinstance(self.in_transactions, InTransactions):
            raise DslError(
                f"in_transactions takes an InTransactions modifier, not {type(self.in_transactions).__name__}. "
                "Use InTransactions() for the bare modifier, InTransactions(rows=...) for OF ... ROWS, "
                "or InTransactions(concurrency=...) for concurrent batches."
            )
        _require_body_ending(self.subquery)

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the imports, the body and the transaction modifier, in render order."""
        present = (*self.imports, self.subquery, self.in_transactions)
        return tuple(child for child in present if child is not None)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        imported = self._imported_names(scope)
        seed = Scope(
            names=imported,
            reserved=frozenset(imported),
            outer=frozenset(imported),
            read_only_outer=frozenset(imported),
        )
        if self.optional:
            writer.state.require("OPTIONAL CALL", (5, 24))
        if self.in_transactions is not None:
            writer.state.require("IN TRANSACTIONS", (4, 4))
        body = writer.child()
        body_scope = build_body(self.subquery, seed, body)
        modifier = None if self.in_transactions is None else self.in_transactions._build_fragment(scope, seed, writer)
        writer.append(_header(self, imported, body.finish(), modifier))
        exports = self._body_exports(body_scope)
        status = None if self.in_transactions is None else self.in_transactions.report_status
        bound = scope.with_bound(exports)
        return bound if status is None else bound.with_bound((status,))

    def finalises_statement(self) -> bool:
        """Return True when the body does not return and the modifier reports no status."""
        return not returns_in_every_branch(self.subquery) and not self._declares_status()

    def _declares_status(self) -> bool:
        return self.in_transactions is not None and self.in_transactions.report_status is not None

    def _body_exports(self, body_scope: Scope) -> tuple[str, ...]:
        """
        Return the columns the body exports.

        A body that returns leaves its projected columns in `body_scope`, including the
        names a wildcard projects. A body that ends in a write clause or in a call that
        returns nothing exports no column, so the names it kept to itself do not reach the
        outer scope.
        """
        if not returns_in_every_branch(self.subquery):
            return ()
        return body_scope.names

    def _imported_names(self, scope: Scope) -> tuple[str, ...]:
        if self.import_all:
            return scope.visible()
        imported = tuple(variable.symbol.value for variable in self.imports)
        for name in imported:
            scope.resolve(name)
        return imported


def _header(
    clause: SubqueryCallClause,
    imported: tuple[str, ...],
    body: CypherFragment,
    modifier: CypherFragment | None,
) -> CypherFragment:
    keyword = "OPTIONAL CALL" if clause.optional else "CALL"
    header = Text(f"{keyword} (")
    names = Text("*") if clause.import_all else join((Name(name) for name in imported), Text(", "))
    content = concat(Text(" {"), Indented(concat(Line(), body)), Line(), Text("}"))
    parts = [header, names, Text(")"), content]
    if modifier is not None:
        parts.extend((Text(" "), modifier))
    return Group(concat(*parts))


def _require_body_ending(source: QueryDraft | Statement | UnionSyntax) -> None:
    """Reject a CALL body that cannot end a unit subquery."""
    branches = source.parts if isinstance(source, UnionSyntax) else (source,)
    for branch in branches:
        if not branch.clauses:
            raise DslError("CALL needs a body with at least one clause.")
        require_clause_sequence(branch.clauses)
        if not branch.clauses[-1].finalises_statement():
            raise DslError("CALL needs a body that ends in RETURN, a write clause, or a CALL that returns nothing.")


def _coerce_import(item: str | Variable) -> Variable:
    if isinstance(item, Variable):
        return item
    if isinstance(item, str):
        validate_name(item)
        return Variable(SymbolicName(item))
    raise DslError(f"CALL imports need a variable or a variable name, not {type(item).__name__}.")


def _coerce_imports(imports: tuple[str | Variable, ...]) -> tuple[Variable, ...]:
    if not isinstance(imports, tuple):
        raise DslError(f"CALL imports must be a tuple, not {type(imports).__name__}.")
    return tuple(_coerce_import(item) for item in imports)


def call(
    subquery: Builder | Statement | UnionSyntax,
    imports: tuple[str | Variable, ...] = (),
    import_all: bool = False,
    in_transactions: InTransactions | None = None,
) -> Builder:
    """Start a statement whose only clause calls a nested query.

    The body is a statement builder, a finalised statement or a union draft. When this
    factory's result is built at the root, an explicit import has no earlier clause to bind
    it, so the build rejects the name. Inside a nested body the enclosing call supplies the
    import, so the factory can start that body. Use ``Builder.call`` after a ``MATCH`` or
    ``UNWIND`` for a root-level import.

    Example:
        >>> from cypher_dsl import Configuration, call, create, node
        >>> statement = call(create(node("Log", name="l"))).build()
        >>> statement.render(Configuration(server_version="5.26")).cypher
        'CALL () { CREATE (l:Log) }'
    """
    from cypher_dsl.builder import Builder

    return Builder().call(subquery, imports=imports, import_all=import_all, in_transactions=in_transactions)


def optional_call(
    subquery: Builder | Statement | UnionSyntax,
    imports: tuple[str | Variable, ...] = (),
    import_all: bool = False,
    in_transactions: InTransactions | None = None,
) -> Builder:
    """
    Start a builder with an OPTIONAL CALL clause that runs a nested query in its own scope.

    An outer row with no body output survives with null bindings for the exported names,
    the same way ``OPTIONAL MATCH`` keeps a row without a match. The import rules of
    ``call`` apply here too.

    Example:
        >>> from cypher_dsl import Configuration, match, name, node, optional_call
        >>> body = match(node("Movie", name="m")).returning(name("m"))
        >>> statement = optional_call(body).returning(name("m"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'OPTIONAL CALL () { MATCH (m:Movie) RETURN m } RETURN m'
    """
    from cypher_dsl.builder import Builder

    return Builder().optional_call(subquery, imports=imports, import_all=import_all, in_transactions=in_transactions)


__all__ = ["SubqueryCallClause", "call", "optional_call"]
