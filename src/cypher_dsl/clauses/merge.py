"""The MERGE clause and the actions it owns."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.assignments import Assignment, LabelUpdate, Update, update_fragments
from cypher_dsl.clauses.base import Clause
from cypher_dsl.errors import DslError
from cypher_dsl.fragment import Indented, Line, WriteContext, concat, listed
from cypher_dsl.patterns.nodes import PatternElement
from cypher_dsl.patterns.writes import write_pattern

if TYPE_CHECKING:
    from cypher_dsl.builder import Builder
    from cypher_dsl.fragment import CypherWriter
    from cypher_dsl.scope import Scope

_ACTION_KEYWORDS = frozenset({"ON CREATE", "ON MATCH"})


class MergeAction(AstNode):
    """One ON CREATE or ON MATCH action with the updates it applies."""

    keyword: str
    updates: tuple[Update, ...]

    __slots__ = ("keyword", "updates")

    def __init__(self, keyword: str, updates: tuple[Update, ...]) -> None:
        self.keyword = keyword
        self.updates = updates
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(keyword={self.keyword!r}, updates={self.updates!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the updates in order."""
        return self.updates

    def _validate(self) -> None:
        if self.keyword not in _ACTION_KEYWORDS:
            raise DslError(f"MERGE actions are ON CREATE or ON MATCH, not {self.keyword!r}.")
        if not isinstance(self.updates, tuple):
            raise DslError(f"{self.keyword} updates must be a tuple, not {type(self.updates).__name__}.")
        if not self.updates:
            raise DslError(f"{self.keyword} requires at least one update.")
        for update in self.updates:
            if not isinstance(update, (Assignment, LabelUpdate)):
                raise DslError(f"{self.keyword} accepts assignments and label updates, not {type(update).__name__}.")

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the action keyword and its update list."""
        writer.append(listed(f"{self.keyword} SET ", update_fragments(self.updates, scope, writer)))
        return scope


class MergeClause(Clause):
    """A MERGE clause with the pattern it renders and the actions it owns.

    The pattern renders as given, including its labels, property map and inline predicate.
    A whole-map parameter renders as one parameter, which Neo4j rejects in a MERGE
    pattern. At most one ``ON CREATE`` and one ``ON MATCH`` action may attach, and each
    holds property assignments, label updates or both in call order. The clause finalises
    a statement.
    """

    pattern: PatternElement
    actions: tuple[MergeAction, ...]

    __slots__ = ("pattern", "actions")

    def __init__(self, pattern: PatternElement, actions: tuple[MergeAction, ...] = ()) -> None:
        self.pattern = pattern
        self.actions = actions
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(pattern={self.pattern!r}, actions={self.actions!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the pattern, then the actions."""
        return (self.pattern, *self.actions)

    def _validate(self) -> None:
        if not isinstance(self.actions, tuple):
            raise DslError(f"MERGE actions must be a tuple, not {type(self.actions).__name__}.")
        seen: set[str] = set()
        for action in self.actions:
            if not isinstance(action, MergeAction):
                raise DslError(f"MERGE holds merge actions, not {type(action).__name__}.")
            if action.keyword in seen:
                raise DslError(
                    f"MERGE already has an {action.keyword} action. Put multiple updates in the one action call."
                )
            seen.add(action.keyword)

    def with_action(self, action: MergeAction) -> MergeClause:
        """Return a copy with one more action attached."""
        return MergeClause(self.pattern, (*self.actions, action))

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        inner = writer.child(WriteContext(scope.visible()))
        inner.text("MERGE ")
        written = write_pattern(self.pattern, scope, inner)
        for action in self.actions:
            rendered = writer.child()
            action.build_cypher(written, rendered)
            inner.append(Indented(concat(Line(), rendered.finish())))
        writer.append(inner.finish())
        return written

    def finalises_statement(self) -> bool:
        """Return True, because MERGE needs no RETURN."""
        return True


def merge(pattern: PatternElement) -> Builder:
    """
    Start a statement with a MERGE clause for one pattern.

    The pattern renders as given. Property keys are optional. A whole-map parameter
    renders as one parameter, which Neo4j rejects in a MERGE pattern; write the entries
    explicitly. A pattern whose names are already visible renders as a reference.
    ``on_create`` and ``on_match`` attach actions to the merge, at most one of each, and
    each takes property assignments, label updates or both in call order. The clause
    finalises a statement.

    Example:
        >>> from cypher_dsl import Configuration, assign, merge, node, param
        >>> person = node("Person", name="p", properties={"email": param("email", "ada@example.com")})
        >>> statement = merge(person).on_create(assign(person["created_at"], param("now", "2026-11-25T09:00:00")))
        >>> statement.build().render(Configuration(server_version="5.26")).cypher
        'MERGE (p:Person {email: $email}) ON CREATE SET p.created_at = $now'
    """
    from cypher_dsl.builder import Builder

    return Builder().merge(pattern)


__all__ = ["MergeAction", "MergeClause", "merge"]
