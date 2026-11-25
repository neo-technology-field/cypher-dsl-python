"""Quantifiers and the path pattern they repeat."""

from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.errors import DslError
from cypher_dsl.fragment import Group, Text, concat
from cypher_dsl.patterns.nodes import PatternElement

if TYPE_CHECKING:
    from cypher_dsl.expressions.operators import Condition
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.patterns.relationships import RelationshipPattern
    from cypher_dsl.scope import Scope

# Cypher counts repetitions in a signed 64-bit integer, so a bound above the largest such value has no literal.
_MAXIMUM_BOUND = 2**63 - 1


class _Form(Enum):
    """Which factory produced a quantifier, so the value keeps the spelling the caller chose."""

    BETWEEN = "between"
    EXACT = "exact"
    AT_LEAST = "at_least"
    AT_MOST = "at_most"


def _require_bound(value: object) -> int:
    """Return an integer a Cypher quantifier literal can hold."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise DslError(f"A quantifier bound must be a non-negative integer, not {value!r}.")
    if value > _MAXIMUM_BOUND:
        raise DslError(f"A quantifier bound must fit a Cypher integer, at most {_MAXIMUM_BOUND}, not {value!r}.")
    return value


class Quantifier(AstNode):
    """The repetition range of a quantified relationship or path pattern.

    Every bound is a non-negative integer that fits a Cypher integer. A finite upper bound
    must be positive, so ``at_most(0)`` is rejected while ``zero_or_more()`` writes the
    open zero range. The factory that built the value decides its spelling, and
    `source_text` returns that spelling.

    Example:
        >>> from cypher_dsl import Quantifier
        >>> Quantifier.between(2, 2).source_text()
        '{2,2}'
        >>> Quantifier(2, 2).source_text()
        '{2}'
    """

    lower: int
    upper: int | None
    _form: _Form | None

    __slots__ = ("lower", "upper", "_form")

    def __init__(self, lower: int, upper: int | None, _form: _Form | None = None) -> None:
        self.lower = lower
        self.upper = upper
        self._form = _form
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(lower={self.lower!r}, upper={self.upper!r})"

    def _validate(self) -> None:
        _require_bound(self.lower)
        if self.upper is not None:
            _require_bound(self.upper)
            if self.upper < 1:
                raise DslError(
                    "A quantifier upper bound must be positive, so a range cannot end at zero. "
                    "Write an open range such as zero_or_more() for zero or more repetitions."
                )
            if self.lower > self.upper:
                raise DslError("A quantifier lower bound cannot exceed its upper bound.")
        self._require_form()

    def _require_form(self) -> None:
        if self._form is _Form.EXACT and self.lower != self.upper:
            raise DslError("A quantifier built by exactly requires equal bounds.")
        if self._form is _Form.AT_MOST and (self.lower != 0 or self.upper is None):
            raise DslError("A quantifier built by at_most requires a lower bound of zero and an upper bound.")
        if self._form is _Form.AT_LEAST and self.upper is not None:
            raise DslError("A quantifier built by at_least requires no upper bound.")
        if self._form is _Form.BETWEEN and self.upper is None:
            raise DslError("A quantifier built by between requires an upper bound.")

    @classmethod
    def exactly(cls, count: int) -> Quantifier:
        """Return the ``{count}`` quantifier."""
        return cls(count, count, _Form.EXACT)

    @classmethod
    def between(cls, lower: int, upper: int) -> Quantifier:
        """Return the ``{lower,upper}`` quantifier, keeping the closed-range spelling at equal bounds."""
        return cls(lower, _require_bound(upper), _Form.BETWEEN)

    @classmethod
    def at_least(cls, lower: int) -> Quantifier:
        """Return a quantifier with no upper bound."""
        return cls(lower, None, _Form.AT_LEAST)

    @classmethod
    def at_most(cls, upper: int) -> Quantifier:
        """Return a quantifier with a lower bound of zero and an upper bound."""
        return cls(0, _require_bound(upper), _Form.AT_MOST)

    @classmethod
    def zero_or_more(cls) -> Quantifier:
        """Return the ``*`` quantifier."""
        return cls(0, None, _Form.AT_LEAST)

    @classmethod
    def one_or_more(cls) -> Quantifier:
        """Return the ``+`` quantifier."""
        return cls(1, None, _Form.AT_LEAST)

    def source_text(self) -> str:
        """Return the quantifier in the spelling its factory chose, or the canonical form from its bounds."""
        if self._form is _Form.EXACT:
            return f"{{{self.lower}}}"
        if self._form is _Form.AT_MOST:
            return f"{{,{self.upper}}}"
        if self._form is _Form.BETWEEN:
            return f"{{{self.lower},{self.upper}}}"
        if self.upper is None:
            if self.lower == 0:
                return "*"
            if self.lower == 1:
                return "+"
            return f"{{{self.lower},}}"
        if self.lower == self.upper:
            return f"{{{self.lower}}}"
        return f"{{{self.lower},{self.upper}}}"


class QuantifiedPathPattern(PatternElement):
    """A relationship chain repeated within a quantifier and an optional inline predicate.

    Every name inside the chain becomes a group variable outside the parentheses, so each
    inner name must be fresh and unique. A quantified path pattern cannot nest a quantified
    relationship. `CREATE` and `MERGE` reject the construct.

    Example:
        >>> from cypher_dsl import Configuration, Quantifier, match, node, name
        >>> source = node("Station", name="s")
        >>> target = node("Station", name="t")
        >>> route = source.relationship_to(target, "LINK").quantified(Quantifier.between(1, 3))
        >>> match(route).returning(name("s"), name("t")).build().render(Configuration(server_version="5.26")).cypher
        'MATCH ((s:Station)-[:LINK]->(t:Station)){1,3} RETURN s, t'
    """

    pattern: RelationshipPattern
    quantifier: Quantifier
    where: Condition | None

    __slots__ = ("pattern", "quantifier", "where")

    def __init__(self, pattern: RelationshipPattern, quantifier: Quantifier, where: Condition | None = None) -> None:
        self.pattern = pattern
        self.quantifier = quantifier
        self.where = where
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(pattern={self.pattern!r}, quantifier={self.quantifier!r}, where={self.where!r})"

    def _validate(self) -> None:
        from cypher_dsl.expressions.operators import Condition
        from cypher_dsl.patterns.relationships import RelationshipPattern, require_plain_chain

        if not isinstance(self.pattern, RelationshipPattern):
            raise DslError(f"A quantified path pattern takes a relationship chain, not {type(self.pattern).__name__}.")
        if not isinstance(self.quantifier, Quantifier):
            raise DslError(f"A quantified path pattern needs a Quantifier, not {type(self.quantifier).__name__}.")
        if self.where is not None and not isinstance(self.where, Condition):
            raise DslError(
                f"A quantified path pattern predicate must be a condition, not {type(self.where).__name__}. "
                "Combine comparisons with the DSL operators or wrap a value with condition()."
            )
        require_plain_chain(
            self.pattern,
            "A quantified path pattern cannot nest a quantified relationship. "
            "Put the repetition on the outer pattern only.",
        )
        names = self.group_names()
        if len(names) != len(set(names)):
            raise DslError(
                "A quantified path pattern cannot declare the same name more than once. "
                "An equijoin is made outside a quantified path pattern."
            )

    def minimum_elements(self) -> int:
        """Return the quantifier's lower bound."""
        return self.quantifier.lower

    def declared_names(self) -> tuple[str, ...]:
        return self.pattern.declared_names()

    def group_names(self) -> tuple[str, ...]:
        """Return every inner name: it is a list outside the repetition and a single element inside."""
        return self.pattern.declared_names()

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the inner chain, the inline predicate and the quantifier, in render order."""
        present = (self.pattern, self.where, self.quantifier)
        return tuple(child for child in present if child is not None)

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        singleton_scope = scope.with_singletons(self.group_names())
        inner = writer.child()
        inner.text("(")
        self.pattern.build_cypher(singleton_scope, inner)
        if self.where is not None:
            predicate = writer.child()
            self.where.build_cypher(singleton_scope, predicate)
            inner.append(concat(Text(" WHERE "), predicate.finish()))
        inner.text(")")
        inner.text(self.quantifier.source_text())
        writer.append(Group(inner.finish()))
        return scope


__all__ = ["QuantifiedPathPattern", "Quantifier"]
