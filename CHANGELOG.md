# Changelog

## [0.1.0a1]
- first release

## [0.1.0a2]
- added `CALL { … }` subqueries through `call()` and `optional_call()`
- pretty printing

## [0.1.0a3]
- added procedure calls through `call_procedure()` and `optional_call_procedure()`
- added untyped relationship patterns
- added string predicates through `starts_with()`, `ends_with()` and `contains()`
- added label expressions through `label()` and `has_label()`, and `IS [NOT] LABELED` predicates through `is_labeled()` and `is_not_labeled()`
- added `EXISTS { … }` subquery expressions through `exists()`
- added path pattern expressions through `path_pattern()`
- added `COUNT { … }` and `COLLECT { … }` subquery expressions through `count_subquery()` and `collect_subquery()`

## [0.1.0a4]
- added `statement.render(configuration)` and the `CompiledQuery` base, so a finalised statement renders itself
- added map projections through `map_projection()`
- added dynamic labels and relationship types through `dynamic_label()`, `label_any()` and `label_all()`
- added QPPs
- added path variables and selectors
- added `nodes()`, `relationships()` and `length()`
- added `GROUP BY` and `GROUP BY ALL` through `group_by()` and `group_by_all()`
- added type predicates through `is_type()` and `is_not_type()`
- added dynamic property writes through a computed key on `assign()` and `remove()`
- added quantified list predicates through `all_()`, `any_()`, `none()` and `single()`
- added list comprehensions and folds through `list_comprehension()` and `reduce()`
- added searched `CASE` expressions through `case()` and `case_when()`
- added `||` concatenation through `concat()` and regular-expression matching through `matches()`
- added unlabelled node patterns, so `node(name="p")` writes `(p)` and `node()` writes `()`
- removed the scope checks that predicted a server error: a repeated name, a label on a bound node, a YIELD or subquery name the outer query holds, a repeated name in a quantified path pattern and a write relationship with no type now render as written
- write clauses render the pattern they are given, including a quantified relationship, a path phrase, an inline predicate, an undirected relationship and a read-form label; the server decides whether it is legal

## [0.1.0]
- added `CALL { … } IN TRANSACTIONS` through `InTransactions`, with concurrent batches, error policies and `REPORT STATUS`
- added `DISJOINT BY` through `InTransactions(disjoint_by=...)` with key expressions, `DisjointBy.AUTO` and `DisjointBy.NONE`
- added inline node and relationship pattern predicates through `predicate=` and `with_predicate()`
- added parameter counts to `shortest()` and `any_paths()`, rendering `SHORTEST $k`, `SHORTEST $k GROUPS` and `ANY $k`
- testing with all Cypher examples from the Neo4j docs pages
- optional `model` package to bind data model names (labels, relationship types, property names)

## [0.2.0]
- added pattern comprehensions through `pattern_comprehension()`
- added label updates to `MERGE` actions through `on_create()` and `on_match()`

## [0.2.1]
- added `RelationshipType.type` for using declared relationship types in core patterns
- added `SEARCH` through `Builder.vector_search()` and `Builder.fulltext_search()`

## [0.3.0]
- added `SEARCH` through `Builder.vector_search()` and `Builder.fulltext_search()`

## [0.4.0]
- added scalar function builders through `coalesce()`, `head()`, `properties()`, `size()`, `to_boolean()`, `to_boolean_or_null()`, `to_float()`, `to_float_or_null()`, `to_integer()`, `to_integer_or_null()` and `type_()`
- changed pretty printing to start each clause on a new line
