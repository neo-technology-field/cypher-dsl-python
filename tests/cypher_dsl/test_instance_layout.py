"""
Instance layout of every class the package defines.

The package keeps instances free of a per-instance dictionary: every class declares
``__slots__`` by hand or through ``slots=True``. The check is behavioural, so a base class
that restores a dictionary for its subclasses is caught through the subclasses that inherit
it. Instances are allocated with ``object.__new__`` so that a class-specific ``__new__``
cannot decide the outcome.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from enum import Enum

import pytest

import cypher_dsl
from cypher_dsl.ast import AstNode


def _package_classes() -> set[type]:
    """Return every class the package defines, each exactly once."""
    found: set[type] = set()
    modules = [cypher_dsl]
    for module_info in pkgutil.walk_packages(cypher_dsl.__path__, "cypher_dsl."):
        modules.append(importlib.import_module(module_info.name))
    for module in modules:
        for value in vars(module).values():
            if not isinstance(value, type):
                continue
            if value.__module__ == "cypher_dsl" or value.__module__.startswith("cypher_dsl."):
                found.add(value)
    return found


def _checkable(cls: type) -> bool:
    """
    Return whether an instance of the class takes part in the layout check.

    Exceptions and enums are outside this layout policy: exceptions always carry a
    dictionary, and enum members are class attributes. Metaclasses are outside it too:
    their instances are classes, whose dictionary is the class namespace, and
    ``object.__new__`` is not an allocator for them. Abstract classes are covered through
    their concrete subclasses, which inherit any dictionary a base fails to prevent.
    """
    if inspect.isabstract(cls) or issubclass(cls, type):
        return False
    return not issubclass(cls, (BaseException, Enum))


_LAYOUT_CLASSES = sorted(
    (cls for cls in _package_classes() if _checkable(cls)),
    key=lambda cls: (cls.__module__, cls.__qualname__),
)


@pytest.mark.parametrize("cls", _LAYOUT_CLASSES, ids=lambda cls: f"{cls.__module__}.{cls.__qualname__}")
def test_instances_carry_no_dictionary(cls: type) -> None:
    """A per-instance dictionary would reintroduce the memory cost the layout avoids."""
    assert not hasattr(object.__new__(cls), "__dict__")


@pytest.mark.parametrize("cls", _LAYOUT_CLASSES, ids=lambda cls: f"{cls.__module__}.{cls.__qualname__}")
def test_declared_slots_follow_the_field_order(cls: type) -> None:
    """A reader sees one order: the fields as declared, then the slots in the same order."""
    slots = cls.__dict__.get("__slots__", ())
    if isinstance(slots, str):
        slots = (slots,)
    annotations = inspect.get_annotations(cls)
    fields = [
        name
        for name, annotation in annotations.items()
        if not name.startswith("__") and "ClassVar" not in str(annotation)
    ]
    if not slots or not fields:
        return
    assert list(slots) == [name for name in fields if name in slots]


_NODE_CLASSES = [cls for cls in _LAYOUT_CLASSES if cls is not AstNode and issubclass(cls, AstNode)]


@pytest.mark.parametrize("cls", _NODE_CLASSES, ids=lambda cls: f"{cls.__module__}.{cls.__qualname__}")
def test_a_node_with_fields_has_its_own_repr(cls: type) -> None:
    """A fieldless leaf may print its class name; a node with fields must show them."""
    annotations = inspect.get_annotations(cls)
    fields = [
        name
        for name, annotation in annotations.items()
        if not name.startswith("__") and "ClassVar" not in str(annotation)
    ]
    if not fields:
        return
    owner = next(base for base in cls.__mro__ if "__repr__" in base.__dict__)
    assert owner is not AstNode


def test_package_classes_include_root_definitions(monkeypatch: pytest.MonkeyPatch) -> None:
    """A class defined only in the package root is discovered."""

    class RootOnly:
        __slots__ = ()

    RootOnly.__module__ = cypher_dsl.__name__
    monkeypatch.setattr(cypher_dsl, "_LayoutRootOnly", RootOnly, raising=False)
    assert RootOnly in _package_classes()


def test_metaclasses_are_excluded_but_ordinary_model_classes_are_not() -> None:
    """A metaclass instance is a class, not a pattern instance; model classes still count."""
    from cypher_dsl.model import NodeType, RelationshipType

    class Ordinary:
        __slots__ = ()

    class ModelMeta(type):
        __slots__ = ()

    assert not _checkable(ModelMeta)
    assert _checkable(Ordinary)
    assert _checkable(NodeType)
    assert _checkable(RelationshipType)
