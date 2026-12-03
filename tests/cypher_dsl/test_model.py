"""Tests for the opt-in typed model over the core pattern builders."""

from __future__ import annotations

import subprocess
import sys
from datetime import date

import pytest

from cypher_dsl import (
    Configuration,
    DslError,
    InvalidIdentifierError,
    LabelExpression,
    NodePattern,
    RelationshipPattern,
    create,
    has_label,
    label,
    match,
    merge,
    node,
    param,
)
from cypher_dsl.model import NodeType, RelationshipType, field, rel

CONFIG = Configuration(server_version="5.26")


class ActedIn(RelationshipType, type="ACTED_IN"):
    roles = field(list[str])


class Movie(NodeType, label="Movie"):
    title = field(str)
    released = field(date)


class Person(NodeType, label="Person"):
    name = field(str)
    acted_in = rel(ActedIn, Movie)


class RenamedMovie(NodeType, label="Movie"):
    title = field(str, property_name="primaryTitle")
    released = field(date)


class RenamedPerson(NodeType, label="Person"):
    name = field(str)
    acted_in = rel(ActedIn, RenamedMovie)


p = Person.named("p")
m = Movie.named("m")


def test_model_renders_like_plain_builders() -> None:
    p, m = Person.named("p"), Movie.named("m")
    source, target = node("Person", name="p"), node("Movie", name="m")
    model = match(p.acted_in.to(m)).where(p.name == param("name", "Keanu")).returning(m.title, m.released).build()
    plain = (
        match(source.relationship_to(target, "ACTED_IN"))
        .where(source["name"] == param("name", "Keanu"))
        .returning(target["title"], target["released"])
        .build()
    )
    model_render = model.render(CONFIG)
    plain_render = plain.render(CONFIG)
    assert model_render.cypher == plain_render.cypher
    assert model_render.cypher == (
        "MATCH (p:Person)-[:ACTED_IN]->(m:Movie) WHERE p.`name` = $name RETURN m.title, m.released"
    )
    assert model_render.parameters == plain_render.parameters == {"name": "Keanu"}
    assert model_render.unbound_parameters == plain_render.unbound_parameters == frozenset()


def build(person_type, movie_type):
    p, m = person_type.named("p"), movie_type.named("m")
    return match(p.acted_in.to(m)).where(p.name == param("name", "Keanu")).returning(m.title).build()


def test_only_the_property_name_changes_on_rename() -> None:
    original = build(Person, Movie).render(CONFIG)
    renamed = build(RenamedPerson, RenamedMovie).render(CONFIG)
    assert renamed.cypher == original.cypher.replace("m.title", "m.primaryTitle")
    assert renamed.parameters == original.parameters


def test_named_pattern_and_named_relationship_are_core_patterns() -> None:
    p, m = Person.named("p"), Movie.named("m")
    r = p.acted_in.to(m, name="r")
    assert isinstance(m, NodePattern)
    assert isinstance(r, ActedIn)
    assert isinstance(r, RelationshipPattern)
    assert r.start is p
    assert r.endpoint is m
    assert match(m).returning(m).build().render(CONFIG).cypher == "MATCH (m:Movie) RETURN m"
    assert match(r).returning(r.roles).build().render(CONFIG).cypher == (
        "MATCH (p:Person)-[r:ACTED_IN]->(m:Movie) RETURN r.`roles`"
    )
    assert isinstance(m.with_labels("Featured"), Movie)


def test_with_labels_keeps_the_model_type_and_its_fields() -> None:
    featured = Movie.named("m").with_labels("Featured")
    assert isinstance(featured, Movie)
    assert match(featured).returning(featured.title).build().render(CONFIG).cypher == (
        "MATCH (m:Movie:Featured) RETURN m.title"
    )


def test_declared_label_expression_composes_declared_labels() -> None:
    class Film(NodeType, label="Film"):
        title = field(str)

    class Featured(NodeType, label="Featured"):
        pass

    class Title(NodeType, label=Movie.label | Film.label):
        title = field(str)

    class FeaturedMovie(NodeType, label=Movie.label & Featured.label):
        title = field(str)

    titled, featured = Title.named("m"), FeaturedMovie.named("m")
    assert match(titled).returning(titled.title).build().render(CONFIG).cypher == (
        "MATCH (m:Movie|Film) RETURN m.title"
    )
    assert match(featured).returning(featured.title).build().render(CONFIG).cypher == (
        "MATCH (m:Movie&Featured) RETURN m.title"
    )


def test_declared_relationship_type_renders_like_a_string_type() -> None:
    class HasRole(RelationshipType, type="HAS ROLE"):
        pass

    source = node(Person.label, name="p")
    target = node(Movie.label, name="m", properties={"title": param("title", "The Matrix")})
    declared = source.relationship_to(target, HasRole.type)
    plain = source.relationship_to(target, "HAS ROLE")
    actual = match(declared).returning(target).build().render(CONFIG)
    expected = match(plain).returning(target).build().render(CONFIG)
    assert actual.cypher == expected.cypher == ("MATCH (p:Person)-[:`HAS ROLE`]->(m:Movie {title: $title}) RETURN m")
    assert actual.parameters == expected.parameters == {"title": "The Matrix"}
    assert actual.unbound_parameters == expected.unbound_parameters == frozenset()


def test_declared_link_uses_the_same_type_as_an_explicit_pattern() -> None:
    explicit = match(p.relationship_to(m, ActedIn.type)).returning(m.title).build().render(CONFIG)
    link = p.acted_in.to(m)
    linked = match(link).returning(m.title).build().render(CONFIG)
    assert explicit.cypher == linked.cypher
    assert link.relationships[0].type_expression is ActedIn.type


def test_declared_link_ignores_a_class_member_shadowing_type() -> None:
    class Credit(RelationshipType, type="ACTED_IN"):
        type = "application_metadata"

    class Contributor(NodeType, label="Person"):
        credit = rel(Credit, Movie)

    credit = Contributor.named("p").credit.to(m)
    rendered = match(credit).returning(m.title).build().render(CONFIG)
    assert rendered.cypher == "MATCH (p:Person)-[:ACTED_IN]->(m:Movie) RETURN m.title"


def test_declared_relationship_type_composes_with_label_expressions() -> None:
    assert isinstance(ActedIn.type, LabelExpression)
    credit = p.relationship_to(m, ActedIn.type | label("RELATED"))
    rendered = match(credit).returning(m.title).build().render(CONFIG)
    assert rendered.cypher == "MATCH (p:Person)-[:ACTED_IN|RELATED]->(m:Movie) RETURN m.title"


def test_relationship_field_named_type_requires_a_python_alias() -> None:
    with pytest.raises(DslError, match="conflicts with an inherited member"):

        class ConflictingCredit(RelationshipType, type="ACTED_IN"):
            type = field(str)

    class CategorisedCredit(RelationshipType, type="ACTED_IN"):
        type_ = field(str, property_name="type")

    class Contributor(NodeType, label="Person"):
        credit = rel(CategorisedCredit, Movie)

    credit = Contributor.named("p").credit.to(m, name="r")
    rendered = match(credit).returning(credit.type_).build().render(CONFIG)
    assert rendered.cypher == "MATCH (p:Person)-[r:ACTED_IN]->(m:Movie) RETURN r.`type`"


def test_optional_label_is_a_filter_over_the_declared_label() -> None:
    class Featured(NodeType, label="Featured"):
        pass

    movie = Movie.named("m")
    statement = match(movie).where(has_label(movie, Featured.label)).returning(movie.title).build()
    assert statement.render(CONFIG).cypher == "MATCH (m:Movie) WHERE m:Featured RETURN m.title"


def test_model_pattern_renders_in_create() -> None:
    p, m = Person.named("p"), Movie.named("m")
    statement = create(p.acted_in.to(m)).build()
    assert statement.render(CONFIG).cypher == "CREATE (p:Person)-[:ACTED_IN]->(m:Movie)"


def test_model_pattern_renders_in_merge() -> None:
    p, m = Person.named("p"), Movie.named("m")
    statement = merge(p.acted_in.to(m, name="r")).build()
    assert statement.render(CONFIG).cypher == "MERGE (p:Person)-[r:ACTED_IN]->(m:Movie)"


def test_missing_field_raises_attribute_error() -> None:
    with pytest.raises(AttributeError, match="titel"):
        _ = m.titel


def test_anonymous_link_has_no_property_reference() -> None:
    with pytest.raises(DslError, match="anonymous relationship"):
        _ = p.acted_in.to(m).roles


@pytest.mark.parametrize("wrong_target", [Person.named("other"), node("Movie", name="other")])
def test_link_rejects_wrong_target(wrong_target) -> None:
    with pytest.raises(DslError, match="Expected a Movie target"):
        p.acted_in.to(wrong_target)


def test_class_declaration_rejects_an_inherited_member_collision() -> None:
    with pytest.raises(DslError, match="properties"):

        class InvalidMovie(NodeType, label="Movie"):
            properties = field(str)


def test_class_declaration_rejects_a_private_member_name() -> None:
    with pytest.raises(DslError, match="private"):

        class PrivateMovie(NodeType, label="Movie"):
            _title = field(str)


def test_class_declaration_rejects_an_inherited_link_collision() -> None:
    with pytest.raises(DslError, match="variable"):

        class InvalidPerson(NodeType, label="Person"):
            variable = rel(ActedIn, Movie)


@pytest.mark.parametrize("slots", [("note",), ["note"], {"note": None}, ("__dict__",)])
def test_model_declaration_rejects_non_empty_slots(slots) -> None:
    with pytest.raises(DslError, match="__slots__"):

        class MutableMovie(NodeType, label="Movie"):
            __slots__ = slots
            title = field(str)


@pytest.mark.parametrize("slots", ["", "note"])
def test_model_declaration_rejects_string_slots(slots) -> None:
    with pytest.raises(DslError, match="string"):

        class StringSlotMovie(NodeType, label="Movie"):
            __slots__ = slots
            title = field(str)


def test_model_declaration_rejects_non_iterable_slots() -> None:
    with pytest.raises(DslError, match="iterable"):

        class MalformedSlotMovie(NodeType, label="Movie"):
            __slots__ = 1
            title = field(str)


def test_model_declaration_allows_absent_slots() -> None:
    class AbsentMovie(NodeType, label="Movie"):
        title = field(str)

    absent = AbsentMovie.named("m")
    assert not hasattr(absent, "__dict__")
    assert absent.title.key.value == "title"


@pytest.mark.parametrize("slots", [(), [], {}, set(), iter(())])
def test_model_declaration_allows_empty_slots(slots) -> None:
    class EmptySlotMovie(NodeType, label="Movie"):
        __slots__ = slots
        title = field(str)

    empty = EmptySlotMovie.named("m")
    assert not hasattr(empty, "__dict__")
    assert empty.title.key.value == "title"


def test_model_declaration_allows_exhausted_slot_iterator() -> None:
    slots = iter(("note",))
    _ = next(slots)

    class ExhaustedSlotMovie(NodeType, label="Movie"):
        __slots__ = slots
        title = field(str)

    exhausted = ExhaustedSlotMovie.named("m")
    assert not hasattr(exhausted, "__dict__")
    assert exhausted.title.key.value == "title"


def test_model_declaration_rejects_multiple_bases() -> None:
    class QueryHelpers:
        pass

    with pytest.raises(DslError, match="one base"):

        class MixedMovie(NodeType, QueryHelpers, label="Movie"):
            title = field(str)

    with pytest.raises(DslError, match="one base"):

        class MixinFirstMovie(QueryHelpers, NodeType, label="Movie"):
            title = field(str)

    with pytest.raises(DslError, match="one base"):

        class MixedRelationship(RelationshipType, QueryHelpers, type="ACTED_IN"):
            roles = field(list[str])


def test_reused_field_is_rejected_across_classes() -> None:
    shared = field(str)

    class FirstMovie(NodeType, label="Movie"):
        title = shared

    with pytest.raises(DslError, match="already declared"):

        class SecondMovie(NodeType, label="Movie"):
            caption = shared


def test_reused_field_is_rejected_under_two_names_in_one_class() -> None:
    shared = field(str)
    with pytest.raises(DslError, match="already declared"):

        class MovieWithCaption(NodeType, label="Movie"):
            title = shared
            caption = shared


def test_reused_field_with_property_name_is_rejected() -> None:
    shared = field(str, property_name="title")

    class FirstMovie(NodeType, label="Movie"):
        title = shared

    with pytest.raises(DslError, match="already declared"):

        class SecondMovie(NodeType, label="Movie"):
            title = shared


def test_field_declared_inside_a_nested_declaration_cannot_be_declared_again() -> None:
    shared = field(str)

    class NestedDeclaration:
        related: type | None = None

        def __set_name__(self, owner, name):
            class Related(NodeType, label="Movie"):
                caption = shared

            self.related = Related

    nested = NestedDeclaration()
    with pytest.raises(DslError, match="already declared"):

        class Outer(NodeType, label="Movie"):
            declaration = nested
            title = shared

    assert nested.related is not None
    assert nested.related.named("m").caption.key.value == "caption"


def test_rel_rejects_placeholder_model_bases() -> None:
    with pytest.raises(DslError, match="RelationshipType"):
        rel(RelationshipType, Movie)
    with pytest.raises(DslError, match="NodeType"):
        rel(ActedIn, NodeType)


def test_relationship_declaration_rejects_a_link_member() -> None:
    with pytest.raises(DslError, match="link"):

        class InvalidRelationship(RelationshipType, type="ACTED_IN"):
            link = rel(ActedIn, Movie)


@pytest.mark.parametrize("build_pattern", [lambda: m, lambda: p.acted_in.to(m, name="r")])
def test_model_pattern_is_immutable(build_pattern) -> None:
    pattern = build_pattern()
    assert not hasattr(pattern, "__dict__")
    with pytest.raises(AttributeError):
        pattern.note = "not a pattern field"
    slot = "variable" if isinstance(pattern, NodePattern) else "relationships"
    with pytest.raises(AttributeError):
        setattr(pattern, slot, getattr(pattern, slot))


def test_explicit_property_name_uses_core_quoting() -> None:
    class QuotedMovie(NodeType, label="Movie"):
        title = field(str, property_name="screen title")

    quoted = QuotedMovie.named("m")
    assert match(quoted).returning(quoted.title).build().render(CONFIG).cypher == (
        "MATCH (m:Movie) RETURN m.`screen title`"
    )


def test_property_name_is_validated_at_declaration() -> None:
    with pytest.raises(InvalidIdentifierError):

        class EmptyNameMovie(NodeType, label="Movie"):
            title = field(str, property_name="")


def test_declaration_validates_the_graph_name() -> None:
    with pytest.raises(InvalidIdentifierError):

        class UnnamedMovie(NodeType, label=""):
            title = field(str)

    with pytest.raises(InvalidIdentifierError):

        class Untyped(RelationshipType, type=""):
            roles = field(list[str])


def test_core_import_does_not_load_model() -> None:
    code = """
import sys, cypher_dsl
assert 'cypher_dsl.model' not in sys.modules
assert not {'NodeType', 'RelationshipType', 'field', 'rel'} & set(cypher_dsl.__all__)
"""
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
