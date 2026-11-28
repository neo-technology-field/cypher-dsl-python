"""Public-DSL transcriptions for the style guide page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/styleguide.json``; these transcriptions do not restate it. The page sets two
renderings of one statement side by side, so a pair shares its logic and differs only in
the style the pair applies. Where the library's own rendering rule differs from the
guided style, the entry records that rule as a reviewed equivalent.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    assign,
    asterisk,
    case,
    case_when,
    contains,
    count,
    create,
    exists,
    fn,
    label,
    length,
    lit,
    map_,
    match,
    merge,
    name,
    node,
    param,
    path_phrase,
    returning,
    starts_with,
    with_,
)


def contains_filter_one_line() -> Statement:
    """Filter names by a substring with every clause on one line."""
    person = node(name="n")
    return match(person).where(contains(person["name"], "s")).returning(person["name"]).build()


def contains_filter_one_clause_per_line() -> Statement:
    """Filter names by a substring with each clause on its own line."""
    person = node(name="n")
    return match(person).where(contains(person["name"], "s")).returning(person["name"]).build()


def merge_actions_on_match_first() -> Statement:
    """Merge two patterns, applying ON MATCH before ON CREATE on the second."""
    a = node("A", name="a")
    b = node("B", name="b")
    return (
        merge(node(name="n"))
        .on_create(assign(name("n")["prop"], 0))
        .merge(a.relationship_to(b, "T"))
        .on_match(assign(b["name"], "you"))
        .on_create(assign(a["name"], "me"))
        .returning(a["prop"])
        .build()
    )


def merge_actions_on_create_first() -> Statement:
    """Merge two patterns, applying ON CREATE before ON MATCH on the second."""
    a = node("A", name="a")
    b = node("B", name="b")
    return (
        merge(node(name="n"))
        .on_create(assign(name("n")["prop"], 0))
        .merge(a.relationship_to(b, "T"))
        .on_create(assign(a["name"], "me"))
        .on_match(assign(b["name"], "you"))
        .returning(a["prop"])
        .build()
    )


def exists_subquery_on_one_line() -> Statement:
    """Test an EXISTS body written as a single line."""
    a = node("A", name="a")
    body = match(node(name="a").relationship_to(node("B", name="b"))).where(name("b")["prop"] == "yellow")
    return match(a).where(exists(body)).returning(a["foo"]).build()


def exists_subquery_brace_on_own_line() -> Statement:
    """Test an EXISTS body whose opening brace sits on its own line."""
    a = node("A", name="a")
    body = match(node(name="a").relationship_to(node("B", name="b"))).where(name("b")["prop"] == "yellow")
    return match(a).where(exists(body)).returning(a["foo"]).build()


def exists_subquery_indented_body() -> Statement:
    """Test an EXISTS body whose clauses are indented inside the braces."""
    a = node("A", name="a")
    body = match(node(name="a").relationship_to(node("B", name="b"))).where(name("b")["prop"] == "yellow")
    return match(a).where(exists(body)).returning(a["foo"]).build()


def exists_pattern_body_broken_over_lines() -> Statement:
    """Test a pattern-only EXISTS body written over several lines."""
    a = node("A", name="a")
    body = node(name="a").relationship_to(node("B", name="b"))
    return match(a).where(exists(body)).returning(a["prop"]).build()


def exists_pattern_body_on_one_line() -> Statement:
    """Test a pattern-only EXISTS body written on one line."""
    a = node("A", name="a")
    body = node(name="a").relationship_to(node("B", name="b"))
    return match(a).where(exists(body)).returning(a["prop"]).build()


def not_equal_chain_on_one_line() -> Statement:
    """Exclude five property values in one line of AND terms."""
    n = node(name="n")
    excluded = (n["prop"] != "a") & (n["prop"] != "b") & (n["prop"] != "c") & (n["prop"] != "d") & (n["prop"] != "e")
    return match(n).where(excluded).returning(n).build()


def not_equal_chain_one_term_per_line() -> Statement:
    """Exclude five property values with each AND term on its own line."""
    n = node(name="n")
    excluded = (n["prop"] != "a") & (n["prop"] != "b") & (n["prop"] != "c") & (n["prop"] != "d") & (n["prop"] != "e")
    return match(n).where(excluded).returning(n).build()


def return_order_limit_on_one_line() -> Statement:
    """Return a constant with ordering and a limit written after it."""
    n = node(name="n")
    return match(n).returning(lit(5)).order_by(n["prop"]).limit(10).build()


def return_order_limit_one_clause_per_line() -> Statement:
    """Return a constant with ordering and a limit each on its own line."""
    n = node(name="n")
    return match(n).returning(lit(5)).order_by(n["prop"]).limit(10).build()


def case_expression_on_one_line() -> Statement:
    """Label a person by age with the searched CASE form on one line."""
    person = node("Person", name="n", properties={"name": "Alice"})
    age_group = case(case_when(person["age"] >= 18, "Adult"), else_="Minor").alias("ageGroup")
    return match(person).returning(age_group).build()


def case_expression_multi_line() -> Statement:
    """Label a person by age with the searched CASE form broken over lines."""
    person = node("Person", name="n", properties={"name": "Alice"})
    age_group = case(case_when(person["age"] >= 18, "Adult"), else_="Minor").alias("ageGroup")
    return match(person).returning(age_group).build()


def string_list_indented_after_return() -> Statement:
    """Return a list of names with the opening bracket on the next line."""
    names = ["Alice", "Bob", "Charlie", "David", "Eve", "Frank", "Grace", "Heidi", "Ivan", "Judy"]
    return returning(lit(names)).build()


def string_list_opening_bracket_same_line() -> Statement:
    """Return a list of names with the opening bracket after RETURN."""
    names = ["Alice", "Bob", "Charlie", "David", "Eve", "Frank", "Grace", "Heidi", "Ivan", "Judy"]
    return returning(lit(names)).build()


def match_return_variables() -> Statement:
    """Match one relationship and return both ends and the relationship."""
    n = node(name="n")
    m = node(name="m")
    return match(n.relationship_to(m, name="r")).returning(n, name("r"), m).build()


def match_return_variables_with_blank_line() -> Statement:
    """Match one relationship and return it after a blank line."""
    n = node(name="n")
    m = node(name="m")
    return match(n.relationship_to(m, name="r")).returning(n, name("r"), m).build()


def starts_with_lowercase_keywords() -> Statement:
    """Filter names by prefix written with lowercase keywords."""
    person = node("Person", name="p")
    return match(person).where(starts_with(person["name"], "Ma")).returning(person["name"]).build()


def starts_with_uppercase_keywords() -> Statement:
    """Filter names by prefix written with uppercase keywords."""
    person = node("Person", name="p")
    return match(person).where(starts_with(person["name"], "Ma")).returning(person["name"]).build()


def null_literals_mixed_case() -> Statement:
    """Bind two nulls written in mixed case and test them."""
    return (
        with_(lit(None).alias("n1"), lit(None).alias("n2"))
        .returning((name("n1") == None) & (name("n2") != None))  # noqa: E711
        .build()
    )


def null_literals_lowercase() -> Statement:
    """Bind two nulls written in lowercase and test them."""
    return (
        with_(lit(None).alias("n1"), lit(None).alias("n2"))
        .returning((name("n1") == None) & (name("n2") != None))  # noqa: E711
        .build()
    )


def boolean_literals_mixed_case() -> Statement:
    """Bind two booleans written in mixed case and combine them."""
    return with_(lit(True).alias("b1"), lit(False).alias("b2")).returning(name("b1") & name("b2")).build()


def boolean_literals_lowercase() -> Statement:
    """Bind two booleans written in lowercase and combine them."""
    return with_(lit(True).alias("b1"), lit(False).alias("b2")).returning(name("b1") & name("b2")).build()


def create_with_mixed_case_names() -> Statement:
    """Create a node and carry mixed-case names through WITH and RETURN."""
    created = node("Label", name="N", properties={"Prop": 0})
    return (
        create(created)
        .with_(name("N"), fn("RAND").alias("Rand"), param("pArAm").alias("MAP"))
        .returning(name("Rand"), name("MAP")["property_key"], count(name("N")))
        .build()
    )


def create_with_lowercase_names() -> Statement:
    """Create a node and carry lowercase names through WITH and RETURN."""
    created = node("Label", name="n", properties={"prop": 0})
    return (
        create(created)
        .with_(name("n"), fn("rand").alias("rand"), param("param").alias("map"))
        .returning(name("rand"), name("map")["propertyKey"], count(name("n")))
        .build()
    )


def map_literal_with_spaces() -> Statement:
    """Bind a map literal whose colon and commas carry extra spaces."""
    return with_(map_({"key1": "value", "key2": 42}).alias("map")).returning(name("map")).build()


def map_literal_compact() -> Statement:
    """Bind a map literal written in the compact style."""
    return with_(map_({"key1": "value", "key2": 42}).alias("map")).returning(name("map")).build()


def pattern_properties_without_space() -> Statement:
    """Match a node and relationship with a space between label and properties."""
    person = node("Person", name="p", properties={"property": -1})
    knows = person.relationship_to(node(), "KNOWS", properties={"since": 2016})
    return match(knows).returning(person["name"]).build()


def pattern_properties_compact() -> Statement:
    """Match a node and relationship with the properties tight against the label."""
    person = node("Person", name="p", properties={"property": -1})
    knows = person.relationship_to(node(), "KNOWS", properties={"since": 2016})
    return match(knows).returning(person["name"]).build()


def relationship_arrow_with_spaces() -> Statement:
    """Count paths between two labelled nodes with spaces around the arrow."""
    return match(node("Person").relationship_to(node("Vehicle"))).returning(count(asterisk())).build()


def relationship_arrow_compact() -> Statement:
    """Count paths between two labelled nodes with the arrow tight."""
    return match(node("Person").relationship_to(node("Vehicle"))).returning(count(asterisk())).build()


def path_and_operators_unspaced() -> Statement:
    """Bind a path and compare two names without spaces around the operators."""
    start = node(name="s")
    end = node(name="e")
    path = path_phrase(start.relationship_to(end), variable=name("p"))
    return match(path).where(start["name"] != end["name"]).returning(length(name("p"))).build()


def path_and_operators_spaced() -> Statement:
    """Bind a path and compare two names with spaces around the operators."""
    start = node(name="s")
    end = node(name="e")
    path = path_phrase(start.relationship_to(end), variable=name("p"))
    return match(path).where(start["name"] != end["name"]).returning(length(name("p"))).build()


def label_colons_with_spaces() -> Statement:
    """Match a node with two labels written with spaces around the colons."""
    person = node("Person", name="person").with_labels("Owner")
    return match(person).returning(person["name"]).build()


def label_colons_compact() -> Statement:
    """Match a node with two labels written tight against the colons."""
    person = node("Person", name="person").with_labels("Owner")
    return match(person).returning(person["name"]).build()


def commas_without_spaces() -> Statement:
    """Match two nodes and return a list and numbers with tight commas."""
    return (
        match(node(), node())
        .with_(lit(["a", "b", 3.14]).alias("list"))
        .returning(name("list"), lit(2), lit(3), lit(4))
        .build()
    )


def commas_with_spaces() -> Statement:
    """Match two nodes and return a list and numbers with spaced commas."""
    return (
        match(node(), node())
        .with_(lit(["a", "b", 3.14]).alias("list"))
        .returning(name("list"), lit(2), lit(3), lit(4))
        .build()
    )


def function_call_with_spaces() -> Statement:
    """Call split with spaces inside the parentheses."""
    return returning(fn("split", "original", "i")).build()


def function_call_compact() -> Statement:
    """Call split with the arguments tight against the parentheses."""
    return returning(fn("split", "original", "i")).build()


def exists_pattern_body_unspaced() -> Statement:
    """Test a pattern-only EXISTS body with the braces tight."""
    a = node("A", name="a")
    body = node(name="a").relationship_to(node("B", name="b"))
    return match(a).where(exists(body)).returning(a["prop"]).build()


def exists_pattern_body_spaced() -> Statement:
    """Test a pattern-only EXISTS body with spaces inside the braces."""
    a = node("A", name="a")
    body = node(name="a").relationship_to(node("B", name="b"))
    return match(a).where(exists(body)).returning(a["prop"]).build()


def pattern_broken_before_arrow() -> Statement:
    """Write a path pattern with the incoming relationship on a new line."""
    vehicle = node("Car", name="vehicle")
    chain = node("Person").relationship_to(vehicle).relationship_to(node("Company")).relationship_from(node("Country"))
    return match(chain).returning(count(name("vehicle"))).build()


def pattern_broken_after_arrow() -> Statement:
    """Write a path pattern with the node after an arrow on a new line."""
    vehicle = node("Car", name="vehicle")
    chain = node("Person").relationship_to(vehicle).relationship_to(node("Company")).relationship_from(node("Country"))
    return match(chain).returning(count(name("vehicle"))).build()


def bound_relationship_variable() -> Statement:
    """Match an undirected relationship bound to a variable."""
    kate = node("Person", name="kate", properties={"name": "Kate"})
    car = node("Car", name="c")
    return match(kate.relationship_with(car, "LIKES", name="r")).returning(car["type"]).build()


def anonymous_relationship() -> Statement:
    """Match an undirected relationship without binding it."""
    person = node("Person", properties={"name": "Kate"})
    car = node("Car", name="c")
    return match(person.relationship_with(car, "LIKES")).returning(car["type"]).build()


def two_pattern_chain() -> Statement:
    """Match the same car in two separate patterns."""
    vehicle = node("Car", name="vehicle")
    chain = node("Person").relationship_to(vehicle)
    return match(chain, vehicle.relationship_to(node("Company"))).returning(count(name("vehicle"))).build()


def one_pattern_chain() -> Statement:
    """Match the same walk as one uninterrupted pattern."""
    vehicle = node("Car", name="vehicle")
    return (
        match(node("Person").relationship_to(vehicle).relationship_to(node("Company")))
        .returning(count(name("vehicle")))
        .build()
    )


def forward_chain_from_anonymous_node() -> Statement:
    """Walk forwards from an anonymous Person through a car to its company."""
    vehicle = node("Car", name="vehicle")
    manufacturer = node("Company", name="manufacturer")
    chain = node().relationship_to(vehicle).relationship_to(manufacturer)
    return match(chain).where(manufacturer["foundedYear"] < 2000).returning(vehicle["mileage"]).build()


def backward_chain_from_anonymous_node() -> Statement:
    """Walk backwards from the company through the car to the owner."""
    vehicle = node("Car", name="vehicle")
    manufacturer = node("Company", name="manufacturer")
    chain = manufacturer.relationship_from(vehicle).relationship_from(node())
    return match(chain).where(manufacturer["foundedYear"] < 2000).returning(vehicle["mileage"]).build()


def forward_chain_from_labelled_person() -> Statement:
    """Walk forwards from a labelled Person through a car to its company."""
    vehicle = node("Car", name="vehicle")
    manufacturer = node("Company", name="manufacturer")
    chain = node("Person").relationship_to(vehicle).relationship_to(manufacturer)
    return match(chain).where(manufacturer["foundedYear"] < 2000).returning(vehicle["mileage"]).build()


def backward_chain_from_labelled_person() -> Statement:
    """Walk backwards from the company through the car to a labelled Person."""
    vehicle = node("Car", name="vehicle")
    manufacturer = node("Company", name="manufacturer")
    chain = manufacturer.relationship_from(vehicle).relationship_from(node("Person"))
    return match(chain).where(manufacturer["foundedYear"] < 2000).returning(vehicle["mileage"]).build()


def chain_from_country() -> Statement:
    """Walk from the country through a company and a car to the owner."""
    vehicle = node("Car", name="vehicle")
    chain = (
        node("Country").relationship_to(node("Company")).relationship_from(vehicle).relationship_from(node("Person"))
    )
    return match(chain).returning(vehicle["mileage"]).build()


def chain_from_person() -> Statement:
    """Walk from the owner through a car and a company to the country."""
    vehicle = node("Car", name="vehicle")
    chain = node("Person").relationship_to(vehicle).relationship_to(node("Company")).relationship_from(node("Country"))
    return match(chain).returning(vehicle["mileage"]).build()


def string_double_quoted() -> Statement:
    """Return a string literal written in double quotes."""
    return returning(lit("Cypher")).build()


def string_single_quoted() -> Statement:
    """Return a string literal written in single quotes."""
    return returning(lit("Cypher")).build()


def strings_escaped_single_first() -> Statement:
    """Return two apostrophe-bearing strings, the first single-quoted."""
    return returning(lit("Cypher's a nice language"), lit('Mats\' quote: "statement"')).build()


def strings_escaped_double_first() -> Statement:
    """Return two apostrophe-bearing strings, the first double-quoted."""
    return returning(lit("Cypher's a nice language"), lit('Mats\' quote: "statement"')).build()


def quoted_identifiers() -> Statement:
    """Match a node whose variable, label and property key need backticks."""
    odd = node(label("Spaced Label"), name="odd-ch@racter$", properties={"&property": 42})
    return match(odd).returning(fn("labels", name("odd-ch@racter$"))).build()


def plain_identifiers() -> Statement:
    """Match a node whose variable, label and property key need no backticks."""
    person = node("NonSpacedLabel", name="node", properties={"property": 42})
    return match(person).returning(fn("labels", name("node"))).build()


def return_with_semicolon() -> Statement:
    """Return a constant with the statement terminator written."""
    return returning(lit(1)).build()


def return_without_semicolon() -> Statement:
    """Return a constant without the statement terminator."""
    return returning(lit(1)).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "styleguide#contains_filter_one_line": contains_filter_one_line,
    "styleguide#contains_filter_one_clause_per_line": contains_filter_one_clause_per_line,
    "styleguide#merge_actions_on_match_first": merge_actions_on_match_first,
    "styleguide#merge_actions_on_create_first": merge_actions_on_create_first,
    "styleguide#exists_subquery_on_one_line": exists_subquery_on_one_line,
    "styleguide#exists_subquery_brace_on_own_line": exists_subquery_brace_on_own_line,
    "styleguide#exists_subquery_indented_body": exists_subquery_indented_body,
    "styleguide#exists_pattern_body_broken_over_lines": exists_pattern_body_broken_over_lines,
    "styleguide#exists_pattern_body_on_one_line": exists_pattern_body_on_one_line,
    "styleguide#not_equal_chain_on_one_line": not_equal_chain_on_one_line,
    "styleguide#not_equal_chain_one_term_per_line": not_equal_chain_one_term_per_line,
    "styleguide#return_order_limit_on_one_line": return_order_limit_on_one_line,
    "styleguide#return_order_limit_one_clause_per_line": return_order_limit_one_clause_per_line,
    "styleguide#case_expression_on_one_line": case_expression_on_one_line,
    "styleguide#case_expression_multi_line": case_expression_multi_line,
    "styleguide#string_list_indented_after_return": string_list_indented_after_return,
    "styleguide#string_list_opening_bracket_same_line": string_list_opening_bracket_same_line,
    "styleguide#match_return_variables": match_return_variables,
    "styleguide#match_return_variables_with_blank_line": match_return_variables_with_blank_line,
    "styleguide#starts_with_lowercase_keywords": starts_with_lowercase_keywords,
    "styleguide#starts_with_uppercase_keywords": starts_with_uppercase_keywords,
    "styleguide#null_literals_mixed_case": null_literals_mixed_case,
    "styleguide#null_literals_lowercase": null_literals_lowercase,
    "styleguide#boolean_literals_mixed_case": boolean_literals_mixed_case,
    "styleguide#boolean_literals_lowercase": boolean_literals_lowercase,
    "styleguide#create_with_mixed_case_names": create_with_mixed_case_names,
    "styleguide#create_with_lowercase_names": create_with_lowercase_names,
    "styleguide#map_literal_with_spaces": map_literal_with_spaces,
    "styleguide#map_literal_compact": map_literal_compact,
    "styleguide#pattern_properties_without_space": pattern_properties_without_space,
    "styleguide#pattern_properties_compact": pattern_properties_compact,
    "styleguide#relationship_arrow_with_spaces": relationship_arrow_with_spaces,
    "styleguide#relationship_arrow_compact": relationship_arrow_compact,
    "styleguide#path_and_operators_unspaced": path_and_operators_unspaced,
    "styleguide#path_and_operators_spaced": path_and_operators_spaced,
    "styleguide#label_colons_with_spaces": label_colons_with_spaces,
    "styleguide#label_colons_compact": label_colons_compact,
    "styleguide#commas_without_spaces": commas_without_spaces,
    "styleguide#commas_with_spaces": commas_with_spaces,
    "styleguide#function_call_with_spaces": function_call_with_spaces,
    "styleguide#function_call_compact": function_call_compact,
    "styleguide#exists_pattern_body_unspaced": exists_pattern_body_unspaced,
    "styleguide#exists_pattern_body_spaced": exists_pattern_body_spaced,
    "styleguide#pattern_broken_before_arrow": pattern_broken_before_arrow,
    "styleguide#pattern_broken_after_arrow": pattern_broken_after_arrow,
    "styleguide#bound_relationship_variable": bound_relationship_variable,
    "styleguide#anonymous_relationship": anonymous_relationship,
    "styleguide#two_pattern_chain": two_pattern_chain,
    "styleguide#one_pattern_chain": one_pattern_chain,
    "styleguide#forward_chain_from_anonymous_node": forward_chain_from_anonymous_node,
    "styleguide#backward_chain_from_anonymous_node": backward_chain_from_anonymous_node,
    "styleguide#forward_chain_from_labelled_person": forward_chain_from_labelled_person,
    "styleguide#backward_chain_from_labelled_person": backward_chain_from_labelled_person,
    "styleguide#chain_from_country": chain_from_country,
    "styleguide#chain_from_person": chain_from_person,
    "styleguide#string_double_quoted": string_double_quoted,
    "styleguide#string_single_quoted": string_single_quoted,
    "styleguide#strings_escaped_single_first": strings_escaped_single_first,
    "styleguide#strings_escaped_double_first": strings_escaped_double_first,
    "styleguide#quoted_identifiers": quoted_identifiers,
    "styleguide#plain_identifiers": plain_identifiers,
    "styleguide#return_with_semicolon": return_with_semicolon,
    "styleguide#return_without_semicolon": return_without_semicolon,
}
