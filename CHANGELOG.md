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
