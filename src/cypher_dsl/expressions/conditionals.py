"""The searched CASE expression and its branches."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import (
    ConditionInput,
    Expression,
    ExpressionInput,
    coerce_condition,
    coerce_expression,
    require_operand,
)
from cypher_dsl.expressions.functions import Asterisk
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.fragment import Text, concat

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope


class CaseWhen(AstNode):
    """One WHEN/THEN branch of a CASE expression."""

    condition: Condition
    value: Expression

    __slots__ = ("condition", "value")

    def __init__(self, condition: Condition, value: Expression) -> None:
        self.condition = condition
        self.value = value
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(condition={self.condition!r}, value={self.value!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the condition, then the value."""
        return (self.condition, self.value)

    def _validate(self) -> None:
        if not isinstance(self.condition, Condition):
            raise DslError(
                f"A CASE branch condition must be a predicate, not {type(self.condition).__name__}. "
                "Build a predicate with the DSL operators, or wrap a boolean value with condition()."
            )
        if not isinstance(self.value, Expression):
            raise DslError(f"A CASE branch needs an expression as its value, not {type(self.value).__name__}.")
        if isinstance(self.value, Asterisk):
            raise DslError("A CASE branch value cannot be an asterisk. Project a value instead.")
        require_operand(self.value)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        condition = writer.child()
        self.condition.build_cypher(scope, condition)
        value = writer.child()
        self.value.build_cypher(scope, value)
        writer.append(concat(Text("WHEN "), condition.finish(), Text(" THEN "), value.finish()))
        return scope


class Case(Expression):
    """Choose the value of the first branch whose condition holds."""

    branches: tuple[CaseWhen, ...]
    else_: Expression | None

    __slots__ = ("branches", "else_")

    def __init__(self, branches: tuple[CaseWhen, ...], else_: Expression | None = None) -> None:
        self.branches = branches
        self.else_ = else_
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(branches={self.branches!r}, else_={self.else_!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the branches in order, then the fallback when present."""
        present = (*self.branches, self.else_)
        return tuple(child for child in present if child is not None)

    def _validate(self) -> None:
        if not isinstance(self.branches, tuple):
            raise DslError(f"CASE branches must be a tuple, not {type(self.branches).__name__}.")
        if not self.branches:
            raise DslError("A CASE expression needs at least one WHEN ... THEN branch.")
        for branch in self.branches:
            if not isinstance(branch, CaseWhen):
                raise DslError(f"A CASE branch must be a CaseWhen built with case_when(), not {type(branch).__name__}.")
        if self.else_ is None:
            return
        if not isinstance(self.else_, Expression):
            raise DslError(f"A CASE fallback must be an expression or None, not {type(self.else_).__name__}.")
        if isinstance(self.else_, Asterisk):
            raise DslError("A CASE fallback cannot be an asterisk. Project a value instead.")
        require_operand(self.else_)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        parts: list[CypherFragment] = [Text("CASE")]
        for branch in self.branches:
            inner = writer.child()
            branch.build_cypher(scope, inner)
            parts.extend((Text(" "), inner.finish()))
        if self.else_ is not None:
            inner = writer.child()
            self.else_.build_cypher(scope, inner)
            parts.extend((Text(" ELSE "), inner.finish()))
        parts.append(Text(" END"))
        writer.append(concat(*parts))
        return scope


def case_when(condition: ConditionInput, value: ExpressionInput) -> CaseWhen:
    """
    Build one WHEN/THEN branch, rejecting a non-boolean literal predicate.

    Example:
        >>> from cypher_dsl import Configuration, case, case_when, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(case(case_when(person["age"] < 18, "minor")).alias("band"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) RETURN CASE WHEN p.age < 18 THEN 'minor' END AS band"
    """
    return CaseWhen(coerce_condition(condition), coerce_expression(value))


def case(*branches: CaseWhen, else_: ExpressionInput | None = None) -> Case:
    """Build a searched CASE expression from branches in test order.

    Only the searched form is built. The form that compares one operand against each
    ``WHEN`` is refused, and `raw` builds it. The branches and the fallback are expressions
    read in the enclosing scope.

    Example:
        >>> from cypher_dsl import Configuration, case, case_when, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(case(case_when(person["age"] < 18, "minor"), else_="adult"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        "MATCH (p:Person) RETURN CASE WHEN p.age < 18 THEN 'minor' ELSE 'adult' END"
    """
    return Case(branches=branches, else_=None if else_ is None else coerce_expression(else_))


__all__ = ["Case", "CaseWhen", "case", "case_when"]
