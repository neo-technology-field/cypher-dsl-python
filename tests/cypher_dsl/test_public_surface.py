"""Public-surface snapshot.

In Python every non-underscore member is public, so this file records the names the package
exports and the public methods `Builder` defines. The snapshot changes only when the public
surface is deliberately redefined. Every recorded name must resolve on the package and
appear in its ``__all__``, and the construction facade in ``cypher_dsl.api`` must re-export
the same objects rather than define a second surface.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Final

import cypher_dsl
import cypher_dsl.api
from cypher_dsl import Builder

# The fixture began as the legacy facade at this commit, the last tree before the pipeline
# flip. It now records the public surface and changes only when that surface is deliberately
# redefined.
FIXTURE: Final = Path(__file__).with_name("frozen_public_surface.json")
_FROZEN: Final = json.loads(FIXTURE.read_text(encoding="utf-8"))
FROZEN_EXPORTS: Final = tuple(_FROZEN["exports"])
FROZEN_BUILDER_METHODS: Final = frozenset(_FROZEN["builder_methods"])


def _public_methods(cls: type) -> set[str]:
    """Return the public callable names one builder class defines itself."""
    return {name for name, member in vars(cls).items() if callable(member) and not name.startswith("_")}


def test_every_frozen_export_resolves_on_the_package() -> None:
    """Every name the frozen facade exported is a public name of this package."""
    missing = sorted(name for name in FROZEN_EXPORTS if not hasattr(cypher_dsl, name))
    assert missing == []

    not_public = sorted(name for name in FROZEN_EXPORTS if name not in cypher_dsl.__all__)
    assert not_public == []


def test_builder_exposes_exactly_the_frozen_public_methods() -> None:
    """The builder has every frozen public method and no extra one."""
    assert _public_methods(Builder) == set(FROZEN_BUILDER_METHODS)


def test_the_construction_facade_re_exports_the_package() -> None:
    """``cypher_dsl.api`` names the same objects, so it is not a second surface."""
    assert cypher_dsl.api.__all__
    not_public = sorted(name for name in cypher_dsl.api.__all__ if name not in cypher_dsl.__all__)
    assert not_public == []
    foreign = sorted(
        name for name in cypher_dsl.api.__all__ if getattr(cypher_dsl, name) is not getattr(cypher_dsl.api, name)
    )
    assert foreign == []
