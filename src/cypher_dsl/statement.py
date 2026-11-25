"""The compiled statement, its render configuration and the render result."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from cypher_dsl.ast import AstNode
from cypher_dsl.clauses.base import Clause
from cypher_dsl.clauses.walk import require_clause_sequence, write_clauses
from cypher_dsl.errors import DslError, UnsupportedFeatureError
from cypher_dsl.fragment import CypherWriter
from cypher_dsl.parameters import BindingSnapshot, Requirement, WalkState
from cypher_dsl.scope import Scope

_MINIMUM_VERSION = (5, 26)
_LANGUAGE_FLOORS = {"CYPHER 5": (5, 26), "CYPHER 25": (2025, 6)}
_RELEASE_PATTERN = re.compile(r"[0-9]+(?:\.[0-9]+){1,2}")


class Language(Enum):
    """How rendered text names, selects or omits its Cypher language.

    ``AUTO`` adds a prefix only when a clause requires one. ``NONE`` never adds a prefix
    but still checks the declared release. ``CYPHER_5`` and ``CYPHER_25`` pin the prefix
    and reject syntax that needs the other language.
    """

    AUTO = "AUTO"
    NONE = "NONE"
    CYPHER_5 = "CYPHER_5"
    CYPHER_25 = "CYPHER_25"


class CompiledQuery:
    """A finalised query with the metadata its build produced.

    A `Statement` or a `UnionStatement` is a `CompiledQuery`. Its `requirements` and
    parameter views are fixed at finalisation. The text is built from the clauses by each
    render.
    """

    __slots__ = ()

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write this query's clauses through ``writer`` and return the final scope."""
        raise NotImplementedError

    @property
    def requirements(self) -> tuple[Requirement, ...]:
        """Return the syntax requirements stated during the build."""
        raise NotImplementedError

    @property
    def parameters(self) -> dict[str, object]:
        """Return a fresh dictionary of bound parameter values."""
        raise NotImplementedError

    @property
    def unbound_parameters(self) -> frozenset[str]:
        """Return the parameter names this query leaves unbound."""
        raise NotImplementedError

    def render(self, configuration: Configuration) -> Rendered:
        """Render this query under one configuration.

        The result carries the rendered text with its bound parameter values and the
        names still unbound. The configuration is applied here, so one query can render at
        several declared releases. A requirement the configuration does not meet raises
        `UnsupportedFeatureError` before any text is produced.
        """
        from cypher_dsl.renderer import Renderer

        return Renderer.get(configuration).render(self)


class Statement(CompiledQuery, AstNode):
    """A finalised clause sequence with the metadata its build produced.

    Construct one through `Builder.build()` or by passing a clause tuple. The constructor
    requires a complete query: at least one clause, no `RETURN` before the last position,
    a last clause that can end a statement, and every name bound where it is read.

    A `Statement` is frozen. Its `parameters` property returns a new dictionary on each
    access.

    Example:
        >>> from cypher_dsl import Configuration, match, node
        >>> person = node("Person", name="p")
        >>> statement = match(person).returning(person["name"]).build()
        >>> statement.render(Configuration(server_version="5.26")).cypher
        'MATCH (p:Person) RETURN p.`name`'
    """

    clauses: tuple[Clause, ...]
    _requirements: tuple[Requirement, ...]
    _bindings: BindingSnapshot

    __slots__ = ("clauses", "_requirements", "_bindings")

    def __init__(self, clauses: tuple[Clause, ...]) -> None:
        self.clauses = clauses
        self._validate()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(clauses={self.clauses!r})"

    @property
    def children(self) -> tuple[AstNode, ...]:
        """Return the clauses in order."""
        return self.clauses

    def _validate(self) -> None:
        if not isinstance(self.clauses, tuple):
            raise DslError(f"A statement holds a tuple of clauses, not {type(self.clauses).__name__}.")
        if not self.clauses:
            raise DslError("A statement needs at least one clause.")
        require_clause_sequence(self.clauses)
        if not self.clauses[-1].finalises_statement():
            raise DslError(
                f"{type(self.clauses[-1]).__name__} does not finalise a statement; add RETURN or a write clause."
            )
        state = WalkState()
        writer = CypherWriter(state)
        self.build_cypher(Scope.root(), writer)
        self._requirements = tuple(state.requirements)
        self._bindings = state.parameters.snapshot()

    def build_cypher(self, scope: Scope, writer: CypherWriter) -> Scope:
        """Write the clauses in order and return the scope the statement leaves behind."""
        return write_clauses(self.clauses, scope, writer)

    @property
    def requirements(self) -> tuple[Requirement, ...]:
        """Return the syntax requirements stated during the build."""
        return self._requirements

    @property
    def parameters(self) -> dict[str, object]:
        """Return a fresh dictionary of bound parameter values."""
        return self._bindings.parameters()

    @property
    def unbound_parameters(self) -> frozenset[str]:
        """Return the parameter names this statement leaves unbound."""
        return self._bindings.unbound


@dataclass(frozen=True, slots=True)
class Configuration:
    """Settings that select the target, language and quoting for one or more renders.

    `server_version` is required and names the Neo4j release the text will run on, as two
    or three dotted numbers. The minimum is 5.26. Constructing a configuration does not
    contact a server and does not verify its actual release.

    Example:
        >>> from cypher_dsl import Configuration, Language
        >>> automatic = Configuration(server_version="2026.10")
        >>> pinned = Configuration(server_version="2026.10", language=Language.CYPHER_25)
        >>> pinned.language
        <Language.CYPHER_25: 'CYPHER_25'>

    Raises:
        UnsupportedFeatureError: If the release is malformed or below 5.26, or if the
            pinned language is unavailable on that release.
    """

    server_version: str
    language: Language = Language.AUTO
    always_escape_names: bool = False
    pretty_print: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.server_version, str):
            raise UnsupportedFeatureError("server_version is required. Declare the Neo4j release the text will run on.")
        version = _version_tuple(self.server_version)
        if version < _MINIMUM_VERSION:
            raise UnsupportedFeatureError(
                f"Neo4j releases before 5.26 are not supported. Declare '5.26' or later, not {self.server_version!r}."
            )
        if not isinstance(self.language, Language):
            raise UnsupportedFeatureError(
                f"language is Language.AUTO, NONE or a pin, not {type(self.language).__name__}."
            )
        if self.language is Language.CYPHER_25 and version < _LANGUAGE_FLOORS["CYPHER 25"]:
            raise UnsupportedFeatureError(
                f"CYPHER 25 requires Neo4j 2025.06 or later, but server_version is {self.server_version}. "
                "Select a compatible release or language."
            )


@dataclass(frozen=True, slots=True)
class Rendered:
    """One render result: query text and the bindings that belong to it.

    `parameters` is a new dictionary on each render, so changing it does not reach the
    statement or another result. `unbound_parameters` names the values the caller still
    has to supply. `str()` returns the query text.
    """

    cypher: str
    parameters: dict[str, object]
    unbound_parameters: frozenset[str]

    def __str__(self) -> str:
        """Return the query text."""
        return self.cypher


def _version_tuple(text: str) -> tuple[int, ...]:
    """Return the release components, rejecting a spelling that is not two or three dotted numbers."""
    if not isinstance(text, str) or _RELEASE_PATTERN.fullmatch(text) is None:
        raise UnsupportedFeatureError(
            f"server_version {text!r} is not a dotted release number. Declare '5.26' or '2026.10.2'."
        )
    try:
        return tuple(int(part) for part in text.split("."))
    except ValueError as error:
        raise UnsupportedFeatureError(
            f"server_version {text!r} is not a representable release number. Declare '5.26' or '2026.10.2'."
        ) from error


def _at_least(version: tuple[int, ...], minimum: tuple[int, ...]) -> bool:
    width = max(len(version), len(minimum))
    return version + (0,) * (width - len(version)) >= minimum + (0,) * (width - len(minimum))


__all__ = ["CompiledQuery", "Configuration", "Language", "Rendered", "Statement"]
