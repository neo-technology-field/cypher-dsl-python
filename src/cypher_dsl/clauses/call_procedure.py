"""The procedure CALL clause with its YIELD items and filter."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
from cypher_dsl.clauses.where import Where
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression, ExpressionInput, require_operand
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.expressions.values import AliasedExpression, SymbolicName, Variable, validate_name
from cypher_dsl.fragment import Indented, Line, Name, Text, concat, join, listed
from cypher_dsl.literals import quote_function_segment

if TYPE_CHECKING:
    from cypher_dsl.builder import Builder
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope

YieldItem = Variable | AliasedExpression


class ProcedureCallClause(Clause):
    """A CALL of a stored procedure that binds the columns it yields."""

    name: tuple[str, ...]
    arguments: tuple[Expression, ...]
    optional: bool
    yields: tuple[YieldItem, ...]
    predicate: Condition | None

    __slots__ = ("name", "arguments", "optional", "yields", "predicate")

    def __init__(
        self,
        name: tuple[str, ...],
        arguments: tuple[Expression, ...],
        optional: bool,
        yields: tuple[YieldItem, ...] = (),
        predicate: Condition | None = None,
    ) -> None:
        self.name = name
        self.arguments = arguments
        self.optional = optional
        self.yields = yields
        self.predicate = predicate
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(name={self.name!r}, arguments={self.arguments!r}, optional={self.optional!r}, "
            f"yields={self.yields!r}, predicate={self.predicate!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the arguments, the yields, then the filter when present."""
        present = (*self.arguments, *self.yields, self.predicate)
        return tuple(child for child in present if child is not None)

    def _validate(self) -> None:
        if not isinstance(self.name, tuple) or any(not isinstance(segment, str) for segment in self.name):
            raise DslError(
                f"CALL needs a procedure name as a tuple of string segments, not {type(self.name).__name__}."
            )
        if not self.name:
            raise DslError("CALL needs a procedure name with at least one segment.")
        for segment in self.name:
            validate_name(segment)
        if not isinstance(self.optional, bool):
            raise DslError(f"optional is a boolean choice, not {type(self.optional).__name__}.")
        if not isinstance(self.arguments, tuple):
            raise DslError(f"CALL arguments must be a tuple, not {type(self.arguments).__name__}.")
        if not isinstance(self.yields, tuple):
            raise DslError(f"CALL yields must be a tuple, not {type(self.yields).__name__}.")
        for argument in self.arguments:
            if not isinstance(argument, Expression):
                raise DslError(f"CALL arguments need expressions, not {type(argument).__name__}.")
            require_operand(argument)
        seen: set[str] = set()
        for item in self.yields:
            binding = _yield_binding(item)
            if binding in seen:
                raise DslError(f"CALL YIELD already binds {binding!r}. Give each yielded column a distinct name.")
            seen.add(binding)
        if self.predicate is None:
            return
        if not self.yields:
            raise DslError("A CALL predicate filters YIELD output. Pass the yield items before the predicate.")
        if not isinstance(self.predicate, Condition):
            raise DslError(f"CALL predicate needs a predicate, not {type(self.predicate).__name__}.")
        require_operand(self.predicate)

    def with_where(self, predicate: Condition) -> ProcedureCallClause:
        """Return a copy whose single filter also requires the predicate."""
        combined = predicate if self.predicate is None else self.predicate & predicate
        return ProcedureCallClause(self.name, self.arguments, self.optional, self.yields, combined)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        if self.optional:
            writer.state.require("OPTIONAL CALL", (5, 24))
        inner = writer.child()
        header = Text(f"{self._keyword()} {self._name()}(")
        inner.append(concat(header, join(self._arguments(scope, writer), Text(", ")), Text(")")))
        output = scope
        if self.yields:
            self._require_fresh_yields(scope)
            output = scope.declare(item_binding(item) for item in self.yields)
            inner.append(listed(" YIELD ", [_yield_fragment(item) for item in self.yields]))
        if self.predicate is not None:
            filtered = writer.child()
            Where(self.predicate).build_cypher(output, filtered)
            inner.append(Indented(concat(Line(), filtered.finish())))
        writer.append(inner.finish())
        return output

    def _keyword(self) -> str:
        return "OPTIONAL CALL" if self.optional else "CALL"

    def _name(self) -> str:
        return ".".join(quote_function_segment(segment) for segment in self.name)

    def _arguments(self, scope: Scope, writer: CypherWriter) -> tuple[CypherFragment, ...]:
        """Write the arguments under the incoming scope, before any yield is bound."""
        fragments: list[CypherFragment] = []
        for argument in self.arguments:
            inner = writer.child()
            argument.build_cypher(scope, inner)
            fragments.append(inner.finish())
        return tuple(fragments)

    def _require_fresh_yields(self, scope: Scope) -> None:
        held = set(scope.visible())
        for item in self.yields:
            binding = item_binding(item)
            if binding in held:
                raise DslError(
                    f"CALL YIELD binds {binding!r}, which the outer query already holds. "
                    "Rename the yielded item so the outer scope keeps one binding."
                )

    def finalises_statement(self) -> bool:
        """Return True when the call binds nothing, because such a call needs no RETURN."""
        return not self.yields


def item_binding(item: YieldItem) -> str:
    """Return the name a yield item binds, the alias when it has one."""
    if isinstance(item, AliasedExpression):
        return item.alias_name.value
    return item.symbol.value


def _yield_binding(item: object) -> str:
    """Return the binding a yield item declares, rejecting an item that declares none."""
    if isinstance(item, Variable):
        return item.symbol.value
    if isinstance(item, AliasedExpression):
        if not isinstance(item.expression, Variable):
            raise DslError(
                f"CALL YIELD aliases a variable, not {type(item.expression).__name__}. Alias a plain name()."
            )
        return item.alias_name.value
    raise DslError(f"CALL YIELD takes a variable or an aliased variable, not {type(item).__name__}.")


def _yield_fragment(item: YieldItem) -> CypherFragment:
    """Write one yield item as a declaration, never as a read of a bound name."""
    if isinstance(item, AliasedExpression):
        column = cast("Variable", item.expression)
        return concat(Name(column.symbol.value), Text(" AS "), Name(item.alias_name.value))
    return Name(item.symbol.value)


def coerce_yield(item: str | YieldItem) -> YieldItem:
    """Turn one yield input into a variable declaration, keeping an alias."""
    if isinstance(item, str):
        validate_name(item)
        return Variable(SymbolicName(item))
    if isinstance(item, (Variable, AliasedExpression)):
        return item
    raise DslError(f"CALL YIELD takes a name, a variable or an aliased variable, not {type(item).__name__}.")


def call_procedure(procedure_name: str, *arguments: ExpressionInput) -> Builder:
    """
    Start a builder with a CALL clause that invokes a stored procedure.

    The name is one dot-qualified string, split at construction. ``yielding`` names the
    output columns the following clauses read. A standalone call without yield items
    finalises the statement on its own, and the server returns every column the procedure
    yields.

    Example:
        >>> from cypher_dsl import Configuration, call_procedure
        >>> statement = call_procedure("db.propertyKeys").yielding("propertyKey").returning("propertyKey")
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'CALL db.propertyKeys() YIELD propertyKey RETURN propertyKey'
    """
    from cypher_dsl.builder import Builder

    return Builder().call_procedure(procedure_name, *arguments)


def optional_call_procedure(procedure_name: str, *arguments: ExpressionInput) -> Builder:
    """
    Start a builder with an OPTIONAL CALL clause that invokes a stored procedure.

    It renders ``OPTIONAL CALL``. The explicitly yielded names are null on a row that
    receives no procedure output, the same way ``OPTIONAL MATCH`` keeps a row without a
    match.

    Example:
        >>> from cypher_dsl import Configuration, optional_call_procedure
        >>> statement = optional_call_procedure("db.propertyKeys").yielding("propertyKey").returning("propertyKey")
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'OPTIONAL CALL db.propertyKeys() YIELD propertyKey RETURN propertyKey'
    """
    from cypher_dsl.builder import Builder

    return Builder().optional_call_procedure(procedure_name, *arguments)


__all__ = [
    "ProcedureCallClause",
    "YieldItem",
    "call_procedure",
    "coerce_yield",
    "item_binding",
    "optional_call_procedure",
]
