"""
An opt-in typed model of labels, relationship types and property names.

A declaration subclasses a core pattern class and names its graph identifier once. Fields
and links build the same core AST nodes as the plain builders, so the build walk, renderer
and parameter handling are unchanged.
"""

from cypher_dsl.model.base import NodeType, RelationshipType, field, rel

__all__ = ["NodeType", "RelationshipType", "field", "rel"]
