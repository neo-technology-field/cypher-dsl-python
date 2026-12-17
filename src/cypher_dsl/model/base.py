"""The node and relationship bases and the field and link declarations they accept."""

from __future__ import annotations

from typing import Any, ClassVar, Generic, Self, TypeVar, overload

from cypher_dsl.errors import DslError
from cypher_dsl.expressions.base import SymbolicName
from cypher_dsl.expressions.labels import DynamicLabel, LabelExpression, LabelName
from cypher_dsl.expressions.properties import Property
from cypher_dsl.expressions.values import validate_name
from cypher_dsl.patterns.nodes import NodePattern
from cypher_dsl.patterns.relationships import RelationshipPattern

ValueT = TypeVar("ValueT")
TargetT = TypeVar("TargetT", bound="NodeType")
RelT = TypeVar("RelT", bound="RelationshipType")


class _Field(Generic[ValueT]):
    """
    A property declared on a model class.

    Class access returns the field itself; instance access returns a ``Property`` for the
    property name through the instance's variable. ``value_type`` is kept as supplied and
    is not checked against values or expressions.
    """

    value_type: object
    _property_name: str | None
    _bound: bool

    __slots__ = ("value_type", "_property_name", "_bound")

    def __init__(self, value_type: object, property_name: str | None = None) -> None:
        if property_name is not None:
            validate_name(property_name)
        self.value_type = value_type
        self._property_name = property_name
        self._bound = False

    def __set_name__(self, owner: type[Any], name: str) -> None:
        if self._bound:
            raise DslError(
                "This field is already declared under another Python name. "
                "Declare a second field() to read the same property again."
            )
        property_name = name if self._property_name is None else self._property_name
        validate_name(property_name)
        self._property_name = property_name
        self._bound = True

    @overload
    def __get__(self, instance: None, owner: type[Any] | None = None) -> _Field[ValueT]: ...

    @overload
    def __get__(
        self,
        instance: NodePattern | RelationshipPattern,
        owner: type[Any] | None = None,
    ) -> Property: ...

    def __get__(
        self,
        instance: NodePattern | RelationshipPattern | None,
        owner: type[Any] | None = None,
    ) -> _Field[ValueT] | Property:
        if instance is None:
            return self
        property_name = self._property_name
        if property_name is None:
            raise DslError("This field is not bound to a class.")
        return Property(instance.as_expression(), SymbolicName(property_name))


class _BoundLink(Generic[TargetT, RelT]):
    """
    A declared link bound to one source pattern.

    ``to`` checks the target class and returns the declared relationship model.
    """

    _source: NodePattern
    _target: type[TargetT]
    _relationship: type[RelT]

    __slots__ = ("_source", "_target", "_relationship")

    def __init__(self, source: NodePattern, target: type[TargetT], relationship: type[RelT]) -> None:
        self._source = source
        self._target = target
        self._relationship = relationship

    def to(self, target: TargetT, name: str | None = None) -> RelT:
        """
        Return a relationship of the declared type from the bound source to ``target``.

        Args:
            target: A named pattern of the declared target class.
            name: The relationship variable. Leave it out for an anonymous relationship.

        Raises:
            DslError: If ``target`` is not an instance of the declared target class, or the
                core builder returns a chain instead of one relationship.
        """
        if not isinstance(target, self._target):
            raise DslError(f"Expected a {self._target.__name__} target, not {type(target).__name__}.")
        # A class member can shadow the public accessor without changing the declared type.
        pattern = self._source.relationship_to(target, self._relationship._type_expression, name)
        if len(pattern.relationships) != 1:
            raise DslError("A model link must produce one relationship, not a chain.")
        return self._relationship(pattern.relationships)


class _Link(Generic[TargetT, RelT]):
    """
    A declared outgoing link between two model classes.

    On instance access the link returns a ``_BoundLink`` that constructs the declared
    relationship type for the given target.
    """

    _relationship: type[RelT]
    _target: type[TargetT]

    __slots__ = ("_relationship", "_target")

    def __init__(self, relationship: type[RelT], target: type[TargetT]) -> None:
        self._relationship = relationship
        self._target = target

    @overload
    def __get__(self, instance: None, owner: type[Any] | None = None) -> _Link[TargetT, RelT]: ...

    @overload
    def __get__(
        self,
        instance: NodePattern,
        owner: type[Any] | None = None,
    ) -> _BoundLink[TargetT, RelT]: ...

    def __get__(
        self,
        instance: NodePattern | None,
        owner: type[Any] | None = None,
    ) -> _Link[TargetT, RelT] | _BoundLink[TargetT, RelT]:
        if instance is None:
            return self
        return _BoundLink(instance, self._target, self._relationship)


class _ModelMeta(type):
    """
    Metaclass that keeps model patterns free of a per-instance dictionary.

    It supplies canonical empty ``__slots__``, requires one base, refuses a non-empty slot
    declaration, refuses a field or link that uses a private name or shadows a core member,
    refuses a link on a non-node declaration, and passes the declaration's class keyword to
    ``__init_subclass__``. A refused declaration raises `DslError` on every supported
    release, including where the interpreter wraps an error raised in ``__set_name__``.
    """

    def __new__(
        mcls,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, Any],
        **keywords: Any,
    ) -> Any:
        if len(bases) != 1:
            raise DslError(
                "A model declaration must have exactly one base. Mixins and multiple inheritance are not supported."
            )
        if "__slots__" in namespace:
            slots = namespace["__slots__"]
            if isinstance(slots, str):
                raise DslError(
                    "A model class's __slots__ cannot be a string. A string names one slot. "
                    "Leave __slots__ out or use an empty iterable."
                )
            try:
                iterator = iter(slots)
            except TypeError:
                raise DslError(
                    f"A model class's __slots__ must be absent or an empty iterable, not {type(slots).__name__}."
                ) from None
            try:
                next(iterator)
            except StopIteration:
                pass
            else:
                raise DslError(
                    "A model class cannot declare non-empty __slots__. The model fixes the instance "
                    "layout so that a pattern cannot gain writable application attributes."
                )
        namespace["__slots__"] = ()
        base = bases[0]
        for member_name, value in namespace.items():
            if not isinstance(value, (_Field, _Link)):
                continue
            if member_name.startswith("_"):
                raise DslError(
                    f"The model member {member_name!r} uses a private name. "
                    "Leave the leading underscore to the model implementation."
                )
            if member_name in dir(base):
                raise DslError(
                    f"The model member {member_name!r} conflicts with an inherited member of {base.__name__}."
                )
            if isinstance(value, _Link) and not issubclass(base, NodePattern):
                raise DslError(f"The link member {member_name!r} can only be declared on a node model.")
        try:
            return super().__new__(mcls, name, bases, namespace, **keywords)
        except RuntimeError as error:
            # CPython 3.11 wraps an error raised in a descriptor's __set_name__ in a
            # RuntimeError. 3.12 and later let it through. Unwrap the declaration error so
            # a bad model fails the same way on every supported release.
            cause = error.__cause__ or error.__context__
            if isinstance(cause, DslError):
                raise cause from None
            raise


class _DeclaredLabel:
    """Read access to the label expression a node model declared."""

    __slots__ = ()

    def __get__(self, instance: NodePattern | None, owner: type[NodeType]) -> LabelExpression:
        return owner._label_expression


class _DeclaredType:
    """Read access to the type expression a relationship model declared."""

    __slots__ = ()

    def __get__(self, instance: RelationshipPattern | None, owner: type[RelationshipType]) -> LabelExpression:
        return owner._type_expression


class NodeType(NodePattern, metaclass=_ModelMeta):
    """
    A node pattern that declares its labels on the class.

    Declare a subclass with ``label=``, giving one name or a label expression built from
    names. The expression is readable as the class's ``label``, and ``named`` returns an
    instance with a variable, so a field resolves through that variable.
    """

    __slots__ = ()

    _label_expression: ClassVar[LabelExpression]
    label = _DeclaredLabel()

    def __init_subclass__(cls, label: str | LabelExpression, **kwargs: Any) -> None:
        cls._label_expression = LabelName(SymbolicName(label)) if isinstance(label, str) else label
        super().__init_subclass__(**kwargs)

    @classmethod
    def named(cls, name: str) -> Self:
        """Return an instance of this model with ``name`` as its variable.

        The instance carries the declared labels. To refer to a name an earlier read clause
        bound, use the core ``node(name=...)`` builder, which carries no label.
        """
        return cls(cls._label_expression, SymbolicName(name))

    def with_labels(self, *labels: str | DynamicLabel) -> Self:
        """Return a copy with further labels that is still an instance of this model."""
        extended = super().with_labels(*labels)
        return type(self)(extended.label_expression, extended.variable, extended.properties, extended.predicate)


class RelationshipType(RelationshipPattern, metaclass=_ModelMeta):
    """
    A relationship pattern that names its type on the class.

    Declare a subclass with ``type=``. The declaration exposes the type expression it built as
    ``type``, which ``relationship_to``, ``relationship_from``, ``relationship_with`` and
    ``relationship_pattern`` accept. A link's ``to`` call constructs an instance, which holds the
    same ``Relationship`` tuple as a core relationship pattern.
    """

    __slots__ = ()

    _type_expression: ClassVar[LabelName]
    type = _DeclaredType()

    def __init_subclass__(cls, type: str, **kwargs: Any) -> None:
        cls._type_expression = LabelName(SymbolicName(type))
        super().__init_subclass__(**kwargs)


def field(value_type: object, property_name: str | None = None) -> _Field[Any]:
    """
    Declare a property on a model class.

    ``value_type`` is declaration metadata. ``property_name`` is the name the property has
    in the graph and defaults to the Python attribute name. The field reads as a
    ``Property`` on an instance and does not inspect the attribute's value.

    Args:
        value_type: The declared Python type of the property value.
        property_name: The property name in the graph. Defaults to the attribute name.

    Returns:
        The field, whose property name is fixed when Python creates the declaring class.

    Raises:
        cypher_dsl.errors.InvalidIdentifierError: If ``property_name`` cannot be a Cypher
            identifier.
    """
    return _Field(value_type, property_name)


def rel(relationship: type[RelT], target: type[TargetT]) -> _Link[TargetT, RelT]:
    """
    Declare an outgoing link to a node model.

    Args:
        relationship: The relationship model class the link creates.
        target: The node model class the link accepts as its target.

    Returns:
        The link, which resolves to a bound relationship on an instance.

    Raises:
        cypher_dsl.errors.DslError: If ``relationship`` is ``RelationshipType`` itself or
            ``target`` is ``NodeType`` itself.
    """
    if relationship is RelationshipType:
        raise DslError("rel() requires a concrete RelationshipType declaration, not RelationshipType itself.")
    if target is NodeType:
        raise DslError("rel() requires a concrete NodeType declaration, not NodeType itself.")
    return _Link(relationship, target)


__all__ = ["NodeType", "RelationshipType", "field", "rel"]
