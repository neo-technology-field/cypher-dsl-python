"""The renderer facade and the query types it accepts."""

from __future__ import annotations

from typing import TypeAlias

from cypher_dsl.builder import Builder
from cypher_dsl.errors import UnsupportedFeatureError
from cypher_dsl.fragment import CypherWriter
from cypher_dsl.parameters import Requirement, WalkState
from cypher_dsl.scope import Scope
from cypher_dsl.statement import (
    _LANGUAGE_FLOORS,
    CompiledQuery,
    Configuration,
    Language,
    Rendered,
    _at_least,
    _version_tuple,
)
from cypher_dsl.statements.composition import UnionDraft

_LANGUAGE_PREFIXES = {Language.CYPHER_5: "CYPHER 5", Language.CYPHER_25: "CYPHER 25"}

RenderInput: TypeAlias = Builder | CompiledQuery | UnionDraft


class Renderer:
    """A stateless facade over one immutable configuration.

    Build one with `Renderer.get` and reuse it. `render` accepts a `Builder`, a
    `CompiledQuery` or a `UnionDraft`, and finalises a builder or draft on the way in.

    Example:
        >>> from cypher_dsl import Configuration, Renderer, match, node, param
        >>> person = node("Person", name="p")
        >>> statement = match(person).where(person["rating"] > param("min_rating")).returning(person)
        >>> rendered = Renderer.get(Configuration(server_version="5.26")).render(statement)
        >>> (rendered.cypher, rendered.unbound_parameters)
        ('MATCH (p:Person) WHERE p.rating > $min_rating RETURN p', frozenset({'min_rating'}))
    """

    __slots__ = ("_configuration",)

    def __init__(self, configuration: Configuration) -> None:
        if not isinstance(configuration, Configuration):
            raise UnsupportedFeatureError(f"Renderer needs a Configuration, not {type(configuration).__name__}.")
        self._configuration = configuration

    @classmethod
    def get(cls, configuration: Configuration) -> Renderer:
        """Return a renderer for a configuration.

        The configuration is validated when it is built, so this call only wraps it.
        """
        return cls(configuration)

    def render(self, query: RenderInput) -> Rendered:
        """Render a builder, a draft or a compiled query.

        A builder or a draft is finalised here, so a body that needs an enclosing binding
        unavailable at its own root fails at this call. A compiled query is rendered by
        walking its clauses once more under the root scope. Each call returns a `Rendered`
        with a fresh parameter dictionary. A requirement the configuration does not meet
        raises `UnsupportedFeatureError` before any text is produced.
        """
        statement = self._statement(query)
        target = _Target(
            _version_tuple(self._configuration.server_version),
            self._configuration.server_version,
            self._configuration.language,
        )
        language = target.resolve(statement.requirements)
        state = WalkState()
        writer = CypherWriter(state)
        statement.build_cypher(Scope.root(), writer)
        body = writer.finish().render(
            pretty=self._configuration.pretty_print,
            always_escape_names=self._configuration.always_escape_names,
        )
        prefix = f"{language} " if language else ""
        cypher = f"{prefix.rstrip()}\n{body}" if prefix and self._configuration.pretty_print else prefix + body
        return Rendered(
            cypher=cypher,
            parameters=statement.parameters,
            unbound_parameters=statement.unbound_parameters,
        )

    @staticmethod
    def _statement(query: object) -> CompiledQuery:
        if isinstance(query, CompiledQuery):
            return query
        if isinstance(query, (Builder, UnionDraft)):
            return query.build()
        raise UnsupportedFeatureError(
            f"Rendering takes a Builder, a UnionDraft or a CompiledQuery, not {type(query).__name__}."
        )


class _Target:
    """One declared release and language choice, checked against each requirement."""

    __slots__ = ("declared_version", "language", "version")

    def __init__(self, version: tuple[int, ...], declared_version: str, language: Language) -> None:
        self.version = version
        self.declared_version = declared_version
        self.language = language

    def resolve(self, requirements: tuple[Requirement, ...]) -> str | None:
        """Check every requirement and return the language the text names, if any."""
        pins: dict[str, list[str]] = {}
        for requirement in requirements:
            if not _at_least(self.version, requirement.minimum_version):
                raise UnsupportedFeatureError(
                    f"{requirement.capability} requires Neo4j {_format_version(requirement.minimum_version)} or later. "
                    f"Target: server_version {self.declared_version}."
                )
            if requirement.language is None:
                continue
            language = _normalise_language(requirement.language)
            floor = _LANGUAGE_FLOORS.get(language)
            if floor is None:
                raise UnsupportedFeatureError(
                    f"{requirement.capability} pins unknown Cypher language {requirement.language!r}."
                )
            if not _at_least(self.version, floor):
                raise UnsupportedFeatureError(
                    f"{requirement.capability} requires {language}, "
                    f"which Neo4j {self.declared_version} does not support."
                )
            if self.language not in (Language.AUTO, Language.NONE) and _LANGUAGE_PREFIXES[self.language] != language:
                raise UnsupportedFeatureError(
                    f"{requirement.capability} requires {language}, "
                    f"but language is set to {_LANGUAGE_PREFIXES[self.language]}. Omit language or select {language}."
                )
            pins.setdefault(language, []).append(requirement.capability)
        if len(pins) > 1:
            details = "; ".join(
                f"{', '.join(capabilities)} require {language}" for language, capabilities in pins.items()
            )
            raise UnsupportedFeatureError(f"Conflicting Cypher language pins: {details}.")
        if self.language is Language.NONE:
            return None
        if self.language is not Language.AUTO:
            return _LANGUAGE_PREFIXES[self.language]
        return next(iter(pins), None)


def _normalise_language(language: str) -> str:
    return " ".join(language.strip().split()).upper()


def _format_version(version: tuple[int, ...]) -> str:
    """Return a release spelling that keeps a two-digit calendar month."""
    major, *rest = version
    if major >= 2000 and rest:
        return f"{major}.{rest[0]:02d}" + ("." + ".".join(str(part) for part in rest[1:]) if len(rest) > 1 else "")
    return ".".join(str(part) for part in version)


__all__ = ["RenderInput", "Renderer"]
