"""Type predicates in expression positions."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression, Precedence, require_operand, write_operand
from cypher_dsl.expressions.functions import Asterisk
from cypher_dsl.expressions.operators import Condition
from cypher_dsl.fragment import Text, concat

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope

# The server's simple type names are a closed set, so a new release type is added here
# deliberately. Upper case makes the lookup case-insensitive; the caller's spelling is
# what the renderer uses.
_SIMPLE_TYPE_NAMES: Final = frozenset(
    {
        "ANY",
        "ANY EDGE",
        "ANY MAP",
        "ANY NODE",
        "ANY PROPERTY VALUE",
        "ANY RELATIONSHIP",
        "ANY VALUE",
        "ANY VERTEX",
        "BOOL",
        "BOOLEAN",
        "DATE",
        "DURATION",
        "EDGE",
        "FLOAT",
        "INT",
        "INTEGER",
        "LOCAL DATETIME",
        "LOCAL TIME",
        "MAP",
        "NODE",
        "NOTHING",
        "NULL",
        "PATH",
        "PATHS",
        "POINT",
        "PROPERTY VALUE",
        "RELATIONSHIP",
        "SIGNED INTEGER",
        "STRING",
        "TIME WITH TIME ZONE",
        "TIME WITH TIMEZONE",
        "TIME WITHOUT TIME ZONE",
        "TIME WITHOUT TIMEZONE",
        "TIMESTAMP WITH TIME ZONE",
        "TIMESTAMP WITH TIMEZONE",
        "TIMESTAMP WITHOUT TIME ZONE",
        "TIMESTAMP WITHOUT TIMEZONE",
        "VARCHAR",
        "VERTEX",
        "ZONED DATETIME",
        "ZONED TIME",
    }
)


class TypePredicate(Condition):
    """Test a value's runtime type with the ``IS [NOT] ::`` form."""

    operand: Expression
    type_name: str
    negated: bool
    not_null: bool

    __slots__ = ("operand", "type_name", "negated", "not_null")

    def __init__(self, operand: Expression, type_name: str, negated: bool = False, not_null: bool = False) -> None:
        self.operand = operand
        self.type_name = type_name
        self.negated = negated
        self.not_null = not_null
        self._validate()

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(operand={self.operand!r}, type_name={self.type_name!r}, "
            f"negated={self.negated!r}, not_null={self.not_null!r})"
        )

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the operand."""
        return (self.operand,)

    def _validate(self) -> None:
        if not isinstance(self.operand, Expression):
            raise DslError(
                f"A type predicate tests an expression, not {type(self.operand).__name__}. "
                "Pass the value, such as a variable or a property read."
            )
        if isinstance(self.operand, Asterisk):
            raise DslError("A type predicate needs a value, not an asterisk. Pass a variable or a property read.")
        require_operand(self.operand)
        # The lookup is case-insensitive ASCII. Unicode case folding is not the server's:
        # a long-s spelling of STRING folds to ASCII and would otherwise admit a keyword
        # the server cannot parse. The base methods are called so a str subclass cannot
        # override the folding or the ASCII test.
        if (
            not isinstance(self.type_name, str)
            or not str.isascii(self.type_name)
            or str.upper(self.type_name) not in _SIMPLE_TYPE_NAMES
        ):
            raise DslError(
                f"{self.type_name!r} is not a simple type name this builder supports. "
                "Write a name such as INTEGER, STRING, PROPERTY VALUE or LOCAL DATETIME. "
                "A postfix form such as INTEGER LIST is legal Cypher but is not built here."
            )
        if not isinstance(self.negated, bool):
            raise DslError(f"negated must be a boolean, not {type(self.negated).__name__}.")
        if not isinstance(self.not_null, bool):
            raise DslError(f"not_null must be a boolean, not {type(self.not_null).__name__}.")

    @property
    def precedence(self) -> Precedence:
        """Return the comparison level, where the grammar places a type predicate."""
        return Precedence.COMPARISON

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child()
        write_operand(self.operand, Precedence.ATOM, False, scope, inner)
        operator = "IS NOT ::" if self.negated else "IS ::"
        suffix = " NOT NULL" if self.not_null else ""
        writer.append(concat(inner.finish(), Text(f" {operator} {self.type_name}{suffix}")))
        return scope


def is_type(operand: Expression, type_name: str, not_null: bool = False) -> TypePredicate:
    """
    Build the ``IS ::`` form of a type predicate.

    `type_name` is one of the server's simple type names or synonyms, rendered as written.
    A closed union, a parametrised or postfix list type and ``IS TYPED`` are refused; build
    those with `raw`. `not_null` appends ``NOT NULL``, which excludes null.

    Example:
        >>> from cypher_dsl import Configuration, is_type, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(is_type(person["uid"], "STRING", not_null=True)).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE p.uid IS :: STRING NOT NULL RETURN p'
    """
    return TypePredicate(operand, type_name, not_null=not_null)


def is_not_type(operand: Expression, type_name: str, not_null: bool = False) -> TypePredicate:
    """
    Build the ``IS NOT ::`` form of a type predicate.

    It is the complement of the type, so with ``not_null`` it is true for a null value.

    Example:
        >>> from cypher_dsl import Configuration, is_not_type, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(is_not_type(person["rating"], "INTEGER")).returning(person)
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) WHERE p.rating IS NOT :: INTEGER RETURN p'
    """
    return TypePredicate(operand, type_name, negated=True, not_null=not_null)


__all__ = ["TypePredicate", "is_not_type", "is_type"]
