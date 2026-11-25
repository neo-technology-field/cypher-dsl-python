"""The ``UNWIND`` clause and its row-producing binding."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression, ExpressionInput, require_operand
from cypher_dsl.expressions.functions import Asterisk
from cypher_dsl.expressions.values import Variable
from cypher_dsl.fragment import Name, Text, concat

if TYPE_CHECKING:
    from cypher_dsl.builder import Builder
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class UnwindClause(Clause):
    """An UNWIND clause holding the collection expression and the variable each row binds.

    The variable is bound for the clauses that follow, and the clause does not finalise a
    statement. The source must be an expression, and an asterisk is rejected.
    """

    values: Expression
    variable: Variable

    __slots__ = ("values", "variable")

    def __init__(self, values: Expression, variable: Variable) -> None:
        self.values = values
        self.variable = variable
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(values={self.values!r}, variable={self.variable!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the source expression, then the bound variable."""
        return (self.values, self.variable)

    def _validate(self) -> None:
        if not isinstance(self.values, Expression):
            raise DslError(f"UNWIND needs an expression to unwind, not {type(self.values).__name__}.")
        if isinstance(self.values, Asterisk):
            raise DslError("UNWIND needs a collection expression, not an asterisk.")
        require_operand(self.values)
        if not isinstance(self.variable, Variable):
            raise DslError(
                f"UNWIND needs a variable target, not {type(self.variable).__name__}. "
                "Use name() for the variable each row is bound to."
            )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the source under the incoming scope, then bind the alias in the output."""
        inner = writer.child()
        self.values.build_cypher(scope, inner)
        writer.append(concat(Text("UNWIND "), inner.finish(), Text(" AS "), Name(self.variable.symbol.value)))
        return scope.with_bound((self.variable.symbol.value,))


def unwind(values: ExpressionInput, variable: Variable) -> Builder:
    """
    Start a statement with an UNWIND clause that turns a collection into rows.

    Each element binds the variable for the clauses that follow. The source is an operand
    expression, so an alias or an asterisk is rejected. A parameter is accepted and its
    value need not be a list. The clause does not finalise a statement, and ``WHERE`` is
    not part of it: project the row variable through ``WITH`` first.

    Example:
        >>> from cypher_dsl import Configuration, name, param, unwind
        >>> statement = unwind(param("rows"), name("item")).returning(name("item"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'UNWIND $rows AS item RETURN item'
    """
    from cypher_dsl.builder import Builder

    return Builder().unwind(values, variable)


__all__ = ["UnwindClause", "unwind"]
