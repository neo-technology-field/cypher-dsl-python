API reference
=============

.. meta::
   :description: Lists every public class and function with its signature and docstring in
      the full reference, where the anchor for a name leads to its entry

The public surface is the ``cypher_dsl`` package itself. Every name in the section
below is importable from ``cypher_dsl`` directly. The exception classes are also
importable from ``cypher_dsl.errors``.

Names in ``cypher_dsl``
-----------------------

.. autoapimodule:: cypher_dsl
   :members:
   :show-inheritance:
   :member-order: bysource

Exceptions
----------

.. autoapimodule:: cypher_dsl.errors
   :members:
   :show-inheritance:
   :member-order: bysource

The model subpackage
--------------------

The model names are imported from ``cypher_dsl.model`` and are not part of the top-level
package. The :doc:`model guide <model>` explains the declarations and the rendered text
they produce.

.. autoapimodule:: cypher_dsl.model
   :members: NodeType, RelationshipType, field, rel
   :show-inheritance:
   :member-order: bysource
