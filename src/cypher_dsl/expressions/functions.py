"""Function invocations, element identifiers, stars and trusted text."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError, InvalidIdentifierError
from cypher_dsl.expressions.base import (
    Expression,
    ExpressionInput,
    Precedence,
    coerce_expression,
    require_operand,
)
from cypher_dsl.expressions.values import validate_name
from cypher_dsl.fragment import Text, concat, join
from cypher_dsl.literals import quote_function_segment

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherFragment, CypherWriter
    from cypher_dsl.scope import Scope


_SINGLE_ARGUMENT_FUNCTIONS = frozenset({"nodes", "relationships", "length"})


class FunctionInvocation(Expression):
    """A call to a function whose name may be dot-qualified and whose arguments are expressions."""

    function_name: tuple[str, ...]
    arguments: tuple[Expression, ...]
    distinct: bool

    __slots__ = ("function_name", "arguments", "distinct")

    def __init__(
        self,
        function_name: tuple[str, ...],
        arguments: tuple[Expression, ...],
        distinct: bool = False,
    ) -> None:
        self.function_name = function_name
        self.arguments = arguments
        self.distinct = distinct
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(function_name={self.function_name!r}, arguments={self.arguments!r}, "
            f"distinct={self.distinct!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the arguments in order."""
        return self.arguments

    def _validate(self) -> None:
        if not isinstance(self.function_name, tuple):
            raise DslError(f"Function name segments must be a tuple, not {type(self.function_name).__name__}.")
        if not self.function_name:
            raise InvalidIdentifierError("A function name needs at least one segment.")
        for segment in self.function_name:
            if not isinstance(segment, str) or not segment:
                raise InvalidIdentifierError("A function name needs at least one non-empty segment.")
            validate_name(segment)
        if not isinstance(self.arguments, tuple):
            raise DslError(f"Function arguments must be a tuple, not {type(self.arguments).__name__}.")
        for argument in self.arguments:
            if not isinstance(argument, Expression):
                raise DslError(f"A function argument must be an expression, not {type(argument).__name__}.")
            require_operand(argument)
        if not isinstance(self.distinct, bool):
            raise DslError(f"distinct must be a boolean, not {type(self.distinct).__name__}.")
        if self.distinct and any(isinstance(argument, Asterisk) for argument in self.arguments):
            raise DslError("DISTINCT cannot be applied to an asterisk argument.")
        _require_known_signature(self.function_name, self.arguments)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        name = ".".join(quote_function_segment(segment) for segment in self.function_name)
        arguments: list[CypherFragment] = []
        for argument in self.arguments:
            inner = writer.child()
            argument.build_cypher(scope, inner)
            arguments.append(inner.finish())
        prefix = "DISTINCT " if self.distinct else ""
        writer.append(concat(Text(f"{name}({prefix}"), join(arguments, Text(", ")), Text(")")))
        return scope


class ElementId(FunctionInvocation):
    """A call to ``elementId`` with its operand."""

    __slots__ = ()

    def __init__(self, operand: Expression) -> None:
        super().__init__(("elementId",), (require_operand(operand),), False)


class Asterisk(Expression):
    """The explicit ``*`` projection or argument."""

    __slots__ = ()

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.append(Text("*"))
        return scope


class RawExpression(Expression):
    """Trusted Cypher expression text rendered exactly as supplied."""

    text: str

    __slots__ = ("text",)

    def __init__(self, text: str) -> None:
        self.text = text
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(text={self.text!r})"

    def _validate(self) -> None:
        if not self.text.strip():
            raise DslError("raw() needs non-empty Cypher expression text.")

    @property
    def precedence(self) -> Precedence:
        """Return the weakest level so a parent groups text whose own operators are unknown."""
        return Precedence.OR

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.append(Text(self.text))
        return scope


def _require_known_signature(function_name: tuple[str, ...], arguments: tuple[Expression, ...]) -> None:
    """Reject a call whose unqualified known name or star form has the wrong structure.

    The rule is structural: it matches an unqualified built-in name case-insensitively and
    counts arguments. It never infers the kind or value of an argument, and a qualified
    name keeps whatever arity the caller wrote while its arguments are still built.
    """
    unqualified = function_name[0].lower() if len(function_name) == 1 else None
    if unqualified in _SINGLE_ARGUMENT_FUNCTIONS and len(arguments) != 1:
        given = "none" if not arguments else str(len(arguments))
        raise DslError(
            f"{function_name[0]}() takes exactly one argument, but {given} were given. "
            "nodes(), relationships() and length() each take one path name. "
            "Pass one argument, or raw() for a call the library does not model."
        )
    stars = [argument for argument in arguments if isinstance(argument, Asterisk)]
    if not stars:
        return
    if unqualified == "count" and len(arguments) == 1:
        return
    raise DslError(
        "An asterisk is only the count(*) argument. Build that form with count(asterisk()), "
        "and name the value an ordinary function aggregates."
    )


def fn(function_name: str, *arguments: ExpressionInput) -> FunctionInvocation:
    """Call a function by name, splitting a dot-qualified name into segments.

    A bare string argument stays a literal. The library does not know the function's
    signature: it counts arguments only for the unqualified built-ins ``nodes``,
    ``relationships`` and ``length``, and leaves an unknown name alone, because it may be a
    user-defined function.

    Example:
        >>> from cypher_dsl import Configuration, fn, lit, returning
        >>> returning(fn("coalesce", lit(None), "unknown")).build().render(Configuration(server_version="5.26")).cypher
        "RETURN coalesce(null, 'unknown')"
    """
    return FunctionInvocation(
        tuple(function_name.split(".")),
        tuple(coerce_expression(argument) for argument in arguments),
    )


def count(value: ExpressionInput, distinct: bool = False) -> FunctionInvocation:
    """
    Build a ``count`` invocation, optionally over distinct values.

    Example:
        >>> from cypher_dsl import Configuration, count, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(count(person).alias("people"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) RETURN count(p) AS people'
    """
    return FunctionInvocation(("count",), (coerce_expression(value),), distinct)


def nodes(path: ExpressionInput) -> FunctionInvocation:
    """
    Build a ``nodes`` invocation over a path.

    Only the arity is checked. The library does not prove that the argument holds a path,
    so a node variable renders and the server rejects it.

    Example:
        >>> from cypher_dsl import Configuration, match, name, node, nodes, path_phrase
        >>> route = name("route")
        >>> walked = node("Person", name="p").relationship_to(node("Dog"), "WALKS")
        >>> statement = match(path_phrase(walked, variable=route)).returning(nodes(route))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH route = (p:Person)-[:WALKS]->(:Dog) RETURN nodes(route)'
    """
    return fn("nodes", path)


def relationships(path: ExpressionInput) -> FunctionInvocation:
    """
    Build a ``relationships`` invocation over a path.

    Only the arity is checked. The library does not prove that the argument holds a path.

    Example:
        >>> from cypher_dsl import Configuration, match, name, node, path_phrase, relationships
        >>> route = name("route")
        >>> walked = node("Person", name="p").relationship_to(node("Dog"), "WALKS")
        >>> statement = match(path_phrase(walked, variable=route)).returning(relationships(route))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH route = (p:Person)-[:WALKS]->(:Dog) RETURN relationships(route)'
    """
    return fn("relationships", path)


def length(path: ExpressionInput) -> FunctionInvocation:
    """
    Build a ``length`` invocation over a path.

    Only the arity is checked. The library does not prove that the argument holds a path.

    Example:
        >>> from cypher_dsl import Configuration, length, match, name, node, path_phrase
        >>> route = name("route")
        >>> walked = node("Person", name="p").relationship_to(node("Dog"), "WALKS")
        >>> statement = match(path_phrase(walked, variable=route)).returning(length(route))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH route = (p:Person)-[:WALKS]->(:Dog) RETURN length(route)'
    """
    return fn("length", path)


def element_id(value: ExpressionInput) -> ElementId:
    """
    Build an ``elementId`` invocation without rewriting any other function name.

    Example:
        >>> from cypher_dsl import Configuration, element_id, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(element_id(person).alias("identifier"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) RETURN elementId(p) AS identifier'
    """
    return ElementId(coerce_expression(value))


def asterisk() -> Asterisk:
    """
    Return the explicit ``*`` expression used by projections and ``count``.

    Example:
        >>> from cypher_dsl import Configuration, asterisk, count, returning
        >>> returning(count(asterisk())).build().render(Configuration(server_version="5.26")).cypher
        'RETURN count(*)'
    """
    return Asterisk()


def raw(text: str) -> RawExpression:
    """
    Wrap trusted Cypher expression text that the library neither escapes nor inspects.

    Use it for syntax the library does not model. It is not a parser or a safety boundary:
    the text is returned unchanged, so supply text you have checked. Never build its text
    from caller data. Where a predicate is required, wrap the result with `condition`.

    Example:
        >>> from cypher_dsl import Configuration, raw, returning
        >>> returning(raw("CASE 1 WHEN 1 THEN 2 END")).build().render(Configuration(server_version="5.26")).cypher
        'RETURN CASE 1 WHEN 1 THEN 2 END'
    """
    return RawExpression(text)


__all__ = [
    "Asterisk",
    "ElementId",
    "FunctionInvocation",
    "RawExpression",
    "asterisk",
    "count",
    "element_id",
    "fn",
    "length",
    "nodes",
    "raw",
    "relationships",
]
