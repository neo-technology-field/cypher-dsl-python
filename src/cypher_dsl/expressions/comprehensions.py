"""List comprehensions, folds and quantified list predicates with local bindings."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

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
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.expressions.values import Variable
from cypher_dsl.fragment import Name, Text, concat
from cypher_dsl.patterns.nodes import PatternElement

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope

_QUANTIFIERS = ("all", "any", "none", "single")


def _require_variable(value: object, construct: str, role: str) -> None:
    """Reject a binding position that does not hold a variable."""
    if not isinstance(value, Variable):
        raise DslError(
            f"{construct} needs a variable as the {role}, not {type(value).__name__}. Use name() for the bound name."
        )


class ListComprehension(Expression):
    """Build a list from the elements of another list that pass an optional filter."""

    variable: Variable
    list: Expression
    where: Condition | None
    result: Expression | None

    __slots__ = ("variable", "list", "where", "result")

    def __init__(
        self,
        variable: Variable,
        list: Expression,
        where: Condition | None = None,
        result: Expression | None = None,
    ) -> None:
        self.variable = variable
        self.list = list
        self.where = where
        self.result = result
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(variable={self.variable!r}, list={self.list!r}, where={self.where!r}, "
            f"result={self.result!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the variable, the source list, the filter and the result, skipping absent parts."""
        present = (self.variable, self.list, self.where, self.result)
        return tuple(child for child in present if child is not None)

    def _validate(self) -> None:
        _require_variable(self.variable, "A list comprehension", "iterated element")
        if not isinstance(self.list, Expression):
            raise DslError(f"A list comprehension needs an expression to iterate, not {type(self.list).__name__}.")
        require_operand(self.list)
        _reject_invalid_filter(self.where, "A list comprehension predicate")
        if self.result is None:
            return
        if not isinstance(self.result, Expression):
            raise DslError(f"A list comprehension needs an expression as the result, not {type(self.result).__name__}.")
        require_operand(self.result)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        parts: list[CypherFragment] = [Text("["), Name(self.variable.symbol.value), Text(" IN ")]
        source = writer.child()
        self.list.build_cypher(scope, source)
        parts.append(source.finish())
        local = scope.with_locals((self.variable.symbol.value,))
        if self.where is not None:
            filter_ = writer.isolated()
            self.where.build_cypher(local, filter_)
            parts.extend((Text(" WHERE "), filter_.finish()))
        if self.result is not None:
            result = writer.isolated()
            self.result.build_cypher(local, result)
            parts.extend((Text(" | "), result.finish()))
        parts.append(Text("]"))
        writer.append(concat(*parts))
        return scope


class PatternComprehension(Expression):
    """Build a list by projecting a result for each match of a pattern."""

    pattern: PatternElement
    result: Expression
    where: Condition | None

    __slots__ = ("pattern", "result", "where")

    def __init__(self, pattern: PatternElement, result: Expression, where: Condition | None = None) -> None:
        self.pattern = pattern
        self.result = result
        self.where = where
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(pattern={self.pattern!r}, result={self.result!r}, where={self.where!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the pattern, optional predicate and result in render order."""
        return (self.pattern, self.result) if self.where is None else (self.pattern, self.where, self.result)

    def _validate(self) -> None:
        if not isinstance(self.pattern, PatternElement):
            raise DslError(f"A pattern comprehension needs a pattern element, not {type(self.pattern).__name__}.")
        if not isinstance(self.result, Expression):
            raise DslError(
                f"A pattern comprehension needs an expression as the result, not {type(self.result).__name__}."
            )
        require_operand(self.result)
        _reject_invalid_filter(self.where, "A pattern comprehension predicate")

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        readable = frozenset(scope.visible()).union(scope.carried.difference(scope.masked))
        names = tuple(name for name in self.pattern.declared_names() if name not in readable)
        local = scope.with_locals(names)
        inner = writer.isolated()
        inner.text("[")
        self.pattern.build_cypher(local, inner)
        if self.where is not None:
            inner.text(" WHERE ")
            self.where.build_cypher(local, inner)
        inner.text(" | ")
        self.result.build_cypher(local, inner)
        inner.text("]")
        writer.append(inner.finish())
        return scope


class ReduceExpression(Expression):
    """Fold a list into one value, binding the accumulator and the element inside the fold."""

    accumulator: Variable
    initial: Expression
    variable: Variable
    list: Expression
    expression: Expression

    __slots__ = ("accumulator", "initial", "variable", "list", "expression")

    def __init__(
        self,
        accumulator: Variable,
        initial: Expression,
        variable: Variable,
        list: Expression,
        expression: Expression,
    ) -> None:
        self.accumulator = accumulator
        self.initial = initial
        self.variable = variable
        self.list = list
        self.expression = expression
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(accumulator={self.accumulator!r}, initial={self.initial!r}, "
            f"variable={self.variable!r}, list={self.list!r}, expression={self.expression!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the accumulator, the initial value, the element variable, the list and the expression."""
        return (self.accumulator, self.initial, self.variable, self.list, self.expression)

    def _validate(self) -> None:
        _require_variable(self.accumulator, "reduce()", "accumulator")
        _require_variable(self.variable, "reduce()", "iterated element")
        for role, value in (
            ("initial value", self.initial),
            ("iterated list", self.list),
            ("combining expression", self.expression),
        ):
            if not isinstance(value, Expression):
                raise DslError(f"reduce() needs an expression as the {role}, not {type(value).__name__}.")
            require_operand(value)
        if self.accumulator.symbol.value == self.variable.symbol.value:
            raise DslError(
                f"reduce() binds {self.accumulator.symbol.value!r} as both the accumulator and the "
                "iterated element. Bind two different names."
            )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        parts: list[CypherFragment] = [
            Text("reduce("),
            Name(self.accumulator.symbol.value),
            Text(" = "),
        ]
        initial = writer.child()
        self.initial.build_cypher(scope, initial)
        parts.extend((initial.finish(), Text(", "), Name(self.variable.symbol.value), Text(" IN ")))
        source = writer.child()
        self.list.build_cypher(scope, source)
        parts.append(source.finish())
        local = scope.with_locals((self.accumulator.symbol.value, self.variable.symbol.value))
        combining = writer.isolated()
        self.expression.build_cypher(local, combining)
        parts.extend((Text(" | "), combining.finish(), Text(")")))
        writer.append(concat(*parts))
        return scope


class QuantifiedListPredicate(Condition):
    """Test how many elements of a list satisfy a condition."""

    quantifier: Literal["all", "any", "none", "single"]
    variable: Variable
    list: Expression
    where: Condition

    __slots__ = ("quantifier", "variable", "list", "where")

    def __init__(
        self,
        quantifier: Literal["all", "any", "none", "single"],
        variable: Variable,
        list: Expression,
        where: Condition,
    ) -> None:
        self.quantifier = quantifier
        self.variable = variable
        self.list = list
        self.where = where
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(quantifier={self.quantifier!r}, variable={self.variable!r}, "
            f"list={self.list!r}, where={self.where!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the element variable, the list and the predicate."""
        return (self.variable, self.list, self.where)

    def _validate(self) -> None:
        if self.quantifier not in _QUANTIFIERS:
            raise DslError(f"{self.quantifier!r} is not a list quantifier. Use all, any, none or single.")
        construct = f"{self.quantifier}()"
        _require_variable(self.variable, construct, "iterated element")
        if not isinstance(self.list, Expression):
            raise DslError(f"{construct} needs an expression to iterate, not {type(self.list).__name__}.")
        require_operand(self.list)
        if not isinstance(self.where, Condition):
            raise DslError(
                f"{construct} needs a condition after WHERE, not {type(self.where).__name__}. "
                "Combine comparisons with the DSL operators, or wrap a value with condition()."
            )

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        parts: list[CypherFragment] = [
            Text(f"{self.quantifier}("),
            Name(self.variable.symbol.value),
            Text(" IN "),
        ]
        source = writer.child()
        self.list.build_cypher(scope, source)
        parts.append(source.finish())
        local = scope.with_locals((self.variable.symbol.value,))
        condition = writer.isolated()
        self.where.build_cypher(local, condition)
        parts.extend((Text(" WHERE "), condition.finish(), Text(")")))
        writer.append(concat(*parts))
        return scope


def _reject_invalid_filter(value: Condition | None, role: str) -> None:
    if value is not None and not isinstance(value, Condition):
        raise DslError(
            f"{role} must be a condition, not {type(value).__name__}. "
            "Combine comparisons with the DSL operators, or wrap a value with condition()."
        )


def list_comprehension(
    variable: Variable,
    list: ExpressionInput,
    where: ConditionInput | None = None,
    result: ExpressionInput | None = None,
) -> ListComprehension:
    """Build ``[variable IN list WHERE p | e]`` with the predicate and mapping optional.

    The source list is read in the enclosing scope. The element variable is visible only in
    ``where`` and ``result``, so a name of the same spelling outside the expression refers
    to the outer binding. Without ``result`` the kept element is the value.

    Example:
        >>> from cypher_dsl import Configuration, list_comprehension, match, name, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(list_comprehension(name("x"), person["xs"], result=name("x")))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) RETURN [x IN p.xs | x]'
    """
    return ListComprehension(
        variable=variable,
        list=coerce_expression(list),
        where=None if where is None else coerce_condition(where),
        result=None if result is None else coerce_expression(result),
    )


def pattern_comprehension(
    pattern: PatternElement, result: ExpressionInput, where: ConditionInput | None = None
) -> PatternComprehension:
    """Build ``[pattern WHERE predicate | result]`` with an optional predicate.

    The pattern, the predicate and the result are read in the enclosing scope. Each name
    the pattern declares that the enclosing scope does not already bind is visible only
    inside the expression, and the expression contributes no reads to the clause that
    holds it.

    Example:
        >>> from cypher_dsl import Configuration, match, node, pattern_comprehension
        >>> person = node("Person", name="p")
        >>> team = node("Team", name="t")
        >>> statement = match(person).returning(
        ...     pattern_comprehension(person.relationship_to(team, "MEMBER_OF"), team["name"])
        ... )
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) RETURN [(p:Person)-[:MEMBER_OF]->(t:Team) | t.`name`]'
    """
    return PatternComprehension(
        pattern=pattern,
        result=coerce_expression(result),
        where=None if where is None else coerce_condition(where),
    )


def reduce(
    accumulator: Variable,
    initial: ExpressionInput,
    variable: Variable,
    list: ExpressionInput,
    expression: ExpressionInput,
) -> ReduceExpression:
    """
    Build ``reduce(accumulator = initial, variable IN list | expression)``.

    ``initial`` and ``list`` are read in the enclosing scope. The accumulator and the
    element variable are visible only in ``expression``, and they must differ from each
    other.

    Example:
        >>> from cypher_dsl import Configuration, match, name, node, reduce
        >>> person = node("Person", name="p")
        >>> total = reduce(name("total"), 0, name("rating"), person["ratings"], name("total") + name("rating"))
        >>> statement = match(person).returning(total.alias("rating_total"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) RETURN reduce(total = 0, rating IN p.ratings | total + rating) AS rating_total'
    """
    return ReduceExpression(
        accumulator=accumulator,
        initial=coerce_expression(initial),
        variable=variable,
        list=coerce_expression(list),
        expression=coerce_expression(expression),
    )


def all_(variable: Variable, list: ExpressionInput, where: ConditionInput) -> QuantifiedListPredicate:
    """
    Test whether every element of the list satisfies the condition.

    Example:
        >>> from cypher_dsl import Configuration, all_, match, name, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(all_(name("r"), person["ratings"], name("r") >= 4)).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE all(r IN p.ratings WHERE r >= 4) RETURN p'
    """
    return QuantifiedListPredicate("all", variable, coerce_expression(list), coerce_condition(where))


def any_(variable: Variable, list: ExpressionInput, where: ConditionInput) -> QuantifiedListPredicate:
    """
    Test whether at least one element of the list satisfies the condition.

    Example:
        >>> from cypher_dsl import Configuration, any_, match, name, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(any_(name("r"), person["ratings"], name("r") >= 4)).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE any(r IN p.ratings WHERE r >= 4) RETURN p'
    """
    return QuantifiedListPredicate("any", variable, coerce_expression(list), coerce_condition(where))


def none(variable: Variable, list: ExpressionInput, where: ConditionInput) -> QuantifiedListPredicate:
    """
    Test whether no element of the list satisfies the condition.

    Example:
        >>> from cypher_dsl import Configuration, match, name, node, none
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(none(name("r"), person["ratings"], name("r") >= 4)).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE none(r IN p.ratings WHERE r >= 4) RETURN p'
    """
    return QuantifiedListPredicate("none", variable, coerce_expression(list), coerce_condition(where))


def single(variable: Variable, list: ExpressionInput, where: ConditionInput) -> QuantifiedListPredicate:
    """
    Test whether exactly one element of the list satisfies the condition.

    Example:
        >>> from cypher_dsl import Configuration, match, name, node, single
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(single(name("r"), person["ratings"], name("r") >= 4)).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE single(r IN p.ratings WHERE r >= 4) RETURN p'
    """
    return QuantifiedListPredicate("single", variable, coerce_expression(list), coerce_condition(where))


__all__ = [
    "ListComprehension",
    "PatternComprehension",
    "QuantifiedListPredicate",
    "ReduceExpression",
    "all_",
    "any_",
    "list_comprehension",
    "none",
    "pattern_comprehension",
    "reduce",
    "single",
]
