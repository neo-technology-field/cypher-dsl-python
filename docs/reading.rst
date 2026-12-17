Read data
=========

.. meta::
   :description: Covers reading and filtering data with matches, search, conditions,
      functions, projections, ordering, grouping and comprehensions

Reading starts with ``match`` or ``optional_match`` and ends with ``returning``. Filters
belong to the :ref:`clause <clause>` they constrain, conditions are
:ref:`expressions <expression>`, and projections can
compute values instead of only naming variables.

.. _match-several-patterns:

Match several patterns at once
------------------------------

``match`` accepts any number of comma-separated patterns:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    statement = match(person, movie).returning(person, movie)

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person), (m:Movie) RETURN p, m

A later ``match`` call extends the statement. The library renders the clauses in the order
given and leaves the query-part rule to the server: the
`WITH manual <https://neo4j.com/docs/cypher-manual/current/clauses/with/>`_ states when a
write-to-read boundary needs a ``WITH``.

.. _optional-match:

Keep rows that have no match
----------------------------

``optional_match`` builds ``OPTIONAL MATCH``. A filter attached after it belongs to the
optional match. The clause can start at a bound node, written as an unlabelled
:ref:`reference <reference-a-bound-node>`:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    statement = (
        match(person)
        .optional_match(node(name="p")
            .relationship_to(movie, "ACTED_IN", name="r"))
        .where(movie["title"] == param("title"))
        .returning(person["display_name"], movie["title"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
    OPTIONAL MATCH (p)-[r:ACTED_IN]->(m:Movie)
      WHERE m.title = $title
    RETURN p.display_name, m.title

.. _search-clause:

Search a vector or full-text index
-----------------------------------

``vector_search`` and ``fulltext_search`` attach a ``SEARCH`` subclause to the ``MATCH``
or ``OPTIONAL MATCH`` that immediately precedes them. The binding is a node or
relationship variable from that pattern, the index is a name or a parameter, and the limit
is required.
One match carries one search, so another search needs another ``MATCH``. A ``where`` call
after the search still belongs to the match and renders after the ``SEARCH``. Both methods
return the builder, so they compose with the rest of the fluent API.

``vector_search`` takes an optional ``where`` that renders as the filter inside ``SEARCH``.
A ``score`` alias names the similarity column. ``fulltext_search`` takes ``analyzer`` and
``skip``, which render ``WITH ANALYZER`` and ``SKIP`` inside the search. A filter after a
full-text search belongs to the match and renders after the ``SEARCH``. The score alias is
readable in the match's filter and in later clauses, but not inside the search.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, name, node

    movie = node("Movie", name="movie")
    statement = (
        match(movie)
        .vector_search("movie", "moviePlots", [1, 2, 3], 4, score="similarity")
        .where(name("similarity") > 0.8)
        .returning(movie["title"], name("similarity"))
    )
    renderer = Renderer.get(Configuration(server_version="2026.10", pretty_print=True))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CYPHER 25
    MATCH (movie:Movie)
      SEARCH movie IN (
        VECTOR INDEX moviePlots
        FOR [1, 2, 3]
        LIMIT 4
      ) SCORE AS similarity
      WHERE similarity > 0.8
    RETURN movie.title, similarity

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, name, node

    employee = node("Employee", name="employee")
    statement = (
        match(employee)
        .fulltext_search(
            "employee", "namesAndTeams", "nils", 5,
            analyzer="english", skip=1, score="relevance",
        )
        .returning(employee["team"], name("relevance"))
    )
    renderer = Renderer.get(Configuration(server_version="2026.10", pretty_print=True))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CYPHER 25
    MATCH (employee:Employee)
      SEARCH employee IN (
        FULLTEXT INDEX namesAndTeams
        FOR 'nils' WITH ANALYZER 'english'
        SKIP 1
        LIMIT 5
      ) SCORE AS relevance
    RETURN employee.team, relevance

Both forms are Cypher 25 syntax. Vector search needs Neo4j 2026.01, full-text search needs
2026.09, and an ``IN`` test inside the vector filter needs 2026.06. A declaration below a
floor is refused at render. See :doc:`targets`. The
`SEARCH manual <https://neo4j.com/docs/cypher-manual/25/clauses/search/>`_ states which
index each binding needs, which pattern shapes a search accepts, and which operands and
filter predicates the server allows. Those are the server's checks.

.. _condition-builders:

Build conditions with library operators
---------------------------------------

Python cannot overload ``and``, ``or`` and ``not``, so conditions use ``&``, ``|``,
``^`` and ``~``. The table lists every condition builder:

.. list-table::
   :header-rows: 1

   * - Python
     - Renders
   * - ``==``, ``!=``
     - ``=``, ``<>``
   * - ``<``, ``<=``, ``>``, ``>=``
     - ``<``, ``<=``, ``>``, ``>=``
   * - ``== None``, ``!= None``
     - ``IS NULL``, ``IS NOT NULL``
   * - ``&``, ``|``, ``^``, ``~``
     - ``AND``, ``OR``, ``XOR``, ``NOT``
   * - ``in_(value, collection)``
     - ``value IN collection``
   * - ``starts_with(value, prefix)``
     - ``value STARTS WITH prefix``
   * - ``ends_with(value, suffix)``
     - ``value ENDS WITH suffix``
   * - ``contains(value, substring)``
     - ``value CONTAINS substring``
   * - ``matches(value, pattern)``
     - ``value =~ pattern``
   * - ``condition(value)``
     - ``value`` unchanged, for a boolean read from a parameter

These conditions also stand inside a node or relationship pattern through ``predicate=``,
which filters while the pattern matches. See :ref:`Test an element while the pattern
matches <element-predicate>` for that placement and its effect on a path selector.

Keep each comparison in its own parentheses, because Python binds ``&`` tighter than
``>``:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(
            (person["rating"] > param("min_rating", 4.0))
            & (person["kind"] == "actor")
        )
        .returning(person["display_name"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
      WHERE p.rating > $min_rating AND p.kind = 'actor'
    RETURN p.display_name

The renderer adds parentheses where Cypher precedence requires them, so the text uses
the Cypher precedence rules rather than the layout of the Python source.

``^`` builds ``XOR``. Python gives ``&``, ``^`` and ``|`` the same relative order, so
parentheses in Python render with the same grouping in Cypher:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(
            (person["age"] > param("min_age", 30))
            ^ (person["kind"] == "actor")
        )
        .returning(person["display_name"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
      WHERE p.age > $min_age XOR p.kind = 'actor'
    RETURN p.display_name

Comparing an expression with ``None`` builds ``IS NULL`` and ``IS NOT NULL``:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(
            (person["nickname"] == None)
            & (person["rating"] > param("min_rating", 4.0))
        )
        .returning(person["display_name"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
      WHERE p.nickname IS NULL AND p.rating > $min_rating
    RETURN p.display_name

For a membership test, ``in_`` accepts a :ref:`literal <literal>` collection, a parameter
or a list of
variables:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        in_,
        lit,
        list_,
        match,
        name,
        node,
        param,
    )

    person = node("Person", name="p")
    left = node("Person", name="a")
    right = node("Person", name="b")
    renderer = Renderer.get(Configuration(server_version="5.26"))

    literal = (
        match(person)
        .where(in_(person["kind"], lit(["actor", "director"])))
        .returning(person)
    )
    bound = (
        match(person)
        .where(in_(person["kind"], param("kinds")))
        .returning(person)
    )
    variables = (
        match(person, left, right)
        .where(in_(person["uid"], list_(left, right)))
        .returning(person)
    )

    print(renderer.render(literal).cypher)
    print(renderer.render(bound).cypher)
    print(renderer.render(variables).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE p.kind IN ['actor', 'director'] RETURN p
    MATCH (p:Person) WHERE p.kind IN $kinds RETURN p
    MATCH (p:Person), (a:Person), (b:Person) WHERE p.uid IN [a, b] RETURN p

String predicates build with ``starts_with``, ``ends_with`` and ``contains``. Each takes
the expression to test and the text to look for, which can be a :ref:`literal <literal>`,
a parameter or any expression:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        contains,
        ends_with,
        match,
        node,
        param,
        starts_with,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(starts_with(person["uid"], param("prefix")))
        .returning(person["uid"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE p.uid STARTS WITH $prefix RETURN p.uid

A regular expression match builds with ``matches``. The pattern is an ordinary
:ref:`literal <literal>`, a parameter or any expression:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        match,
        matches,
        node,
        param,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(matches(person["email"], param("pattern")))
        .returning(person["uid"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE p.email =~ $pattern RETURN p.uid

A parameter that already holds a boolean needs ``condition()``. The library does not infer
server-side types, so the caller states that the value is a predicate:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        condition,
        match,
        node,
        param,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(condition(param("active")))
        .returning(person)
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE $active RETURN p

``boolean_operation(operator, left, right)`` joins two predicates when the operator is not
written out. It takes ``"AND"``, ``"OR"`` or ``"XOR"`` and applies the same coercion and
parenthesisation as ``&``, ``|`` and ``^``. Use it when the operator is data, or when a
list of caller-supplied filters is folded with ``functools.reduce``:

.. code-block:: python

    from functools import reduce

    from cypher_dsl import (
        Configuration,
        Renderer,
        boolean_operation,
        match,
        node,
        param,
    )

    person = node("Person", name="p")
    filters = [person["rating"] > param("min_rating"), person["uid"] != None]
    combined = reduce(
        lambda left, right: boolean_operation("AND", left, right), filters
    )
    statement = (
        match(person)
        .where(combined)
        .returning(person["display_name"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
      WHERE p.rating > $min_rating AND p.uid IS NOT NULL
    RETURN p.display_name

.. _raw-expression:

Escape to raw expression text
-----------------------------

``raw(text)`` writes trusted expression text unchanged. It covers expression syntax with
no builder in this release, and expression text that arrives already written. A regex
match has ``matches``. Here the whole predicate is the text:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, condition, match, node, raw

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(condition(raw("p.email =~ '(?i)ada.*'")))
        .returning(person)
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE p.email =~ '(?i)ada.*' RETURN p

Nothing escapes or validates that text. Neo4j can reject it. Supply only expression text
that you check. The value is an expression, so it cannot express a whole clause. A raw
expression in a predicate position goes through ``condition()``. To call a function by
name, use ``fn`` under :ref:`functions`.

.. _label-expression-predicate:

Test labels and types
---------------------

A :ref:`label expression <label-expression>` also works in an expression position.
``has_label`` takes the element to test and one label or type name, or a label
expression built from ``label()`` terms. The element is a named pattern or any
expression, and a relationship is tested the same way as a node:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        has_label,
        label,
        match,
        node,
    )

    person = node("Person", name="p")
    report = node("Person", name="c").relationship_to(person, name="r")
    statement = (
        match(report)
        .where(has_label(person, label("Manager") | label("Director")))
        .returning(
            person["uid"], has_label(report, "WORKS_FOR").alias("reports")
        )
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (c:Person)-[r]->(p:Person) WHERE p:Manager|Director
    RETURN p.uid, r:WORKS_FOR AS reports

The predicate is an ordinary condition, so ``&``, ``|``, ``^`` and ``~`` combine it with
other predicates, and a projection can return it under an alias.

A dynamic term in the colon form is Cypher 25 only and arrived in Neo4j 2025.07. A 5.26
target and a ``CYPHER 5`` pin are refused, while ``Language.AUTO`` selects ``CYPHER 25``
once the declared release meets the floor. See :ref:`dynamic labels <dynamic-label>`:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        has_label,
        label_any,
        match,
        node,
        param,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(has_label(person, label_any(param("tags"))))
        .returning(person["uid"])
    )

    renderer = Renderer.get(
        Configuration(server_version="2025.07", pretty_print=True)
    )
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CYPHER 25
    MATCH (p:Person)
      WHERE p:$any($tags)
    RETURN p.uid

``is_labeled`` and ``is_not_labeled`` render the ``IS [NOT] LABELED`` form, which
Neo4j 2026.04 introduced for Cypher 25. ``is_not_labeled`` negates the whole label
expression. ``~label(...)`` negates one term.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        is_labeled,
        is_not_labeled,
        match,
        node,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(is_not_labeled(person, "CEO"))
        .returning(is_labeled(person, "Manager").alias("isManager"))
    )

    renderer = Renderer.get(
        Configuration(server_version="2026.10", pretty_print=True)
    )
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CYPHER 25
    MATCH (p:Person)
      WHERE p IS NOT LABELED CEO
    RETURN p IS LABELED Manager AS isManager

A statement that uses one of the two selects the ``CYPHER 25`` prefix under
``Language.AUTO`` and is refused against an older release or a ``CYPHER 5`` pin.
See :doc:`targets`.

.. _type-predicate:

Test a value's type
-------------------

``is_type`` and ``is_not_type`` render the ``IS [NOT] :: type`` predicate. The type name
is a name, not Cypher text: one of the server's simple type names or their synonyms, such
as ``INTEGER``, ``PROPERTY VALUE`` or ``LOCAL DATETIME``, rendered as written and never
quoted. A closed union, a parametrised or postfix list type such as ``LIST<...>``,
``INTEGER LIST`` or ``VECTOR<...>``, and the ``IS TYPED`` spelling are refused at
construction. ``raw()`` builds them. ``not_null=True`` appends ``NOT NULL`` to the
rendered type:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        is_type,
        match,
        node,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(is_type(person["uid"], "STRING", not_null=True))
        .returning(person["uid"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person)
      WHERE p.uid IS :: STRING NOT NULL
    RETURN p.uid

The predicate is a comparison-level condition, so ``&``, ``|``, ``^`` and ``~`` combine
it with other predicates without extra parentheses, and a projection returns it under an
alias. The operand is an expression read in the enclosing scope, such as a variable or a
property read.

.. _path-pattern-expression:

Test whether a path exists
--------------------------

``path_pattern`` builds a path pattern expression from a relationship chain. It is the
concise counterpart of ``exists``, which can do everything a path pattern expression can
and more, at the cost of a subquery body:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        lit,
        match,
        node,
        path_pattern,
    )

    person = node("Person", name="p")
    works_for = person.relationship_to(
        node("Person", properties={"uid": lit("p1")}), "WORKS_FOR"
    )
    statement = (
        match(person)
        .where(~path_pattern(works_for) & (person["age"] > 30))
        .returning(person["uid"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
      WHERE NOT (p:Person)-[:WORKS_FOR]->(:Person {uid: 'p1'}) AND p.age > 30
    RETURN p.uid

Every named node and relationship in the chain must already be bound by an earlier clause.
The expression declares no names, so a bare node pattern is not a path pattern expression
at all. Test a node's labels with ``has_label`` instead. A path pattern is a condition
here, so ``~`` negates it and ``&``, ``|`` and ``^`` combine it with other predicates.

The renderer writes the bare pattern wherever the caller places it, including a
projection. The
`path pattern expression manual <https://neo4j.com/docs/cypher-manual/current/expressions/predicates/path-pattern-expressions/>`_
defines the syntax for a boolean position.

``path_pattern`` refuses three forms:

- A quantifier. Build the quantified relationship or path pattern with ``match`` and wrap
  it in ``exists``.
- An inline element predicate. Use ``exists`` with a ``MATCH`` body.
- A pattern that binds its own names or holds clauses of its own. Use ``exists``. See
  :ref:`Test whether a subquery matches <exists-subquery>`.

.. _unwind-with:

Filter an UNWIND through WITH
-----------------------------

``unwind(values, name("item"))`` renders ``UNWIND``. The source is any expression, so a
Python list is accepted as it stands, and the second argument is the ``name()`` each row
binds. The clause can start a statement or come after one.

``WHERE`` attaches to a preceding ``MATCH``, ``OPTIONAL MATCH``, ``WITH`` or procedure call
with ``YIELD``. Build a filter on unwound rows after a ``WITH`` that projects the row
variable:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, name, param, unwind

    statement = (
        unwind(param("rows"), name("item"))
        .with_(name("item"))
        .where(name("item") != None)
        .returning(name("item"))
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    UNWIND $rows AS item WITH item WHERE item IS NOT NULL RETURN item

.. _functions:

Call functions
--------------

``fn`` calls a function by name, including dot-qualified names. Arguments accept literal
values and expressions, and a bare string argument stays a literal:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, fn, match, node

    person = node("Person", name="p")
    statement = (
        match(person)
        .returning(
            fn("nullIf", person["email"], ""),
            fn("point.distance", person["here"], person["there"]),
        )
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN nullIf(p.email, ''), point.distance(p.here, p.there)

The library does not inspect installed functions, and an unknown name can be a
user-defined function, so ``fn()`` renders the name and arguments it is given. Some Cypher
functions have dedicated builders, including ``count``, ``element_id`` and the scalar
builders below. ``count`` takes the explicit ``asterisk()``:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        asterisk,
        count,
        element_id,
        match,
        node,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .returning(
            count(asterisk()),
            count(person["email"], distinct=True),
            element_id(person),
        )
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN count(*), count(DISTINCT p.email), elementId(p)

``element_id`` always renders ``elementId(n)``. ``fn("id", ...)`` keeps whatever name the
caller supplied. For a function or operand the library does not model, :ref:`raw-expression`
renders trusted text unchanged.

``nodes(path)``, ``relationships(path)`` and ``length(path)`` build the three path
readers. Each takes exactly one argument, which the Python signature enforces:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        length,
        match,
        name,
        node,
        nodes,
        path_phrase,
        relationships,
    )

    route = name("route")
    acted = node("Person", name="a").relationship_to(node("Movie"), "ACTED_IN")
    statement = match(path_phrase(acted, variable=route)).returning(
        nodes(route), relationships(route), length(route)
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH route = (a:Person)-[:ACTED_IN]->(:Movie)
    RETURN nodes(route), relationships(route), length(route)

The library checks the name is bound, not that it holds a path. A node variable passes and
Neo4j rejects the call. A path passed to any other function goes through ``fn()``
unchecked. :ref:`raw-expression` covers syntax the library does not model.
:ref:`Path names <path-variable>` explain how a name keeps the path kind.

The scalar builders cover a fixed set of functions. ``coalesce(value, *fallbacks)`` takes one
value and zero or more fallbacks, and for the other builders the Python signature sets the
argument count:

.. list-table::
   :header-rows: 1

   * - Builder
     - Renders
   * - ``coalesce(value, *fallbacks)``
     - ``coalesce(value, ...)``
   * - ``head(value)``
     - ``head(value)``
   * - ``properties(value)``
     - ``properties(value)``
   * - ``size(value)``
     - ``size(value)``
   * - ``to_boolean(value)``
     - ``toBoolean(value)``
   * - ``to_boolean_or_null(value)``
     - ``toBooleanOrNull(value)``
   * - ``to_float(value)``
     - ``toFloat(value)``
   * - ``to_float_or_null(value)``
     - ``toFloatOrNull(value)``
   * - ``to_integer(value)``
     - ``toInteger(value)``
   * - ``to_integer_or_null(value)``
     - ``toIntegerOrNull(value)``
   * - ``type_(value)``
     - ``type(value)``

``type_`` renders ``type(...)``. The trailing underscore keeps the Python builtin ``type``
name free. The library does not check operand kinds. It renders the argument as written. The
`scalar functions manual
<https://neo4j.com/docs/cypher-manual/5/functions/scalar/>`_ states the server rules.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        coalesce,
        match,
        name,
        node,
        to_integer,
        type_,
    )

    person = node("Person", name="p")
    rated = person.relationship_to(node("Movie"), "RATED", name="r")
    statement = match(rated).returning(
        coalesce(person["nickname"], "unknown"),
        to_integer(person["age"]),
        type_(name("r")),
    )

    renderer = Renderer.get(
        Configuration(server_version="5.26", pretty_print=True)
    )
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person)-[r:RATED]->(:Movie)
    RETURN coalesce(p.nickname, 'unknown'), toInteger(p.age), type(r)

.. _projection:

Project, alias and widen
------------------------

A projection lists expressions in order. A bare string is a :ref:`variable <variable>`
name, a string value
needs ``lit()``, and ``alias`` names a computed column:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node("Person", name="p")
    statement = (
        match(person)
        .returning(
            "p",
            person["display_name"].alias("who"),
            param("requested_at"),
        )
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN p, p.display_name AS who, $requested_at

``asterisk()`` projects every name in scope, and ``returning`` can start a statement on
its own, which renders a standalone ``RETURN``:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        asterisk,
        lit,
        match,
        node,
        returning,
    )

    person = node("Person", name="p")
    widened = match(person).returning(asterisk())
    constant = returning(lit(1))

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(widened).cypher)
    print(renderer.render(constant).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN *
    RETURN 1

.. _raw-projection:

Use raw text in a projection
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``raw()`` renders trusted Cypher text unchanged. The library does not parse the text or
check the names, types or syntax inside it. A ``$name`` inside ``raw()`` is not collected
in either ``parameters`` or ``unbound_parameters``, because the text is opaque. Use a
parameter for values supplied by a caller.

A bare raw item, such as ``with_(raw("p, true AS flag"))``, states no output name and
makes the name list unknown. Structured items beside it keep the names they state. In that
scope an unknown name passes the reference check, while a masked name is still rejected.
The allowance belongs to that scope only: a later structured ``WITH`` states its names
again and the checks resume. An independent ``CALL ()`` still checks its own body, and
parameter and target checks on structured syntax still apply.

The projection also forgets the earlier declarations. For example, a write endpoint that
would render as ``(p)`` after ``with_(name("p"))`` renders as ``(p:Person)`` after
``with_(raw("p"))``, because the raw item left no visible name for the write to reference.
Use a structured projection when a later write needs to reuse a bound endpoint.

``raw("true").alias("flag")`` states the output name separately from the raw text. The
alias keeps the projection's output list known when every other item has a known name. It
does not tell the library what the value is.

.. _ordering-and-pagination:

Deduplicate, order and paginate
-------------------------------

``distinct`` marks the projection, ``order_by`` appends ordering items, and one ``SKIP``
and one ``LIMIT`` position exist per projection:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, desc, match, node, param

    person = node("Person", name="p")
    statement = (
        match(person)
        .returning(person["display_name"], person["rating"])
        .distinct()
        .order_by(desc(person["rating"]))
        .skip(param("offset"))
        .limit(param("limit"))
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
    RETURN DISTINCT p.display_name, p.rating
      ORDER BY p.rating DESC SKIP $offset LIMIT $limit

``DISTINCT`` marks the projection. Ordering and pagination items are expressions read in
the projection's own output scope: they can name a projected item or its alias as well as
a name visible before the projection. The library does not check whether the ordering is
valid for the projection. Neo4j rejects an invalid ordering. A bare expression in
``order_by`` sorts ascending without an ``ASC`` token, and a bare string names a projected
or incoming name, as in a projection position. Use ``asc()`` when the token should appear:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, asc, match, node

    person = node("Person", name="p")
    statement = (
        match(person)
        .returning(person["display_name"])
        .order_by(asc(person["rating"]))
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN p.display_name ORDER BY p.rating ASC

Pagination accepts an integer literal, including a negative one, or any expression whose
runtime value the server decides. The sign is Neo4j's to assess, so a page size is usually
a parameter.

.. _group-by:

Group explicitly
----------------

``group_by`` names the grouping keys. ``group_by_all`` renders ``GROUP BY ALL``. Both
arrived in Neo4j 2026.07 for Cypher 25, so a statement that uses one selects the
``CYPHER 25`` prefix under ``Language.AUTO``:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, count, match, node

    movie = node("Movie", name="m")
    statement = (
        match(movie)
        .returning(movie["genre"].alias("genre"), count(movie).alias("films"))
        .group_by("genre")
        .order_by("genre")
    )

    renderer = Renderer.get(
        Configuration(server_version="2026.10", pretty_print=True)
    )
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CYPHER 25
    MATCH (m:Movie)
    RETURN m.genre AS genre, count(m) AS films
      GROUP BY genre ORDER BY genre

A key can be a name the projection does not return. Such a key is not returned:

.. code-block:: python

    statement = (
        match(movie)
        .returning(count(movie).alias("films"))
        .group_by(movie["year"])
    )
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CYPHER 25
    MATCH (m:Movie)
    RETURN count(m) AS films
      GROUP BY m.year

A bare string in ``group_by`` is a variable name, as in a projection position.
``group_by`` and ``group_by_all`` work on both ``RETURN`` and ``WITH``. Repeated
``group_by`` calls append keys, and a projection takes one grouping form.

The key is an expression. ``group_by`` refuses ``*``, an alias and an item that is not an
expression. It does not inspect the expression content. Neo4j rejects the combinations its
grammar forbids.

``group_by_all`` renders the short form:

.. code-block:: python

    statement = (
        match(movie)
        .returning(movie["genre"].alias("genre"), count(movie).alias("films"))
        .group_by_all()
    )
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CYPHER 25
    MATCH (m:Movie)
    RETURN m.genre AS genre, count(m) AS films
      GROUP BY ALL

Grouping closes the projection scope. The library rejects a later clause that reads a
dropped name. It does not model aggregation, so an ungrouped filter beside an aggregate
renders. Neo4j rejects that statement.

.. _computed-values:

Compute values in the projection
--------------------------------

Arithmetic and string expressions use the Python operators:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node("Person", name="p")
    statement = match(person).returning(
        person["rating"] + 1,
        person["first_name"] + " " + person["last_name"],
        person["tags"][0],
        person["tags"][param("index")],
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
    RETURN p.rating + 1, p.first_name + ' ' + p.last_name,
      p.tags[0], p.tags[$index]

A string index on an expression reads a static property. An integer or expression index
builds a subscript, which keeps a parameter a parameter instead of interpolating its text.

``concat`` renders the ``||`` operator. The `operators manual
<https://neo4j.com/docs/cypher-manual/current/expressions/operators/>`_ states its operand
rules:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, concat, match, node

    person = node("Person", name="p")
    statement = match(person).returning(
        concat(concat(person["first_name"], " "), person["last_name"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN p.first_name || ' ' || p.last_name

``map_`` builds a map value whose entries are expressions, which is how a projection
shapes a result object:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, lit, map_, match, node

    person = node("Person", name="p")
    statement = match(person).returning(
        map_({"uid": person["uid"], "kind": lit("person")})
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN {uid: p.uid, kind: 'person'}

Map keys are names and keep their insertion order. A bare string as a map value stays a
literal, so a variable value needs ``name()`` or a property read. See :doc:`parameters`
for how literal and map values are snapshotted.

.. _conditional-expression:

Choose between values with CASE
-------------------------------

``case_when`` builds one ``WHEN condition THEN value`` branch. ``case`` collects the
branches and an optional ``else_``. Without ``else_``, no ``ELSE`` part renders:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        case,
        case_when,
        match,
        node,
    )

    person = node("Person", name="p")
    statement = match(person).returning(
        case(
            case_when(person["age"] < 18, "minor"),
            else_="adult",
        )
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person)
    RETURN CASE WHEN p.age < 18 THEN 'minor' ELSE 'adult' END

The branch condition is a predicate, built with the library operators or wrapped with
``condition()``, and the branch value is an expression. A name that a preceding ``WITH``
does not provide is rejected, except where a ``raw()`` projection leaves the names
unknown. Only the searched form is built. The form that compares one operand against each
branch is refused at construction, and ``raw()`` builds it.

.. _map-projection:

Project selected properties into a map
--------------------------------------

``map_projection`` builds a map projection from a variable. The library checks the name,
not the value type. Property names are quoted by the identifier rules, entry values are
expressions, and ``all_properties=True`` adds the ``.*`` selector before the others:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, map_projection, match, node

    person = node("Person", name="p")
    statement = match(person).returning(
        map_projection(
            person,
            properties=("uid", "name"),
            entries={"total": person["a"] + person["b"] + person["c"]},
        )
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
    RETURN p{.uid, .`name`, total: p.a + p.b + p.c}

The base is built from a named node or relationship pattern, or from a variable returned
by ``name()``, and it reads the name the earlier clause bound. At least one selector is
required. The bare variable selector is an entry: ``entries={"m": name("m")}`` renders
``m: m``. Duplicate keys are rejected at construction, and a reserved key such as ``name``
is quoted in the rendered selector.

.. _comprehensions:

Iterate a list inside an expression
-----------------------------------

``list_comprehension`` and ``reduce`` iterate a list inside one expression. The
comprehension binds its element variable, ``reduce`` binds an accumulator and an element
variable, and neither name is visible outside the expression:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        list_comprehension,
        match,
        name,
        node,
    )

    person = node("Person", name="p")
    statement = match(person).returning(
        list_comprehension(
            name("x"),
            person["roles"],
            where=name("x")["kind"] == "lead",
            result=name("x")["title"],
        )
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN [x IN p.`roles` WHERE x.kind = 'lead' | x.title]

The predicate and the mapping expression are optional: without a mapping the kept element
itself is the result. With neither option, the comprehension renders ``[x IN list]``, with
no ``WHERE`` clause and no mapping expression, and does not filter anything. ``reduce``
folds a list into one value through a combining expression:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        assign,
        match,
        name,
        node,
        reduce,
    )

    person = node("Person", name="p")
    statement = match(person).set_(
        assign(
            person["score"],
            reduce(
                name("total"), 0,
                name("n"), person["ratings"], name("total") + name("n"),
            ),
        )
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) SET p.`score` = reduce(total = 0, n IN p.ratings | total + n)

The source list is read in the enclosing scope. The comprehension's element name is
visible only in the filter and the mapping. In ``reduce``, the initial value and source
list are read in the enclosing scope, and the accumulator and element are visible only
in the combining expression.

.. _pattern-comprehensions:

Project a result for each pattern match
---------------------------------------

``pattern_comprehension`` builds ``[pattern WHERE predicate | result]``. ``pattern`` is a
pattern element from the AST, such as a relationship chain or a named path phrase. The
builder renders the pattern as supplied. It does not decide which patterns the server
accepts. For which patterns Cypher accepts, see the `Pattern comprehension section of the
Cypher Manual
<https://neo4j.com/docs/cypher-manual/current/expressions/list-expressions/#pattern-comprehension>`_.
``result`` is required and can be any expression, including a map projection. ``where``
is an optional condition:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        map_projection,
        match,
        node,
        pattern_comprehension,
    )

    member = node(name="c")
    team = node("Team", name="team")
    statement = match(member).returning(
        pattern_comprehension(
            member.relationship_to(team, "MAINTAINED_BY"),
            map_projection(team, properties=("id", "name")),
        )
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (c)
    RETURN [(c)-[:MAINTAINED_BY]->(team:Team) | team{.`id`, .`name`}]

The names the pattern declares are visible in ``where`` and ``result``, and names already
bound outside the expression remain readable there. A declared name that the enclosing
scope does not bind is local to the expression, and the expression contributes no reads to
the clause that holds it.

.. _quantified-list-predicates:

Test the elements of a list
---------------------------

``all_``, ``any_``, ``none`` and ``single`` render a quantified list predicate as
``quantifier(x IN list WHERE condition)``. ``all_`` and ``any_`` carry a trailing
underscore because ``all`` and ``any`` are Python builtins. The other two keep their
Cypher spelling.

The condition is required: a predicate answers a boolean, so it filters in ``WHERE`` and
combines with ``&``, ``|``, ``^`` and ``~``. The source list is read in the enclosing
scope, and the element variable is bound in the condition only, so it stays invisible to
the clauses around the predicate and a source that reads the same name refers to the
outer one.

The library renders the predicate and does not evaluate it.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        all_,
        any_,
        name,
        node,
        none,
        returning,
        single,
    )

    person = node("Person", name="p")
    ratings = person["ratings"]
    rating = name("rating")
    renderer = Renderer.get(Configuration(server_version="5.26"))

    every_high = match(person).returning(all_(rating, ratings, rating >= 4))
    print(renderer.render(every_high).cypher)

    some_high = match(person).returning(any_(rating, ratings, rating >= 4))
    print(renderer.render(some_high).cypher)

    no_high = match(person).returning(none(rating, ratings, rating >= 4))
    print(renderer.render(no_high).cypher)

    one_high = match(person).returning(single(rating, ratings, rating >= 4))
    print(renderer.render(one_high).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN all(rating IN p.ratings WHERE rating >= 4)
    MATCH (p:Person) RETURN any(rating IN p.ratings WHERE rating >= 4)
    MATCH (p:Person) RETURN none(rating IN p.ratings WHERE rating >= 4)
    MATCH (p:Person) RETURN single(rating IN p.ratings WHERE rating >= 4)
