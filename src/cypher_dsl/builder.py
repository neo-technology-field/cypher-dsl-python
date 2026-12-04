"""Immutable statement construction."""

from __future__ import annotations

from typing import cast

from cypher_dsl.ast import AstNode, Immutable
from cypher_dsl.clauses.assignments import Update
from cypher_dsl.clauses.base import Clause
from cypher_dsl.clauses.call_procedure import ProcedureCallClause, YieldItem, coerce_yield
from cypher_dsl.clauses.call_subquery import SubqueryCallClause, _coerce_imports
from cypher_dsl.clauses.create import CreateClause
from cypher_dsl.clauses.delete import DeleteClause
from cypher_dsl.clauses.in_transactions import InTransactions
from cypher_dsl.clauses.match import MatchClause
from cypher_dsl.clauses.merge import MergeAction, MergeClause
from cypher_dsl.clauses.projection import ProjectionClause
from cypher_dsl.clauses.remove import RemoveClause, RemoveTarget
from cypher_dsl.clauses.return_ import ReturnClause
from cypher_dsl.clauses.search import FulltextSearch, VectorSearch
from cypher_dsl.clauses.set_ import SetClause
from cypher_dsl.clauses.unwind import UnwindClause
from cypher_dsl.clauses.walk import require_clause_sequence, write_clauses
from cypher_dsl.clauses.with_ import WithClause
from cypher_dsl.errors import DslError, InvalidClauseOrderError
from cypher_dsl.expressions.base import (
    ConditionInput,
    Expression,
    ExpressionInput,
    NamedExpression,
    ProjectionInput,
    coerce_condition,
    coerce_expression,
)
from cypher_dsl.expressions.values import Parameter, SortItem, SymbolicName, Variable, lit
from cypher_dsl.fragment import CypherWriter
from cypher_dsl.patterns.graph_pattern import GraphPattern
from cypher_dsl.patterns.nodes import PatternElement
from cypher_dsl.scope import Scope
from cypher_dsl.statement import Statement
from cypher_dsl.statements.composition import UnionSyntax


def _rebuild_projection(
    owner: ProjectionClause,
    distinct: bool,
    group_by: tuple[Expression, ...],
    group_all: bool,
    order_by: tuple[Expression | SortItem, ...],
    skip: Expression | None,
    limit: Expression | None,
) -> ProjectionClause:
    """Return a projection of the same concrete type with the given modifiers."""
    if isinstance(owner, WithClause):
        return WithClause(
            owner.expressions,
            distinct,
            owner.where,
            group_by=group_by,
            group_all=group_all,
            order_by=order_by,
            skip=skip,
            limit=limit,
        )
    return ReturnClause(
        owner.expressions,
        distinct,
        group_by=group_by,
        group_all=group_all,
        order_by=order_by,
        skip=skip,
        limit=limit,
    )


class QueryDraft(AstNode):
    """An unbuilt query body: the clause tuple a CALL body or UNION branch holds.

    A nested body may read an import or a correlated name that exists only when the parent
    is built, so it cannot be finalised before attachment. `Builder.as_draft` produces this
    node at that boundary; the walk writes it under the scope the parent supplies.
    """

    clauses: tuple[Clause, ...]

    __slots__ = ("clauses",)

    def __init__(self, clauses: tuple[Clause, ...]) -> None:
        self.clauses = clauses
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(clauses={self.clauses!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the clauses in order."""
        return self.clauses

    def _validate(self) -> None:
        if not isinstance(self.clauses, tuple):
            raise DslError(f"A query draft holds a tuple of clauses, not {type(self.clauses).__name__}.")
        require_clause_sequence(self.clauses)

    def build(self) -> Statement:
        """Finalise the draft into a statement."""
        return Statement(self.clauses)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the clauses in order and return the final scope."""
        return write_clauses(self.clauses, scope, writer)


class Builder(Immutable):
    """An immutable sequence of clauses under construction.

    The builder is the fluent construction facade, not a syntax node: each method returns a
    new builder, `build()` finalises it into a `Statement`, and `as_draft()` gives the
    unbuilt body a `CALL` or `UNION` can hold. Building requires a complete query: the last
    clause must be `RETURN`, a write clause, or a `CALL` whose body does not return and
    which reports no status, and every name a variable reads must be bound at that position.
    """

    clauses: tuple[Clause, ...]

    __slots__ = ("clauses",)

    def __init__(self, clauses: tuple[Clause, ...] = ()) -> None:
        self.clauses = clauses
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(clauses={self.clauses!r})"

    def _validate(self) -> None:
        if not isinstance(self.clauses, tuple):
            raise DslError(f"A builder holds a tuple of clauses, not {type(self.clauses).__name__}.")

    def as_draft(self) -> QueryDraft:
        """Return the unbuilt body a `CALL` or `UNION` can hold."""
        return QueryDraft(self.clauses)

    def returning(self, *expressions: ProjectionInput) -> Builder:
        """Append a RETURN clause.

        A bare string becomes a variable name, a named pattern becomes its variable, an
        existing expression passes through unchanged, and any other supported Python value
        becomes a literal. Unlike ``with_``, a computed item needs no alias, because
        nothing after ``RETURN`` reads its name.
        """
        if not expressions:
            raise DslError("RETURN requires at least one projection item.")
        self._require_no_return("RETURN")
        clause = ReturnClause(tuple(_coerce_projection(expression) for expression in expressions))
        return Builder((*self.clauses, clause))

    def with_(self, *expressions: ProjectionInput) -> Builder:
        """Append a WITH clause.

        A bare string becomes a variable name. Any other projection item must be a variable,
        a raw item, or carry an alias through ``.alias()``, because the next query part needs
        a name for it.
        """
        if not expressions:
            raise DslError("WITH requires at least one projection item.")
        self._require_no_return("WITH")
        clause = WithClause(tuple(_coerce_projection(expression) for expression in expressions))
        return Builder((*self.clauses, clause))

    def match(self, *patterns: PatternElement) -> Builder:
        """Append a MATCH clause."""
        return self._with_pattern_clause(patterns, optional=False)

    def optional_match(self, *patterns: PatternElement) -> Builder:
        """Append an OPTIONAL MATCH clause."""
        return self._with_pattern_clause(patterns, optional=True)

    def vector_search(
        self,
        binding: str | Variable,
        index: str | Parameter,
        query: ExpressionInput,
        limit: ExpressionInput,
        where: ConditionInput | None = None,
        score: str | Variable | None = None,
    ) -> Builder:
        """Attach a vector-index SEARCH to the MATCH that immediately precedes it.

        ``binding`` is a node or relationship variable from that match, ``index`` is an
        index name or a parameter, and ``limit`` is required. ``where`` filters inside the
        search, unlike the match's own filter, which runs after it. ``score`` names the
        similarity column, readable by the match's filter and by later clauses but not
        inside the search. One match carries one search. The syntax needs Cypher 25 and
        Neo4j 2026.01.
        """
        owner = self._search_owner()
        search = VectorSearch(binding, index, query, limit, where, score)
        return Builder((*self.clauses[:-1], owner.with_search(search)))

    def fulltext_search(
        self,
        binding: str | Variable,
        index: str | Parameter,
        query: ExpressionInput,
        limit: ExpressionInput,
        analyzer: ExpressionInput | None = None,
        skip: ExpressionInput | None = None,
        score: str | Variable | None = None,
    ) -> Builder:
        """Attach a full-text-index SEARCH to the MATCH that immediately precedes it.

        ``binding`` is a node or relationship variable from that match, ``index`` is an
        index name or a parameter, and ``limit`` is required. ``analyzer`` adds
        ``WITH ANALYZER`` to the query, ``skip`` drops earlier results, and ``score`` names
        the relevance column, readable by the match's filter and by later clauses but not
        inside the search. A full-text search takes no filter of its own, so a filter
        belongs to the match. One match carries one search. The syntax needs Cypher 25 and
        Neo4j 2026.09.
        """
        owner = self._search_owner()
        search = FulltextSearch(binding, index, query, limit, analyzer, skip, score)
        return Builder((*self.clauses[:-1], owner.with_search(search)))

    def unwind(self, values: ExpressionInput, variable: Variable) -> Builder:
        """Append an UNWIND clause that binds one variable to each element."""
        self._require_no_return("UNWIND")
        return Builder((*self.clauses, UnwindClause(coerce_expression(values), variable)))

    def call(
        self,
        subquery: Builder | Statement | UnionSyntax,
        imports: tuple[str | Variable, ...] = (),
        import_all: bool = False,
        in_transactions: InTransactions | None = None,
    ) -> Builder:
        """Append a CALL clause that runs a nested query in its own scope.

        A body must stay a builder or a draft when standalone validation cannot resolve a
        name it reads, which can happen when it reads an import it does not declare and
        nothing in its own text accounts for that name. Pass named ``imports`` or
        ``import_all``, never both. For inner transactions, pass an ``InTransactions``
        modifier: the default ``InTransactions()`` renders the bare modifier,
        ``InTransactions(rows=...)`` adds ``OF ... ROWS``,
        ``InTransactions(concurrency=...)`` adds the concurrent form, ``on_error`` adds the
        failure policy and ``report_status`` binds the batch status after the call.

        Example:
            >>> from cypher_dsl import Configuration, match, name, node
            >>> person = node("Person", name="p")
            >>> movie = node("Movie", name="m")
            >>> body = match(movie).where(movie["title"] == person["favourite"]).returning(name("m"))
            >>> statement = match(person).call(body, imports=("p",)).returning(name("m"))
            >>> statement.build().render(Configuration(server_version="5.26")).cypher
            'MATCH (p:Person) CALL (p) { MATCH (m:Movie) WHERE m.title = p.favourite RETURN m } RETURN m'
        """
        return self._with_subquery_call(subquery, imports, import_all, False, in_transactions)

    def optional_call(
        self,
        subquery: Builder | Statement | UnionSyntax,
        imports: tuple[str | Variable, ...] = (),
        import_all: bool = False,
        in_transactions: InTransactions | None = None,
    ) -> Builder:
        """Append an OPTIONAL CALL clause that keeps a row without nested output.

        The import rules ``call`` states apply here too, and so do its transaction forms:
        ``InTransactions(rows=...)`` renders
        ``OPTIONAL CALL ... IN TRANSACTIONS OF 5 ROWS``. An outer row with no body output
        survives with null bindings for the exported names.
        """
        return self._with_subquery_call(subquery, imports, import_all, True, in_transactions)

    def call_procedure(self, procedure_name: str, *arguments: ExpressionInput) -> Builder:
        """Append a CALL clause that invokes a stored procedure."""
        return self._with_procedure_call(procedure_name, arguments, False)

    def optional_call_procedure(self, procedure_name: str, *arguments: ExpressionInput) -> Builder:
        """Append an OPTIONAL CALL clause that invokes a stored procedure."""
        return self._with_procedure_call(procedure_name, arguments, True)

    def yielding(self, *items: str | YieldItem) -> Builder:
        """Attach more YIELD items to the procedure call that immediately precedes them."""
        if not items:
            raise DslError("YIELD requires at least one item.")
        owner = self.clauses[-1] if self.clauses else None
        if not isinstance(owner, ProcedureCallClause):
            raise InvalidClauseOrderError("YIELD must immediately follow the procedure call it belongs to.")
        updated = ProcedureCallClause(
            owner.name,
            owner.arguments,
            owner.optional,
            (*owner.yields, *(coerce_yield(item) for item in items)),
            owner.predicate,
        )
        return Builder((*self.clauses[:-1], updated))

    def create(self, *patterns: PatternElement) -> Builder:
        """Append a CREATE clause."""
        self._require_no_return("CREATE")
        return Builder((*self.clauses, CreateClause(patterns)))

    def merge(self, pattern: PatternElement) -> Builder:
        """Append a MERGE clause."""
        self._require_no_return("MERGE")
        return Builder((*self.clauses, MergeClause(pattern)))

    def on_create(self, *updates: Update) -> Builder:
        """Attach an ON CREATE action to the merge that immediately precedes it."""
        return self._with_merge_action("ON CREATE", updates)

    def on_match(self, *updates: Update) -> Builder:
        """Attach an ON MATCH action to the merge that immediately precedes it."""
        return self._with_merge_action("ON MATCH", updates)

    def set_(self, *updates: Update) -> Builder:
        """Append a SET clause."""
        if not updates:
            raise DslError("SET requires at least one update.")
        return Builder((*self.clauses, SetClause(updates)))

    def remove(self, *targets: RemoveTarget) -> Builder:
        """Append a REMOVE clause."""
        if not targets:
            raise DslError("REMOVE requires at least one target.")
        return Builder((*self.clauses, RemoveClause(targets)))

    def delete(self, *targets: ExpressionInput) -> Builder:
        """Append a DELETE clause."""
        return self._with_delete(targets, False)

    def detach_delete(self, *targets: ExpressionInput) -> Builder:
        """Append a DETACH DELETE clause."""
        return self._with_delete(targets, True)

    def where(self, condition: ConditionInput) -> Builder:
        """Attach a filter to the clause that immediately precedes it."""
        if not self.clauses:
            raise DslError("WHERE needs a MATCH, WITH or procedure call to filter.")
        owner = self.clauses[-1]
        if isinstance(owner, ReturnClause):
            raise InvalidClauseOrderError("WHERE must precede RETURN in a statement.")
        if isinstance(owner, ProcedureCallClause) and not owner.yields:
            raise DslError("A CALL predicate filters YIELD output. Pass the yield items before the predicate.")
        if not isinstance(owner, (MatchClause, WithClause, ProcedureCallClause)):
            raise InvalidClauseOrderError(
                f"WHERE must follow a MATCH, WITH or procedure call, not {type(owner).__name__}."
            )
        updated = owner.with_where(coerce_condition(condition))
        return Builder((*self.clauses[:-1], updated))

    def distinct(self) -> Builder:
        """Mark the current projection as distinct."""
        if not self.clauses:
            raise DslError("DISTINCT needs a WITH or RETURN projection to modify.")
        owner = self.clauses[-1]
        if not isinstance(owner, ProjectionClause):
            raise DslError(f"DISTINCT modifies a WITH or RETURN projection, not {type(owner).__name__}.")
        clause = _rebuild_projection(
            owner,
            distinct=True,
            group_by=owner.group_by,
            group_all=owner.group_all,
            order_by=owner.order_by,
            skip=owner.skip,
            limit=owner.limit,
        )
        return Builder((*self.clauses[:-1], clause))

    def group_by(self, *keys: ExpressionInput) -> Builder:
        """Add explicit grouping keys to the current projection.

        Grouping needs Neo4j 2026.07 and Cypher 25, so a statement that uses it selects the
        ``CYPHER 25`` prefix under ``Language.AUTO``. A bare string is a variable name.
        Repeated calls append keys. ``group_by`` and ``group_by_all`` are mutually exclusive
        on one projection.
        """
        if not keys:
            raise DslError(
                "GROUP BY requires at least one key. "
                "Use group_by_all() to group by every non-aggregating projection item."
            )
        owner = self._projection_owner("GROUP BY")
        if owner.group_all:
            raise DslError(
                "GROUP BY ALL already groups by every non-aggregating projection item. "
                "Use group_by() or group_by_all(), not both."
            )
        coerced = tuple(_coerce_modifier_item(key) for key in keys)
        clause = _rebuild_projection(
            owner,
            distinct=owner.distinct,
            group_by=(*owner.group_by, *coerced),
            group_all=owner.group_all,
            order_by=owner.order_by,
            skip=owner.skip,
            limit=owner.limit,
        )
        return Builder((*self.clauses[:-1], clause))

    def group_by_all(self) -> Builder:
        """Mark every non-aggregating projection item as a grouping key.

        ``GROUP BY ALL`` has the same Neo4j 2026.07 and Cypher 25 floor as ``group_by``.
        It takes no keys and cannot be combined with ``group_by`` on one projection.
        """
        owner = self._projection_owner("GROUP BY ALL")
        if owner.group_by:
            raise DslError("GROUP BY already names its keys. Use group_by() or group_by_all(), not both.")
        clause = _rebuild_projection(
            owner,
            distinct=owner.distinct,
            group_by=owner.group_by,
            group_all=True,
            order_by=owner.order_by,
            skip=owner.skip,
            limit=owner.limit,
        )
        return Builder((*self.clauses[:-1], clause))

    def order_by(self, *items: ExpressionInput | SortItem) -> Builder:
        """Add ordering items to the current projection."""
        if not items:
            raise DslError("ORDER BY requires at least one item.")
        owner = self._projection_owner("ORDER BY")
        coerced = tuple(item if isinstance(item, SortItem) else _coerce_modifier_item(item) for item in items)
        clause = _rebuild_projection(
            owner,
            distinct=owner.distinct,
            group_by=owner.group_by,
            group_all=owner.group_all,
            order_by=(*owner.order_by, *coerced),
            skip=owner.skip,
            limit=owner.limit,
        )
        return Builder((*self.clauses[:-1], clause))

    def skip(self, value: int | Expression) -> Builder:
        """Carry a SKIP value on the current projection."""
        owner = self._projection_owner("SKIP")
        if owner.skip is not None:
            raise DslError("SKIP is already set on this projection. A statement has one SKIP position.")
        clause = _rebuild_projection(
            owner,
            distinct=owner.distinct,
            group_by=owner.group_by,
            group_all=owner.group_all,
            order_by=owner.order_by,
            skip=coerce_expression(value),
            limit=owner.limit,
        )
        return Builder((*self.clauses[:-1], clause))

    def limit(self, value: int | Expression) -> Builder:
        """Carry a LIMIT value on the current projection."""
        owner = self._projection_owner("LIMIT")
        if owner.limit is not None:
            raise DslError("LIMIT is already set on this projection. A statement has one LIMIT position.")
        clause = _rebuild_projection(
            owner,
            distinct=owner.distinct,
            group_by=owner.group_by,
            group_all=owner.group_all,
            order_by=owner.order_by,
            skip=owner.skip,
            limit=coerce_expression(value),
        )
        return Builder((*self.clauses[:-1], clause))

    def build(self) -> Statement:
        """Finalise the builder into a statement and compile its fragment.

        Returns:
            A `Statement` that holds the completed fragment, its requirements and a
            binding snapshot.

        Raises:
            DslError: If the clauses are empty, the last clause cannot end a statement, a
                name is read before it is bound, or two bindings for one parameter name
                conflict.
        """
        return Statement(self.clauses)

    def _with_subquery_call(
        self,
        subquery: Builder | Statement | UnionSyntax,
        imports: tuple[str | Variable, ...],
        import_all: bool,
        optional: bool,
        in_transactions: InTransactions | None,
    ) -> Builder:
        self._require_no_return("CALL")
        clause = SubqueryCallClause(
            subquery,
            _coerce_imports(imports),
            import_all,
            optional,
            in_transactions,
        )
        return Builder((*self.clauses, clause))

    def _with_procedure_call(
        self, procedure_name: str, arguments: tuple[ExpressionInput, ...], optional: bool
    ) -> Builder:
        self._require_no_return("CALL")
        clause = ProcedureCallClause(
            tuple(procedure_name.split(".")),
            tuple(coerce_expression(argument) for argument in arguments),
            optional,
        )
        return Builder((*self.clauses, clause))

    def _with_merge_action(self, keyword: str, updates: tuple[Update, ...]) -> Builder:
        if not updates:
            raise DslError(f"{keyword} requires at least one update.")
        owner = self.clauses[-1] if self.clauses else None
        if not isinstance(owner, MergeClause):
            raise InvalidClauseOrderError(f"{keyword} must immediately follow the MERGE clause it belongs to.")
        return Builder((*self.clauses[:-1], owner.with_action(MergeAction(keyword, updates))))

    def _with_delete(self, targets: tuple[ExpressionInput, ...], detach: bool) -> Builder:
        keyword = "DETACH DELETE" if detach else "DELETE"
        if not targets:
            raise DslError(f"{keyword} requires at least one target.")
        coerced = tuple(coerce_expression(target) for target in targets)
        return Builder((*self.clauses, DeleteClause(cast("tuple[Variable, ...]", coerced), detach)))

    def _projection_owner(self, keyword: str) -> ProjectionClause:
        owner = self.clauses[-1] if self.clauses else None
        if not isinstance(owner, ProjectionClause):
            raise DslError(f"{keyword} modifies a WITH or RETURN projection, not {type(owner).__name__}.")
        return owner

    def _search_owner(self) -> MatchClause:
        owner = self.clauses[-1] if self.clauses else None
        if not isinstance(owner, MatchClause):
            raise InvalidClauseOrderError("SEARCH must follow the MATCH or OPTIONAL MATCH it belongs to.")
        return owner

    def _require_no_return(self, keyword: str) -> None:
        if any(isinstance(clause, ReturnClause) for clause in self.clauses):
            raise InvalidClauseOrderError(f"{keyword} cannot follow RETURN; RETURN must be the final clause.")

    def _with_pattern_clause(self, patterns: tuple[PatternElement, ...], optional: bool) -> Builder:
        if not patterns:
            raise DslError("MATCH requires at least one pattern.")
        self._require_no_return("MATCH")
        clause = MatchClause(GraphPattern(patterns), optional)
        return Builder((*self.clauses, clause))


def _coerce_projection(value: ProjectionInput) -> Expression:
    if isinstance(value, str):
        return Variable(SymbolicName(value))
    if isinstance(value, Expression):
        return value
    if isinstance(value, NamedExpression):
        return value.as_expression()
    return lit(value)


def _coerce_modifier_item(value: ExpressionInput) -> Expression:
    """Turn an ordering or grouping input into an expression, keeping a bare string a variable name."""
    if isinstance(value, str):
        return Variable(SymbolicName(value))
    return coerce_expression(value)


def returning(*expressions: ProjectionInput) -> Builder:
    """
    Start a statement builder with a RETURN clause.

    A bare string is a variable name, a named pattern becomes its variable, and any other
    supported Python value becomes a literal. A top-level computed item needs no alias,
    because Neo4j names it implicitly. A RETURN that ends a CALL subquery must alias a
    computed item, because the enclosing query reads that name. Use ``with_`` when a later
    query part reads the projected names.

    Example:
        >>> from cypher_dsl import Configuration, lit, param, returning
        >>> statement = returning(lit(1).alias("one"), param("label", "Person"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'RETURN 1 AS one, $label'
    """
    return Builder().returning(*expressions)


def with_(*expressions: ProjectionInput) -> Builder:
    """
    Start a statement with a WITH projection that ends one query part and starts the next.

    Only the local names the projection lists are visible to the query part that follows.
    A name imported by an enclosing CALL stays visible, because the call fixes it rather
    than the local query part. A structured item needs an alias, because the next part
    reads the name rather than the expression. A bare string is already a variable name.

    Example:
        >>> from cypher_dsl import Configuration, lit, name, with_
        >>> statement = with_(lit(1).alias("one")).returning(name("one"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'WITH 1 AS one RETURN one'
    """
    return Builder().with_(*expressions)


StatementBuilder = Builder

__all__ = ["Builder", "StatementBuilder", "returning", "with_"]
