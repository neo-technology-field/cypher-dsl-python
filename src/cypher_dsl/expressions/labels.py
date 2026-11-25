"""Label and relationship-type expressions.

A label expression is pattern syntax, not a value expression: it renders the bare term
without a leading colon, so a node pattern, a relationship type and a label predicate
decide where the colon belongs. Terms combine with ``&``, ``|`` and ``!``, and a dynamic
term supplies a label name from an expression at run time.
"""

from __future__ import annotations

from enum import Enum, IntEnum
from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import Expression, require_operand
from cypher_dsl.expressions.values import SymbolicName, validate_name
from cypher_dsl.fragment import Name, Text, concat

if TYPE_CHECKING:
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope


class LabelPrecedence(IntEnum):
    """Binding strength of one label term, from disjunction up to an atom."""

    DISJUNCTION = 1
    CONJUNCTION = 2
    NEGATION = 3
    ATOM = 4


def _require_label_term(value: object, construct: str) -> None:
    """Reject a direct-construction operand that is not a label expression or is a colon list."""
    if not isinstance(value, LabelExpression):
        raise DslError(f"{construct} holds label expression terms, not {type(value).__name__}.")
    if isinstance(value, ColonConjunction):
        raise DslError(f"{construct} combines terms with &, | or !. A colon list belongs only to a whole node label.")


class LabelExpression(AstNode):
    """Base for a label term that a pattern or predicate can carry."""

    __slots__ = ()

    @property
    def precedence(self) -> LabelPrecedence:
        """Return the term's binding strength."""
        raise NotImplementedError

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the bare term under the given scope."""
        raise NotImplementedError

    def __and__(self, other: object) -> LabelExpression:
        """Combine two terms into a conjunction rendered with ``&``."""
        if not isinstance(other, LabelExpression):
            return NotImplemented
        return LabelConjunction(self, other)

    def __or__(self, other: object) -> LabelExpression:
        """Combine two terms into a disjunction rendered with ``|``."""
        if not isinstance(other, LabelExpression):
            return NotImplemented
        return LabelDisjunction(self, other)

    def __invert__(self) -> LabelExpression:
        """Negate this term so it renders with a leading ``!``."""
        return LabelNegation(self)


class LabelName(LabelExpression):
    """One label or relationship type name."""

    name: SymbolicName

    __slots__ = ("name",)

    def __init__(self, name: SymbolicName) -> None:
        self.name = name
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(name={self.name!r})"

    def _validate(self) -> None:
        validate_name(self.name.value)

    @property
    def precedence(self) -> LabelPrecedence:
        return LabelPrecedence.ATOM

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.append(Name(self.name.value))
        return scope


class AnyLabel(LabelExpression):
    """The ``%`` wildcard, true when the element has at least one label."""

    __slots__ = ()

    @property
    def precedence(self) -> LabelPrecedence:
        return LabelPrecedence.ATOM

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.append(Text("%"))
        return scope


ANY_LABEL = AnyLabel()


class DynamicLabelMode(Enum):
    """Which dynamic label term a class renders."""

    PLAIN = "$"
    ANY = "$any"
    ALL = "$all"


class DynamicLabel(LabelExpression):
    """A label or relationship type supplied by an expression at run time."""

    expression: Expression
    mode: DynamicLabelMode

    __slots__ = ("expression", "mode")

    def __init__(self, expression: Expression, mode: DynamicLabelMode = DynamicLabelMode.PLAIN) -> None:
        self.expression = expression
        self.mode = mode
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(expression={self.expression!r}, mode={self.mode!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the label expression."""
        return (self.expression,)

    def _validate(self) -> None:
        if not isinstance(self.expression, Expression):
            raise DslError(
                f"A dynamic label wraps an expression, not {type(self.expression).__name__}. "
                "Use param(), name() or lit() for the label value."
            )
        require_operand(self.expression)
        if not isinstance(self.mode, DynamicLabelMode):
            raise DslError(f"A dynamic label mode is PLAIN, ANY or ALL, not {type(self.mode).__name__}.")

    @property
    def precedence(self) -> LabelPrecedence:
        return LabelPrecedence.ATOM

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.state.require("DYNAMIC LABELS", (5, 26))
        inner = writer.child()
        self.expression.build_cypher(scope, inner)
        writer.append(concat(Text(f"{self.mode.value}("), inner.finish(), Text(")")))
        return scope


class LabelConjunction(LabelExpression):
    """Two terms joined by ``&``."""

    left: LabelExpression
    right: LabelExpression

    __slots__ = ("left", "right")

    def __init__(self, left: LabelExpression, right: LabelExpression) -> None:
        self.left = left
        self.right = right
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(left={self.left!r}, right={self.right!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the left term, then the right term."""
        return (self.left, self.right)

    def _validate(self) -> None:
        _require_label_term(self.left, "A conjunction")
        _require_label_term(self.right, "A conjunction")

    @property
    def precedence(self) -> LabelPrecedence:
        return LabelPrecedence.CONJUNCTION

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        _write_term(self.left, self.precedence, False, scope, writer)
        writer.append(Text("&"))
        _write_term(self.right, self.precedence, True, scope, writer)
        return scope


class LabelDisjunction(LabelExpression):
    """Two terms joined by ``|``."""

    left: LabelExpression
    right: LabelExpression

    __slots__ = ("left", "right")

    def __init__(self, left: LabelExpression, right: LabelExpression) -> None:
        self.left = left
        self.right = right
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(left={self.left!r}, right={self.right!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the left term, then the right term."""
        return (self.left, self.right)

    def _validate(self) -> None:
        _require_label_term(self.left, "A disjunction")
        _require_label_term(self.right, "A disjunction")

    @property
    def precedence(self) -> LabelPrecedence:
        return LabelPrecedence.DISJUNCTION

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        _write_term(self.left, self.precedence, False, scope, writer)
        writer.append(Text("|"))
        _write_term(self.right, self.precedence, True, scope, writer)
        return scope


class LabelNegation(LabelExpression):
    """A term negated with ``!``."""

    operand: LabelExpression

    __slots__ = ("operand",)

    def __init__(self, operand: LabelExpression) -> None:
        self.operand = operand
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(operand={self.operand!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the negated expression."""
        return (self.operand,)

    def _validate(self) -> None:
        _require_label_term(self.operand, "A negation")

    @property
    def precedence(self) -> LabelPrecedence:
        return LabelPrecedence.NEGATION

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        writer.append(Text("!"))
        _write_term(self.operand, self.precedence, False, scope, writer)
        return scope


class ColonConjunction(LabelExpression):
    """Label names and ``$()`` terms joined by a colon, the form ``with_labels`` writes."""

    terms: tuple[LabelName | DynamicLabel, ...]

    __slots__ = ("terms",)

    def __init__(self, terms: tuple[LabelName | DynamicLabel, ...]) -> None:
        self.terms = terms
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(terms={self.terms!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the terms in order."""
        return self.terms

    def _validate(self) -> None:
        if not isinstance(self.terms, tuple):
            raise DslError(f"A colon conjunction holds a tuple of terms, not {type(self.terms).__name__}.")
        if len(self.terms) < 2:
            raise DslError("A colon conjunction joins at least two label names.")
        for term in self.terms:
            if isinstance(term, DynamicLabel):
                _require_plain_dynamic_label(term, "A colon list")
                continue
            if not isinstance(term, LabelName):
                raise DslError(f"A colon conjunction holds label names and $() terms, not {type(term).__name__}.")

    @property
    def precedence(self) -> LabelPrecedence:
        return LabelPrecedence.ATOM

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        for index, term in enumerate(self.terms):
            if index:
                writer.append(Text(":"))
            term.build_cypher(scope, writer)
        return scope


def _write_term(
    term: LabelExpression,
    parent: LabelPrecedence,
    close_equal: bool,
    scope: Scope,
    writer: CypherWriter,
) -> None:
    """Write one term, adding parentheses when its binding strength requires them."""
    inner = writer.child()
    term.build_cypher(scope, inner)
    fragment = inner.finish()
    if term.precedence < parent or (close_equal and term.precedence == parent):
        fragment = concat(Text("("), fragment, Text(")"))
    writer.append(fragment)


def contains_dynamic_label(expression: LabelExpression) -> bool:
    """Return whether a label expression contains a dynamic term at any depth."""
    if isinstance(expression, DynamicLabel):
        return True
    if isinstance(expression, ColonConjunction):
        return any(contains_dynamic_label(term) for term in expression.terms)
    if isinstance(expression, (LabelConjunction, LabelDisjunction)):
        return contains_dynamic_label(expression.left) or contains_dynamic_label(expression.right)
    if isinstance(expression, LabelNegation):
        return contains_dynamic_label(expression.operand)
    return False


def dynamic_label(expression: Expression) -> DynamicLabel:
    """
    Build the ``$()`` form, which writes a label or type decided at run time.

    The argument is an expression, never a bare string. This is the only dynamic form a
    write clause accepts, and it needs Neo4j 5.26 or later.

    Example:
        >>> from cypher_dsl import Configuration, dynamic_label, match, name, node, param
        >>> statement = match(node(dynamic_label(param("label")), name="n")).returning(name("n"))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (n:$($label)) RETURN n'
    """
    return DynamicLabel(expression)


def label_any(expression: Expression) -> DynamicLabel:
    """
    Build the ``$any()`` form, true when the labels hold any name of a list.

    A read form only: `CREATE`, `MERGE`, `SET` and `REMOVE` reject it. A dynamic term in
    the colon-form predicate needs Cypher 25 and Neo4j 2025.07.

    Example:
        >>> from cypher_dsl import Configuration, label, label_any, match, node, param
        >>> pattern = node(label("Person") & label_any(param("tags")), name="n")
        >>> statement = match(pattern).returning(pattern["uid"])
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (n:Person&$any($tags)) RETURN n.uid'
    """
    return DynamicLabel(expression, DynamicLabelMode.ANY)


def label_all(expression: Expression) -> DynamicLabel:
    """
    Build the ``$all()`` form, true when the labels hold every name of a list.

    A read form only. A dynamic term in a pattern needs Neo4j 5.26, and in the colon-form
    predicate it needs Cypher 25 and Neo4j 2025.07.

    Example:
        >>> from cypher_dsl import Configuration, label, label_all, match, node, param
        >>> pattern = node(label("Person") & label_all(param("tags")), name="n")
        >>> statement = match(pattern).returning(pattern["uid"])
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (n:Person&$all($tags)) RETURN n.uid'
    """
    return DynamicLabel(expression, DynamicLabelMode.ALL)


def _require_plain_dynamic_label(label: DynamicLabel, construct: str) -> None:
    """Reject a ``$any()`` or ``$all()`` term where only a writable ``$()`` or colon term is valid."""
    if label.mode is not DynamicLabelMode.PLAIN:
        raise DslError(
            f"{construct} writes a dynamic label with dynamic_label(), not label_any() or label_all(). "
            "$any and $all are read forms."
        )


def label(name: str) -> LabelName:
    """
    Build one label name term.

    Terms combine with ``&``, ``|`` and ``~`` and render in a node pattern, a relationship
    detail or a label predicate. A colon list of several names comes from ``with_labels``,
    not from this factory.

    Example:
        >>> from cypher_dsl import Configuration, label, match, node
        >>> pattern = node(label("Movie") | label("Series"), name="m")
        >>> statement = match(pattern).returning(pattern["title"])
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MATCH (m:Movie|Series) RETURN m.title'
    """
    return LabelName(SymbolicName(name))


__all__ = [
    "ANY_LABEL",
    "AnyLabel",
    "ColonConjunction",
    "DynamicLabel",
    "DynamicLabelMode",
    "LabelConjunction",
    "LabelDisjunction",
    "LabelExpression",
    "LabelName",
    "LabelNegation",
    "LabelPrecedence",
    "contains_dynamic_label",
    "dynamic_label",
    "label",
    "label_all",
    "label_any",
]
