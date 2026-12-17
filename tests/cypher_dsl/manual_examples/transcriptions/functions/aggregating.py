"""Public-DSL transcriptions for the aggregating functions page in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/aggregating.json``; these transcriptions do not restate it. An example
that sets up the manual's graph gets a transcription too, because it is an ordinary query the
library builds.
"""

from collections.abc import Callable

from cypher_dsl import (
    Statement,
    asterisk,
    count,
    create,
    fn,
    in_,
    list_,
    lit,
    match,
    name,
    node,
    type_,
    unwind,
)


def setup_example_graph() -> Statement:
    """Create the people and film the aggregating examples query."""
    keanu = node("Person", name="keanu", properties={"name": "Keanu Reeves", "age": 58})
    liam = node("Person", name="liam", properties={"name": "Liam Neeson", "age": 70})
    carrie = node("Person", name="carrie", properties={"name": "Carrie Anne Moss", "age": 55})
    guy = node("Person", name="guy", properties={"name": "Guy Pearce", "age": 55})
    kathryn = node("Person", name="kathryn", properties={"name": "Kathryn Bigelow", "age": 71})
    speed = node("Movie", name="speed", properties={"title": "Speed"})
    return create(
        keanu,
        liam,
        carrie,
        guy,
        kathryn,
        speed,
        keanu.relationship_to(speed, "ACTED_IN"),
        keanu.relationship_to(carrie, "KNOWS"),
        keanu.relationship_to(liam, "KNOWS"),
        keanu.relationship_to(kathryn, "KNOWS"),
        carrie.relationship_to(guy, "KNOWS"),
        liam.relationship_to(guy, "KNOWS"),
    ).build()


def average_age() -> Statement:
    """Average the age of every person."""
    person = node("Person", name="p")
    return match(person).returning(fn("avg", person["age"])).build()


def average_duration() -> Statement:
    """Average two durations unwound from a list."""
    duration = name("dur")
    return (
        unwind(list_(fn("duration", "P2DT3H"), fn("duration", "PT1H45S")), duration)
        .returning(fn("avg", duration))
        .build()
    )


def collect_ages() -> Statement:
    """Collect every person's age into one list."""
    person = node("Person", name="p")
    return match(person).returning(fn("collect", person["age"])).build()


def collect_ages_gql() -> Statement:
    """Collect every person's age with the GQL name of the function."""
    person = node("Person", name="p")
    return match(person).returning(fn("collect_list", person["age"])).build()


def count_rows_by_label_and_age() -> Statement:
    """Return a person's labels and age beside the row count."""
    person = node("Person", name="p", properties={"name": "Keanu Reeves"})
    other = node(name="x")
    return (
        match(person.relationship_to(other)).returning(fn("labels", person), person["age"], count(asterisk())).build()
    )


def count_relationship_types() -> Statement:
    """Count the outgoing relationships of a person by type."""
    person = node("Person", name="p", properties={"name": "Keanu Reeves"})
    return match(person.relationship_to(node(), name="r")).returning(type_(name("r")), count(asterisk())).build()


def count_ages() -> Statement:
    """Count the non-null ages."""
    person = node("Person", name="p")
    return match(person).returning(count(person["age"])).build()


def max_mixed_values() -> Statement:
    """Return the highest value of a mixed list."""
    value = name("val")
    return unwind(lit([1, "a", None, 0.2, "b", "1", "99"]), value).returning(fn("max", value)).build()


def max_lists() -> Statement:
    """Return the highest list of a list of lists."""
    value = name("val")
    return unwind(lit([[1, "a", 89], [1, 2]]), value).returning(fn("max", value)).build()


def max_age() -> Statement:
    """Return the highest age."""
    person = node("Person", name="p")
    return match(person).returning(fn("max", person["age"])).build()


def min_mixed_values() -> Statement:
    """Return the lowest value of a mixed list."""
    value = name("val")
    return unwind(lit([1, "a", None, 0.2, "b", "1", "99"]), value).returning(fn("min", value)).build()


def min_lists() -> Statement:
    """Return the lowest list of a mixed list."""
    value = name("val")
    return unwind(lit(["d", [1, 2], ["a", "c", 23]]), value).returning(fn("min", value)).build()


def min_age() -> Statement:
    """Return the lowest age."""
    person = node("Person", name="p")
    return match(person).returning(fn("min", person["age"])).build()


def percentile_cont() -> Statement:
    """Return the interpolated 40th percentile of age."""
    person = node("Person", name="p")
    return match(person).returning(fn("percentileCont", person["age"], 0.4)).build()


def percentile_cont_gql() -> Statement:
    """Return the interpolated 40th percentile with the GQL name of the function."""
    person = node("Person", name="p")
    return match(person).returning(fn("percentile_cont", person["age"], 0.4)).build()


def percentile_disc() -> Statement:
    """Return the nearest 50th percentile of age."""
    person = node("Person", name="p")
    return match(person).returning(fn("percentileDisc", person["age"], 0.5)).build()


def percentile_disc_gql() -> Statement:
    """Return the nearest 50th percentile with the GQL name of the function."""
    person = node("Person", name="p")
    return match(person).returning(fn("percentile_disc", person["age"], 0.5)).build()


def _three_named_people() -> Statement:
    """Match the three people the standard deviation examples select."""
    person = node("Person", name="p")
    selected = in_(person["name"], lit(["Keanu Reeves", "Liam Neeson", "Carrie Anne Moss"]))
    return match(person).where(selected)


def stdev() -> Statement:
    """Return the sample standard deviation of the selected ages."""
    return _three_named_people().returning(fn("stDev", name("p")["age"])).build()


def stdev_samp() -> Statement:
    """Return the sample standard deviation with the GQL name of the function."""
    return _three_named_people().returning(fn("stdev_samp", name("p")["age"])).build()


def stdev_p() -> Statement:
    """Return the population standard deviation of the selected ages."""
    return _three_named_people().returning(fn("stDevP", name("p")["age"])).build()


def stdev_pop() -> Statement:
    """Return the population standard deviation with the GQL name of the function."""
    return _three_named_people().returning(fn("stdev_pop", name("p")["age"])).build()


def sum_ages() -> Statement:
    """Sum every person's age."""
    person = node("Person", name="p")
    return match(person).returning(fn("sum", person["age"])).build()


def sum_durations() -> Statement:
    """Sum two durations unwound from a list."""
    duration = name("dur")
    return (
        unwind(list_(fn("duration", "P2DT3H"), fn("duration", "PT1H45S")), duration)
        .returning(fn("sum", duration))
        .build()
    )


def max_age_without_grouping_keys() -> Statement:
    """Return the highest age without a grouping key."""
    person = node("Person", name="p")
    return match(person).returning(fn("max", person["age"])).build()


def max_age_plus_one() -> Statement:
    """Add one to the highest age."""
    person = node("Person", name="p")
    return match(person).returning(fn("max", person["age"]) + 1).build()


def person_and_age_minus_max() -> Statement:
    """Return a person beside the difference from the highest age."""
    person = node("Person", name="p", properties={"name": "Keanu Reeves"})
    friend = node("Person", name="f")
    difference = person["age"] - fn("max", friend["age"])
    return match(person.relationship_with(friend, "KNOWS")).returning(person, difference).build()


def age_minus_max_grouping_key() -> Statement:
    """Return an age grouping key beside the difference from the highest age."""
    person = node("Person", name="p", properties={"name": "Keanu Reeves"})
    friend = node("Person", name="f")
    difference = person["age"] - fn("max", friend["age"])
    return match(person.relationship_with(friend, "KNOWS")).returning(person["age"], difference).build()


def age_minus_max_not_grouping_key() -> Statement:
    """Return a property access the server rejects as a non-grouping sub-expression."""
    person = node("Person", name="p", properties={"name": "Keanu Reeves"})
    friend = node("Person", name="f")
    return match(person.relationship_with(friend, "KNOWS")).returning(person["age"] - fn("max", friend["age"])).build()


def repeated_age_and_max() -> Statement:
    """Return a repeated property access the server rejects inside an aggregating expression."""
    person = node("Person", name="p", properties={"name": "Keanu Reeves"})
    friend = node("Person", name="f")
    doubled = person["age"] + person["age"]
    return (
        match(person.relationship_with(friend, "KNOWS")).returning(doubled, doubled - fn("max", friend["age"])).build()
    )


def grouping_key_projection() -> Statement:
    """Project the grouping key with WITH, then aggregate over it."""
    person = node("Person", name="p", properties={"name": "Keanu Reeves"})
    friend = node("Person", name="f")
    grouping_key = name("groupingKey")
    return (
        match(person.relationship_with(friend, "KNOWS"))
        .with_((person["age"] + person["age"]).alias("groupingKey"), friend)
        .returning(grouping_key, grouping_key - fn("max", friend["age"]))
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/aggregating#setup_example_graph": setup_example_graph,
    "functions/aggregating#average_age": average_age,
    "functions/aggregating#average_duration": average_duration,
    "functions/aggregating#collect_ages": collect_ages,
    "functions/aggregating#collect_ages_gql": collect_ages_gql,
    "functions/aggregating#count_rows_by_label_and_age": count_rows_by_label_and_age,
    "functions/aggregating#count_relationship_types": count_relationship_types,
    "functions/aggregating#count_ages": count_ages,
    "functions/aggregating#max_mixed_values": max_mixed_values,
    "functions/aggregating#max_lists": max_lists,
    "functions/aggregating#max_age": max_age,
    "functions/aggregating#min_mixed_values": min_mixed_values,
    "functions/aggregating#min_lists": min_lists,
    "functions/aggregating#min_age": min_age,
    "functions/aggregating#percentile_cont": percentile_cont,
    "functions/aggregating#percentile_cont_gql": percentile_cont_gql,
    "functions/aggregating#percentile_disc": percentile_disc,
    "functions/aggregating#percentile_disc_gql": percentile_disc_gql,
    "functions/aggregating#stdev": stdev,
    "functions/aggregating#stdev_samp": stdev_samp,
    "functions/aggregating#stdev_p": stdev_p,
    "functions/aggregating#stdev_pop": stdev_pop,
    "functions/aggregating#sum_ages": sum_ages,
    "functions/aggregating#sum_durations": sum_durations,
    "functions/aggregating#max_age_without_grouping_keys": max_age_without_grouping_keys,
    "functions/aggregating#max_age_plus_one": max_age_plus_one,
    "functions/aggregating#person_and_age_minus_max": person_and_age_minus_max,
    "functions/aggregating#age_minus_max_grouping_key": age_minus_max_grouping_key,
    "functions/aggregating#age_minus_max_not_grouping_key": age_minus_max_not_grouping_key,
    "functions/aggregating#repeated_age_and_max": repeated_age_and_max,
    "functions/aggregating#grouping_key_projection": grouping_key_projection,
}
