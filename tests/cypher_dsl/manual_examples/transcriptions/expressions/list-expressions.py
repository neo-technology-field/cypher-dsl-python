"""Public-DSL transcriptions for the list expression page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/expressions/list-expressions.json``; these transcriptions do not restate it. The
page builds list indexing, concatenation, list comprehensions and pattern comprehensions.
Slicing has no transcription.
"""

from collections.abc import Callable

from cypher_dsl import (
    Quantifier,
    Statement,
    assign,
    concat,
    create,
    fn,
    in_,
    list_comprehension,
    lit,
    match,
    name,
    node,
    param,
    pattern_comprehension,
    returning,
    size,
    with_,
)


def setup_example_graph() -> Statement:
    """Create the people and WORKS_FOR relationships the list examples query."""
    alice = node(
        "Person",
        name="alice",
        properties={"name": "Alice", "age": 65, "role": "Project manager", "skills": ["Java", "Python"]},
    )
    cecil = node(
        "Person",
        name="cecil",
        properties={"name": "Cecil", "age": 25, "role": "Software developer", "skills": ["Java", "Python"]},
    )
    cecilia = node(
        "Person",
        name="cecilia",
        properties={
            "name": "Cecilia",
            "age": 31,
            "role": "Software developer",
            "skills": ["JavaScript", "TypeScript"],
        },
    )
    charlie = node(
        "Person",
        name="charlie",
        properties={"name": "Charlie", "age": 61, "role": "Security engineer", "skills": ["C++", "Python"]},
    )
    daniel = node(
        "Person",
        name="daniel",
        properties={"name": "Daniel", "age": 39, "role": "Director", "skills": ["Ruby", "Go"]},
    )
    eskil = node(
        "Person",
        name="eskil",
        properties={"name": "Eskil", "age": 39, "role": "CEO", "skills": ["Java", "C++", "Python"]},
    )
    return create(
        alice,
        cecil,
        cecilia,
        charlie,
        daniel,
        eskil,
        cecil.relationship_to(alice, "WORKS_FOR"),
        cecilia.relationship_to(alice, "WORKS_FOR"),
        charlie.relationship_to(daniel, "WORKS_FOR"),
        alice.relationship_to(daniel, "WORKS_FOR"),
        daniel.relationship_to(eskil, "WORKS_FOR"),
    ).build()


def first_third_and_final() -> Statement:
    """Read the first, third and last element of a list bound by WITH."""
    values = name("list")
    return (
        with_(lit([1, 2, 3, 4]).alias("list"))
        .returning(
            values[0].alias("firstElement"),
            values[2].alias("thirdElement"),
            values[-1].alias("finalElement"),
        )
        .build()
    )


def parameter_index() -> Statement:
    """Read a list element at an index supplied as a parameter."""
    return (
        with_(lit([1, 2, 3, 4]).alias("list")).returning(name("list")[param("myIndex")].alias("secondElement")).build()
    )


def nested_list_index() -> Statement:
    """Read one inner list from a list of lists by its position."""
    return (
        with_(lit([[1, 2], [3, 4], [5, 6]]).alias("nestedList"))
        .returning(name("nestedList")[1].alias("secondList"))
        .build()
    )


def chained_nested_index() -> Statement:
    """Read the second list and its first element with chained subscripts."""
    nested = name("nestedList")
    return (
        with_(lit([[1, 2], [3, 4], [5, 6]]).alias("nestedList"))
        .returning(nested[1].alias("secondList"), nested[1][0].alias("firstElementOfSecondList"))
        .build()
    )


def computed_nested_index() -> Statement:
    """Read a nested list and its element from an index bound by WITH."""
    nested = name("nestedList")
    index = name("listIndex")
    return (
        with_(lit([[1, 2], [3, 4], [5, 6]]).alias("nestedList"), lit(2).alias("listIndex"))
        .returning(nested[index].alias("thirdList"), nested[index][index - 1].alias("secondElementOfThirdList"))
        .build()
    )


def membership_in_nested_list() -> Statement:
    """Test membership in the first inner list of a list of lists."""
    return (
        with_(lit([[1, 2, 3], [4, 5, 6]]).alias("nestedList"))
        .returning(in_(3, name("nestedList")[0]).alias("elementPresent"))
        .build()
    )


def out_of_bound_index() -> Statement:
    """Read an index past the end of a list and from an empty list."""
    values = name("list")
    empty = name("emptyList")
    return (
        with_(lit([1, 2, 3, 4]).alias("list"), lit([]).alias("emptyList"))
        .returning(values[5].alias("outOfBound"), empty[0].alias("emptyAccess"))
        .build()
    )


def concatenation_operators() -> Statement:
    """Concatenate two list literals with the ``||`` operator and the addition operator."""
    return returning(
        concat(lit([1, 2]), lit([3, 4])).alias("list1"),
        (lit([1, 2]) + lit([3, 4])).alias("list2"),
    ).build()


def property_concatenation() -> Statement:
    """Concatenate the skills lists of two people."""
    cecil = node("Person", name="cecil", properties={"name": "Cecil"})
    cecilia = node("Person", name="cecilia", properties={"name": "Cecilia"})
    return match(cecil, cecilia).returning(concat(cecil["skills"], cecilia["skills"]).alias("combinedSkills")).build()


def concatenation_with_null() -> Statement:
    """Concatenate a list holding a null element."""
    return returning(concat(lit([1, 2]), lit([3, None])).alias("listWithNull")).build()


def prepend_and_append_scalar() -> Statement:
    """Add a scalar at each end of a list."""
    values = name("list")
    return (
        with_(lit([1, 2, 3, 4]).alias("list"))
        .returning((0 + values).alias("newBeginning"), (values + 5).alias("newEnd"))
        .build()
    )


def nested_list_addition() -> Statement:
    """Append a flat list and a nested list to a list of lists."""
    nested = name("nestedList")
    return (
        with_(lit([[1, 2], [3, 4]]).alias("nestedList"))
        .returning(
            (nested + lit([5, 6])).alias("nonNestedAddition"),
            (nested + lit([[5, 6]])).alias("nestedAddition"),
        )
        .build()
    )


def prepend_string_to_property() -> Statement:
    """Prepend a string value to a property that holds a list."""
    cecil = node("Person", name="cecil", properties={"name": "Cecil"})
    return (
        match(cecil)
        .set_(assign(cecil["skills"], "Cypher" + cecil["skills"]))
        .returning(cecil["skills"].alias("skillsList"))
        .build()
    )


def filter_even_numbers() -> Statement:
    """Keep the even numbers of a range with a list comprehension predicate."""
    element = name("x")
    return returning(list_comprehension(element, fn("range", 0, 10), where=element % 2 == 0).alias("result")).build()


def map_each_element() -> Statement:
    """Multiply each number of a range by ten."""
    element = name("x")
    return returning(list_comprehension(element, fn("range", 0, 5), result=element * 10).alias("result")).build()


def filter_and_map() -> Statement:
    """Keep the elements above two and project each kept element unchanged."""
    element = name("n")
    return (
        with_(lit([1, 2, 3, 4, 5]).alias("list"))
        .returning(list_comprehension(element, name("list"), where=element > 2, result=element).alias("filteredList"))
        .build()
    )


def map_indexed_elements() -> Statement:
    """Build an index and value string for every element of a list."""
    index = name("listIndex")
    values = name("list")
    return (
        with_(lit([1, 2, 3, 4]).alias("list"))
        .returning(
            list_comprehension(
                index,
                fn("range", 0, size(values) - 1),
                result=concat(concat(fn("toString", index), ": "), fn("toString", values[index])),
            ).alias("mappedListElements")
        )
        .build()
    )


def suffix_each_skill() -> Statement:
    """Append a suffix to every skill of every person with skills."""
    person = node("Person", name="p")
    skill = name("skill")
    return (
        match(person)
        .where(person["skills"] != None)  # noqa: E711
        .returning(
            person["name"].alias("name"),
            list_comprehension(skill, person["skills"], result=skill + " expert").alias("modifiedSkills"),
        )
        .order_by(person["name"])
        .build()
    )


def python_experts() -> Statement:
    """Collect every person and keep the names of those who know Python."""
    person = node("Person", name="p")
    collected = name("person")
    return (
        match(person)
        .returning(
            list_comprehension(
                collected,
                fn("collect", person),
                where=in_("Python", collected["skills"]),
                result=collected["name"],
            ).alias("pythonExperts")
        )
        .build()
    )


def drop_null_elements() -> Statement:
    """Concatenate two lists and keep the non-null elements."""
    element = name("x")
    source = concat(lit([1, None, 3]), lit([None, 5, None]))
    return returning(
        list_comprehension(element, source, where=element != None).alias("listWithoutNull")  # noqa: E711
    ).build()


def pattern_comprehension_projection() -> Statement:
    """Project the name of every employee of Alice."""
    alice = node(name="alice")
    employee = node("Person", name="employee")
    return (
        match(node("Person", name="alice", properties={"name": "Alice"}))
        .returning(
            pattern_comprehension(employee.relationship_to(alice, "WORKS_FOR"), employee["name"]).alias("employees")
        )
        .build()
    )


def pattern_comprehension_with_filter() -> Statement:
    """Project a formatted name for every employee of Alice above thirty."""
    alice = node(name="alice")
    employee = node("Person", name="employee")
    result = concat(concat(employee["name"], ", "), fn("toString", employee["age"]))
    return (
        match(node("Person", name="alice", properties={"name": "Alice"}))
        .returning(
            pattern_comprehension(
                employee.relationship_to(alice, "WORKS_FOR"),
                result,
                where=employee["age"] > 30,
            ).alias("employeesAbove30")
        )
        .build()
    )


def pattern_comprehension_quantified() -> Statement:
    """Project the skills of every superior reachable from Cecil."""
    cecil = node(name="cecil")
    superior = node("Person", name="superior")
    chain = cecil.relationship_to(superior, "WORKS_FOR", quantifier=Quantifier.one_or_more())
    return (
        match(node("Person", name="cecil", properties={"name": "Cecil"}))
        .returning(pattern_comprehension(chain, superior["skills"]).alias("superiorsSkills"))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "expressions/list-expressions#setup_example_graph": setup_example_graph,
    "expressions/list-expressions#first_third_and_final": first_third_and_final,
    "expressions/list-expressions#parameter_index": parameter_index,
    "expressions/list-expressions#nested_list_index": nested_list_index,
    "expressions/list-expressions#chained_nested_index": chained_nested_index,
    "expressions/list-expressions#computed_nested_index": computed_nested_index,
    "expressions/list-expressions#membership_in_nested_list": membership_in_nested_list,
    "expressions/list-expressions#out_of_bound_index": out_of_bound_index,
    "expressions/list-expressions#concatenation_operators": concatenation_operators,
    "expressions/list-expressions#property_concatenation": property_concatenation,
    "expressions/list-expressions#concatenation_with_null": concatenation_with_null,
    "expressions/list-expressions#prepend_and_append_scalar": prepend_and_append_scalar,
    "expressions/list-expressions#nested_list_addition": nested_list_addition,
    "expressions/list-expressions#prepend_string_to_property": prepend_string_to_property,
    "expressions/list-expressions#filter_even_numbers": filter_even_numbers,
    "expressions/list-expressions#map_each_element": map_each_element,
    "expressions/list-expressions#filter_and_map": filter_and_map,
    "expressions/list-expressions#map_indexed_elements": map_indexed_elements,
    "expressions/list-expressions#suffix_each_skill": suffix_each_skill,
    "expressions/list-expressions#python_experts": python_experts,
    "expressions/list-expressions#drop_null_elements": drop_null_elements,
    "expressions/list-expressions#pattern_comprehension_projection": pattern_comprehension_projection,
    "expressions/list-expressions#pattern_comprehension_with_filter": pattern_comprehension_with_filter,
    "expressions/list-expressions#pattern_comprehension_quantified": pattern_comprehension_quantified,
}
