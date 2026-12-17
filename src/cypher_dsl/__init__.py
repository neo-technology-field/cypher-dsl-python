"""
Construct and render Cypher queries from Python syntax objects.

The package is the public facade: every exported name is listed in ``__all__``, so a
missing export fails at import time in a test rather than later as a missing attribute.

Common tasks and the builders that serve them:

- Start a statement: ``match``, ``optional_match``, ``create``, ``merge``, ``unwind``,
  ``returning``, ``with_``, ``call_procedure``, ``optional_call_procedure``.
- Describe a pattern: ``node``, ``relationship_pattern``, ``path_phrase``, ``label``,
  ``dynamic_label``.
- Filter rows: the ``where`` method, ``condition``, ``raw``, ``exists``, ``path_pattern``,
  ``has_label``, ``is_labeled``, ``is_not_labeled``, ``is_type``, ``is_not_type``,
  ``all_``, ``any_``, ``none``, ``single``.
- Project columns: ``returning``, ``with_``, ``count``, ``collect_subquery``, ``case``,
  ``case_when``, ``list_comprehension``, ``pattern_comprehension``, ``map_projection``,
  ``asc``, ``desc``.
- Bind a value: ``param`` binds a parameter, ``lit`` renders a Python value as a Cypher
  literal, ``name`` references a variable.
- Choose a target: ``Configuration``, ``Language``.
- Render: ``Renderer.get(configuration).render(statement)`` or
  ``statement.render(configuration)``.
- Compose queries: ``with_``, ``union``, ``call``, ``optional_call``.
"""

from cypher_dsl.ast import AstNode
from cypher_dsl.builder import Builder, StatementBuilder, returning, with_
from cypher_dsl.clauses.assignments import (
    Assignment,
    LabelUpdate,
    Update,
    UpdateKind,
    assign,
    set_labels,
    update_properties,
)
from cypher_dsl.clauses.base import Clause
from cypher_dsl.clauses.call_procedure import (
    ProcedureCallClause,
    YieldItem,
    call_procedure,
    optional_call_procedure,
)
from cypher_dsl.clauses.call_subquery import SubqueryCallClause, call, optional_call
from cypher_dsl.clauses.create import CreateClause, create
from cypher_dsl.clauses.delete import DeleteClause
from cypher_dsl.clauses.in_transactions import DisjointBy, InTransactions, OnError, RetryOnError
from cypher_dsl.clauses.match import MatchClause, match, optional_match
from cypher_dsl.clauses.merge import MergeAction, MergeClause, merge
from cypher_dsl.clauses.remove import RemoveClause, RemoveTarget
from cypher_dsl.clauses.return_ import ReturnClause
from cypher_dsl.clauses.search import FulltextSearch, Search, VectorSearch
from cypher_dsl.clauses.set_ import SetClause
from cypher_dsl.clauses.unwind import UnwindClause, unwind
from cypher_dsl.clauses.where import Where
from cypher_dsl.clauses.with_ import WithClause
from cypher_dsl.errors import (
    ConflictingParameterError,
    DslError,
    EmptyPatternError,
    InvalidClauseOrderError,
    InvalidIdentifierError,
    InvalidLiteralError,
    UnsupportedFeatureError,
)
from cypher_dsl.expressions.base import (
    ConditionInput,
    Expression,
    ExpressionInput,
    LiteralInput,
    NamedExpression,
    Precedence,
    ProjectionInput,
    coerce_condition,
    coerce_expression,
    condition,
)
from cypher_dsl.expressions.collections import ListExpression, MapExpression, list_, map_
from cypher_dsl.expressions.comprehensions import (
    ListComprehension,
    PatternComprehension,
    QuantifiedListPredicate,
    ReduceExpression,
    all_,
    any_,
    list_comprehension,
    none,
    pattern_comprehension,
    reduce,
    single,
)
from cypher_dsl.expressions.conditionals import Case, CaseWhen, case, case_when
from cypher_dsl.expressions.functions import (
    Asterisk,
    ElementId,
    FunctionInvocation,
    RawExpression,
    asterisk,
    coalesce,
    count,
    element_id,
    fn,
    head,
    length,
    nodes,
    properties,
    raw,
    relationships,
    size,
    to_boolean,
    to_boolean_or_null,
    to_float,
    to_float_or_null,
    to_integer,
    to_integer_or_null,
    type_,
)
from cypher_dsl.expressions.label_predicates import (
    HasLabel,
    IsLabeled,
    has_label,
    is_labeled,
    is_not_labeled,
)
from cypher_dsl.expressions.labels import (
    ANY_LABEL,
    DynamicLabel,
    LabelExpression,
    LabelName,
    dynamic_label,
    label,
    label_all,
    label_any,
)
from cypher_dsl.expressions.map_projections import MapProjection, map_projection
from cypher_dsl.expressions.operators import (
    BinaryOperation,
    BooleanOperation,
    Comparison,
    Condition,
    UnaryOperation,
    boolean_operation,
    concat,
    contains,
    ends_with,
    in_,
    matches,
    starts_with,
)
from cypher_dsl.expressions.path_patterns import PathPatternExpression, path_pattern
from cypher_dsl.expressions.properties import Property, SubscriptExpression
from cypher_dsl.expressions.subqueries import (
    CollectExpression,
    CountExpression,
    ExistsExpression,
    SubqueryExpression,
    collect_subquery,
    count_subquery,
    exists,
)
from cypher_dsl.expressions.value_types import TypePredicate, is_not_type, is_type
from cypher_dsl.expressions.values import (
    AliasedExpression,
    Literal,
    Parameter,
    SortItem,
    SortOrder,
    SymbolicName,
    Variable,
    asc,
    desc,
    lit,
    name,
    param,
)
from cypher_dsl.fragment import CypherFragment, CypherWriter
from cypher_dsl.parameters import (
    UNBOUND,
    FrozenValue,
    ParameterCollector,
    Requirement,
    Unbound,
    WalkState,
    freeze_value,
    thaw_value,
)
from cypher_dsl.patterns.graph_pattern import GraphPattern
from cypher_dsl.patterns.nodes import NodePattern, PatternElement, node
from cypher_dsl.patterns.phrases import PathPhrase, PathSegment, path_phrase
from cypher_dsl.patterns.properties import PatternProperties
from cypher_dsl.patterns.quantified import QuantifiedPathPattern, Quantifier
from cypher_dsl.patterns.relationships import (
    Relationship,
    RelationshipDirection,
    RelationshipPattern,
    relationship_pattern,
)
from cypher_dsl.patterns.selectors import PathSelector, all_paths, all_shortest, any_paths, shortest
from cypher_dsl.renderer import Renderer, RenderInput
from cypher_dsl.scope import Scope
from cypher_dsl.statement import CompiledQuery, Configuration, Language, Rendered, Statement
from cypher_dsl.statements.composition import UnionDraft, UnionStatement, union

__all__ = [
    "ANY_LABEL",
    "UNBOUND",
    "AliasedExpression",
    "Assignment",
    "AstNode",
    "Asterisk",
    "BinaryOperation",
    "BooleanOperation",
    "Builder",
    "Case",
    "CaseWhen",
    "Clause",
    "CollectExpression",
    "Comparison",
    "CompiledQuery",
    "Condition",
    "ConditionInput",
    "Configuration",
    "ConflictingParameterError",
    "CountExpression",
    "CreateClause",
    "CypherFragment",
    "CypherWriter",
    "DeleteClause",
    "DisjointBy",
    "DslError",
    "DynamicLabel",
    "ElementId",
    "EmptyPatternError",
    "ExistsExpression",
    "Expression",
    "ExpressionInput",
    "FrozenValue",
    "FulltextSearch",
    "FunctionInvocation",
    "GraphPattern",
    "HasLabel",
    "InTransactions",
    "InvalidClauseOrderError",
    "InvalidIdentifierError",
    "InvalidLiteralError",
    "IsLabeled",
    "LabelExpression",
    "LabelName",
    "LabelUpdate",
    "Language",
    "ListComprehension",
    "ListExpression",
    "Literal",
    "LiteralInput",
    "MapExpression",
    "MapProjection",
    "MatchClause",
    "MergeAction",
    "MergeClause",
    "NamedExpression",
    "NodePattern",
    "OnError",
    "Parameter",
    "ParameterCollector",
    "PathPatternExpression",
    "PathPhrase",
    "PathSegment",
    "PathSelector",
    "PatternComprehension",
    "PatternElement",
    "PatternProperties",
    "Precedence",
    "ProcedureCallClause",
    "ProjectionInput",
    "Property",
    "QuantifiedListPredicate",
    "QuantifiedPathPattern",
    "Quantifier",
    "RawExpression",
    "ReduceExpression",
    "Relationship",
    "RelationshipDirection",
    "RelationshipPattern",
    "RemoveClause",
    "RemoveTarget",
    "RenderInput",
    "Rendered",
    "Renderer",
    "Requirement",
    "RetryOnError",
    "ReturnClause",
    "Scope",
    "Search",
    "SetClause",
    "SortItem",
    "SortOrder",
    "Statement",
    "StatementBuilder",
    "SubqueryCallClause",
    "SubqueryExpression",
    "SubscriptExpression",
    "SymbolicName",
    "TypePredicate",
    "UnaryOperation",
    "Unbound",
    "UnionDraft",
    "UnionStatement",
    "UnsupportedFeatureError",
    "UnwindClause",
    "Update",
    "UpdateKind",
    "Variable",
    "VectorSearch",
    "WalkState",
    "Where",
    "WithClause",
    "YieldItem",
    "all_",
    "all_paths",
    "all_shortest",
    "any_",
    "any_paths",
    "asc",
    "assign",
    "asterisk",
    "boolean_operation",
    "call",
    "call_procedure",
    "case",
    "case_when",
    "coalesce",
    "coerce_condition",
    "coerce_expression",
    "collect_subquery",
    "concat",
    "condition",
    "contains",
    "count",
    "count_subquery",
    "create",
    "desc",
    "dynamic_label",
    "element_id",
    "ends_with",
    "exists",
    "fn",
    "freeze_value",
    "has_label",
    "head",
    "in_",
    "is_labeled",
    "is_not_labeled",
    "is_not_type",
    "is_type",
    "label",
    "label_all",
    "label_any",
    "length",
    "list_",
    "list_comprehension",
    "lit",
    "map_",
    "map_projection",
    "match",
    "matches",
    "merge",
    "name",
    "node",
    "nodes",
    "none",
    "optional_call",
    "optional_call_procedure",
    "optional_match",
    "param",
    "path_pattern",
    "path_phrase",
    "pattern_comprehension",
    "properties",
    "raw",
    "reduce",
    "relationship_pattern",
    "relationships",
    "returning",
    "set_labels",
    "shortest",
    "single",
    "size",
    "starts_with",
    "thaw_value",
    "to_boolean",
    "to_boolean_or_null",
    "to_float",
    "to_float_or_null",
    "to_integer",
    "to_integer_or_null",
    "type_",
    "union",
    "unwind",
    "update_properties",
    "with_",
]
