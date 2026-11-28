"""The one clause walk shared by statements and nested bodies."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.clauses.base import Clause
from cypher_dsl.clauses.return_ import ReturnClause
from cypher_dsl.errors import DslError, InvalidClauseOrderError
from cypher_dsl.fragment import CypherWriter, Group, Line

if TYPE_CHECKING:
    from cypher_dsl.scope import Scope


def require_clause_sequence(clauses: tuple[Clause, ...]) -> None:
    """
    Reject a clause tuple that is not clauses or that puts RETURN anywhere but last.

    The root statement and every nested body share this rule, so an attached body cannot
    accept a sequence the root refuses. Completion stays the caller's rule: a root
    statement must end in a finalising clause, while a nested body has its own ending
    rules.
    """
    for clause in clauses:
        if not isinstance(clause, Clause):
            raise DslError(f"A statement holds clauses, not {type(clause).__name__}.")
    if any(isinstance(clause, ReturnClause) for clause in clauses[:-1]):
        raise InvalidClauseOrderError("RETURN must be the final clause and can appear only once in a statement.")


def write_clauses(clauses: tuple[Clause, ...], scope: Scope, writer: CypherWriter) -> Scope:
    """Write clauses in order, join them with layout breaks, and return the scope they leave."""
    # A nested clause body is its own write scope, so it starts without the enclosing pattern's context.
    body = CypherWriter(writer.state)
    for index, clause in enumerate(clauses):
        if index:
            body.append(Line())
        frame = CypherWriter(writer.state, collects=bool(scope.read_only_outer))
        clause_scope = clause.build_cypher(scope, frame)
        scope = clause.localise_reads(clause_scope, frame.reads)
        body.append(frame.finish())
    writer.append(Group(body.finish()))
    return scope


__all__ = ["require_clause_sequence", "write_clauses"]
