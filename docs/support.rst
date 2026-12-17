Supported Cypher
================

.. meta::
   :description: Maps each cheat-sheet feature to its builder and names the features that
      are not yet implemented or not planned

This page maps the library's surface to the groups and terms of the Cypher 25
`cheat sheet <https://neo4j.com/docs/cypher-manual/25/cheat-sheet/>`_. Every builder
listed under a supported heading renders the named feature. Each entry links to the page
that documents its constraints, variants and release floors. The two lists at the end name
what this release does not cover. Every :ref:`Not yet <support-not-yet>` entry links to
its issue.

:doc:`targets` explains how the declared release selects syntax.

Read
----

``MATCH``
~~~~~~~~~

``node()`` builds a node pattern, and ``match()`` starts a read statement. See
:doc:`patterns` and :doc:`reading`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    movie = node("Movie", name="m")
    statement = (
        match(movie)
        .match(node(name="m").relationship_from(node(), "DIRECTED"))
        .returning(movie["title"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (m:Movie)
    MATCH (m)<-[:DIRECTED]-()
    RETURN m.title

``path_phrase`` builds a path pattern and carries its ``variable`` and ``selector``. See
:ref:`the path variable <path-variable>` and :ref:`path selectors <path-selector>`.

``shortest(param("k"))`` renders ``SHORTEST $k``. See
:ref:`path selectors <path-selector>` for the other forms.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Quantifier,
        Renderer,
        match,
        name,
        node,
        param,
        path_phrase,
        shortest,
    )

    knows = node("Person", name="a").relationship_to(
        node("Person"), "KNOWS", quantifier=Quantifier.one_or_more()
    )
    statement = match(
        path_phrase(knows, variable=name("p"), selector=shortest(param("k")))
    ).returning(name("p"))

    renderer = Renderer.get(
        Configuration(server_version="2025.06", pretty_print=True)
    )
    print(renderer.render(statement).cypher)

.. code-block:: text

    CYPHER 25
    MATCH p = SHORTEST $k (a:Person)-[:KNOWS]->+(:Person)
    RETURN p

``optional_match`` renders ``OPTIONAL MATCH``. See :ref:`optional match <optional-match>`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    statement = (
        match(person)
        .optional_match(
            node(name="p").relationship_to(node("Movie"), "ACTED_IN")
        )
        .returning(person["display_name"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) OPTIONAL MATCH (p)-[:ACTED_IN]->(:Movie)
    RETURN p.display_name

``SEARCH``
~~~~~~~~~~

``vector_search()`` and ``fulltext_search()`` attach a ``SEARCH`` subclause to the
preceding ``MATCH`` or ``OPTIONAL MATCH``. See
:ref:`search a vector or full-text index <search-clause>`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    movie = node("Movie", name="movie")
    statement = match(movie).vector_search(
        "movie", "moviePlots", [1, 2, 3], 4
    ).returning(movie["title"])

    renderer = Renderer.get(Configuration(server_version="2026.10", pretty_print=True))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CYPHER 25
    MATCH (movie:Movie)
      SEARCH movie IN (
        VECTOR INDEX moviePlots
        FOR [1, 2, 3]
        LIMIT 4
      )
    RETURN movie.title

``UNWIND``
~~~~~~~~~~

``unwind`` renders ``UNWIND``. See :ref:`Filter an UNWIND through WITH <unwind-with>`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, name, node, unwind

    person = node("Person", name="p")
    statement = (
        match(person)
        .unwind(person["tags"], name("tag"))
        .returning(person["uid"], name("tag"))
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
    UNWIND p.tags AS tag
    RETURN p.uid, tag

``WHERE``
~~~~~~~~~

Conditions combine comparisons with ``&`` (AND), ``|`` (OR), ``^`` (XOR) and ``~``
(NOT), plus the membership, string and regular-expression predicates. See
:ref:`condition builders <condition-builders>` for each builder in turn.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        match,
        node,
        param,
        starts_with,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(
            (person["age"] < param("max_age"))
            & starts_with(person["uid"], "A")
        )
        .returning(person["uid"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE p.age < $max_age AND p.uid STARTS WITH 'A'
    RETURN p.uid

``predicate=`` adds an inline element predicate to a node or relationship. See
:ref:`test an element while the pattern matches <element-predicate>`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, name, node

    person = node("Person", name="p", predicate=name("p")["enabled"])
    statement = match(person).returning(person["display_name"])
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person WHERE p.enabled) RETURN p.display_name

``has_label`` tests a node's labels or a relationship's type. See
:ref:`label expression predicates <label-expression-predicate>`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, has_label, match, node

    person = node("Person", name="p")
    statement = (
        match(person).where(has_label(person, "Director")).returning(person)
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE p:Director RETURN p

``is_labeled`` and ``is_not_labeled`` render ``IS [NOT] LABELED``. See
:ref:`label expression predicates <label-expression-predicate>`.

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

``is_type`` and ``is_not_type`` render ``IS [NOT] :: type``. See
:ref:`type predicates <type-predicate>`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, is_type, match, node

    person = node("Person", name="p")
    statement = (
        match(person)
        .where(is_type(person["uid"], "STRING", not_null=True))
        .returning(person["uid"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
      WHERE p.uid IS :: STRING NOT NULL
    RETURN p.uid

Path pattern expressions
~~~~~~~~~~~~~~~~~~~~~~~~

``path_pattern`` builds a path pattern expression from a relationship chain. See
:ref:`path pattern expressions <path-pattern-expression>`.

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
        .where(path_pattern(works_for))
        .returning(person["uid"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person) WHERE (p:Person)-[:WORKS_FOR]->(:Person {uid: 'p1'})
    RETURN p.uid

``RETURN``
~~~~~~~~~~

``returning``, ``distinct``, ``order_by``, ``skip`` and ``limit`` build projections.
``desc`` and ``asc`` write the sort direction. See :ref:`projection <projection>`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    movie = node("Movie", name="m")
    statement = (
        match(movie)
        .returning(movie["title"])
        .distinct()
        .order_by(movie["title"])
        .skip(10)
        .limit(5)
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (m:Movie)
    RETURN DISTINCT m.title ORDER BY m.title SKIP 10 LIMIT 5

``WITH``
~~~~~~~~

``with_`` ends one query part and starts the next. See :doc:`composing`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, desc, match, node

    person = node("Person", name="p")
    statement = (
        match(person)
        .with_(person)
        .order_by(desc(person["rating"]))
        .limit(1)
        .returning(person["display_name"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
    WITH p ORDER BY p.rating DESC LIMIT 1
    RETURN p.display_name

``GROUP BY``
~~~~~~~~~~~~

``group_by`` names the grouping keys. ``group_by_all`` renders ``GROUP BY ALL``. Both are
Cypher 25 only and need Neo4j 2026.07. See :ref:`group-by`:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, count, match, node

    movie = node("Movie", name="m")
    keyed = (
        match(movie)
        .returning(movie["genre"].alias("genre"), count(movie).alias("films"))
        .group_by("genre")
        .order_by("genre")
    )
    renderer = Renderer.get(
        Configuration(server_version="2026.10", pretty_print=True)
    )
    print(renderer.render(keyed).cypher)

.. code-block:: cypher

    CYPHER 25
    MATCH (m:Movie)
    RETURN m.genre AS genre, count(m) AS films
      GROUP BY genre ORDER BY genre

Write
-----

``CREATE``
~~~~~~~~~~

``create`` builds a ``CREATE`` clause from node and relationship patterns. See
:doc:`writing`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, create, node, param

    statement = create(
        node("Person", name="p", properties={"email": param("email")})
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CREATE (p:Person {email: $email})

``MERGE``
~~~~~~~~~

``merge`` builds ``MERGE`` with one ``on_create`` and one ``on_match`` action. See
:doc:`writing`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, assign, merge, node, param

    person = node("Person", name="p", properties={"email": param("email")})
    statement = (
        merge(person).on_match(assign(person["seen_at"], param("now")))
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MERGE (p:Person {email: $email})
        ON MATCH SET p.seen_at = $now

``SET``
~~~~~~~

``set_`` takes ``assign``, ``update_properties`` and ``set_labels``. See :doc:`writing`
and :ref:`dynamic labels <dynamic-label>`.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        assign,
        match,
        node,
        set_labels,
    )

    person = node("Person", name="p")
    statement = (
        match(person)
        .set_(assign(person["age"], 36), set_labels(person, "Employee"))
        .returning(person["display_name"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) SET p.age = 36, p:Employee
    RETURN p.display_name

``REMOVE``
~~~~~~~~~~

``remove`` removes properties and labels. See :doc:`writing`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, set_labels

    person = node("Person", name="p")
    statement = (
        match(person)
        .remove(person["age"], set_labels(person, "Employee"))
        .returning(person["display_name"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) REMOVE p.age, p:Employee
    RETURN p.display_name

``DELETE``
~~~~~~~~~~

``delete`` and ``detach_delete`` render ``DELETE`` and ``DETACH DELETE``. See
:doc:`writing`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    statement = match(person).detach_delete(person)
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) DETACH DELETE p

Patterns
--------

Node patterns
~~~~~~~~~~~~~

``node()`` and ``with_labels`` build node patterns. See :doc:`patterns`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node

    person = node("Person", name="p")
    statement = (
        match(person.with_labels("Employee"))
        .returning(person["display_name"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person:Employee) RETURN p.display_name

Label expressions
~~~~~~~~~~~~~~~~~

:func:`~cypher_dsl.label` terms, ``ANY_LABEL`` and the dynamic label factories build label
expressions. See :ref:`label expressions <label-expression>`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, label, match, node

    pattern = node(label("Movie") | label("Person"), name="n")
    statement = match(pattern).returning(pattern["title"])
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (n:Movie|Person) RETURN n.title

``dynamic_label``, ``label_any`` and ``label_all`` build dynamic labels. See
:ref:`dynamic labels <dynamic-label>`.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        label,
        label_any,
        match,
        node,
        param,
    )

    pattern = node(label("Person") & label_any(param("tags")), name="n")
    statement = match(pattern).returning(pattern["display_name"])
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (n:Person&$any($tags)) RETURN n.display_name

Relationship patterns
~~~~~~~~~~~~~~~~~~~~~

``relationship_to``, ``relationship_from``, ``relationship_with`` and
``relationship_pattern`` build relationship patterns. See :doc:`patterns`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, label, match, node

    credits = node("Person", name="p").relationship_to(
        node("Movie"), label("ACTED_IN") | label("DIRECTED"), name="r"
    )
    statement = match(credits).returning(credits["character"])
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)-[r:ACTED_IN|DIRECTED]->(:Movie)
    RETURN r.character

Quantified path patterns
~~~~~~~~~~~~~~~~~~~~~~~~

``quantified`` repeats a relationship chain. See :ref:`quantified relationships
<quantified-relationship>` and :ref:`quantified path patterns <quantified-path-pattern>`.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Quantifier,
        Renderer,
        match,
        name,
        node,
    )

    source = node("Station", name="s")
    target = node("Station", name="t")
    route = source.relationship_to(target, "LINK").quantified(
        Quantifier.between(1, 3),
        where=source["departs"] < target["departs"],
    )
    statement = match(route).returning(name("s"), name("t"))
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH ((s:Station)-[:LINK]->(t:Station) WHERE s.departs < t.departs){1,3}
    RETURN s, t

See :ref:`path phrases <path-phrase>` for composed segments.

Composed queries
----------------

``UNION``
~~~~~~~~~

``union`` combines whole statements and returns a draft. ``all=True`` renders
``UNION ALL``. See :doc:`composing`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, union

    person = node("Person", name="n")
    movie = node("Movie", name="n")
    statement = union(
        match(person).returning(person),
        match(movie).returning(movie),
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (n:Person) RETURN n
    UNION
    MATCH (n:Movie) RETURN n

Subqueries and procedures
-------------------------

``CALL``
~~~~~~~~

``call`` builds a ``CALL`` subquery. ``optional_call`` renders ``OPTIONAL CALL``. See
:doc:`subqueries`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, name, node

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    acted = node(name="p").relationship_to(movie, "ACTED_IN")
    body = match(acted).returning(
        movie["title"].alias("title")
    )
    statement = match(person).call(
        body, imports=("p",)
    ).returning(name("title"))
    renderer = Renderer.get(
        Configuration(server_version="5.26", pretty_print=True)
    )
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)
    CALL (p) {
      MATCH (p)-[:ACTED_IN]->(m:Movie)
      RETURN m.title AS title
    }
    RETURN title

``CALL ... IN TRANSACTIONS``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``InTransactions`` adds the transaction modifier. See :ref:`Write in batches
<in-transactions>`.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        InTransactions,
        Renderer,
        create,
        fn,
        name,
        node,
        unwind,
    )

    body = create(node("Clone", properties={"uid": name("item")}))
    statement = (
        unwind(fn("range", 1, 1_000), name("item"))
        .call(
            body,
            imports=("item",),
            in_transactions=InTransactions(rows=100, concurrency=4),
        )
        .returning(name("item"))
    )
    renderer = Renderer.get(
        Configuration(server_version="5.26", pretty_print=True)
    )
    print(renderer.render(statement).cypher)

.. code-block:: text

    UNWIND range(1, 1000) AS item
    CALL (item) {
      CREATE (:Clone {uid: item})
    } IN 4 CONCURRENT TRANSACTIONS OF 100 ROWS
    RETURN item

Procedures
~~~~~~~~~~

``call_procedure``, ``yielding`` and ``optional_call_procedure`` build procedure calls.
See :doc:`procedures`.

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, call_procedure, name, param

    statement = (
        call_procedure("dbms.checkConfigValue", param("setting"), "true")
        .yielding("valid")
        .returning(name("valid"))
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    CALL dbms.checkConfigValue($setting, 'true') YIELD valid RETURN valid

``EXISTS``
~~~~~~~~~~

``exists`` builds an ``EXISTS`` subquery expression. See :ref:`exists-subquery`.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        exists,
        match,
        node,
        param,
    )

    person = node("Person", name="p")
    dog = node("Dog", name="d")
    walked = match(node(name="p").relationship_to(dog, "HAS_DOG")).where(
        dog["name"] == param("dog_name")
    )
    statement = match(person).where(exists(walked)).returning(person["name"])
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person)
      WHERE EXISTS {
        MATCH (p)-[:HAS_DOG]->(d:Dog)
          WHERE d.`name` = $dog_name
      }
    RETURN p.`name`

``COUNT`` and ``COLLECT``
~~~~~~~~~~~~~~~~~~~~~~~~~

``count_subquery`` and ``collect_subquery`` build the ``COUNT { ... }`` and
``COLLECT { ... }`` subquery expressions. See
:ref:`Count the rows of a subquery <count-subquery>` and
:ref:`Collect a subquery into a list <collect-subquery>`.

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        count_subquery,
        lit,
        match,
        node,
    )

    person = node("Person", name="p")
    walked = match(node(name="p").relationship_to(node("Dog"), "HAS_DOG"))
    statement = (
        match(person)
        .where(count_subquery(walked) > lit(1))
        .returning(person["name"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person)
      WHERE COUNT {
        MATCH (p)-[:HAS_DOG]->(:Dog)
      } > 1
    RETURN p.`name`

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        collect_subquery,
        in_,
        lit,
        match,
        node,
    )

    person = node("Person", name="p")
    dog = node("Dog", name="d")
    dogs = match(node(name="p").relationship_to(dog, "HAS_DOG")).returning(dog["name"])
    statement = (
        match(person)
        .where(in_(lit("Ozzy"), collect_subquery(dogs)))
        .returning(person["name"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: text

    MATCH (p:Person)
      WHERE 'Ozzy' IN COLLECT {
        MATCH (p)-[:HAS_DOG]->(d:Dog) RETURN d.`name`
      }
    RETURN p.`name`

Expressions
-----------

Expressions use the builders in :doc:`reading` and :doc:`parameters`. A property read can
use a computed key for a dynamic property name:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    person = node("Person", name="p")
    statement = match(person).where(person[param("prop")] > 40).returning(
        person["display_name"]
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE p[$prop] > 40 RETURN p.display_name

``concat`` renders the ``||`` operator. See :ref:`computed values <computed-values>`.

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

``condition()`` wraps a boolean expression or parameter for a predicate position. See
:ref:`condition builders <condition-builders>`.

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
        match(person).where(condition(param("active"))).returning(person)
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) WHERE $active RETURN p

``list_comprehension`` and ``reduce`` build list expressions. See
:ref:`list comprehensions and folds <comprehensions>`:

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
    statement = (
        match(person)
        .returning(
            list_comprehension(
                name("x"),
                person["roles"],
                where=name("x")["kind"] == "lead",
                result=name("x")["title"],
            )
        )
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) RETURN [x IN p.`roles` WHERE x.kind = 'lead' | x.title]

``reduce`` needs both bindings and the combining expression:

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
    statement = (
        match(person)
        .set_(
            assign(
                person["score"],
                reduce(
                    name("total"), 0,
                    name("n"), person["ratings"], name("total") + name("n"),
                ),
            )
        )
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person) SET p.`score` = reduce(total = 0, n IN p.ratings | total + n)

``pattern_comprehension`` builds ``[pattern WHERE predicate | result]``. See
:ref:`pattern comprehensions <pattern-comprehensions>`:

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

``all_``, ``any_``, ``none`` and ``single`` build quantified list predicates. See
:ref:`quantified list predicates <quantified-list-predicates>`:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        all_,
        any_,
        match,
        name,
        node,
        none,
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

.. code-block:: text

    MATCH (p:Person) RETURN all(rating IN p.ratings WHERE rating >= 4)
    MATCH (p:Person) RETURN any(rating IN p.ratings WHERE rating >= 4)
    MATCH (p:Person) RETURN none(rating IN p.ratings WHERE rating >= 4)
    MATCH (p:Person) RETURN single(rating IN p.ratings WHERE rating >= 4)

``map_projection`` builds a map projection. See :ref:`map projection <map-projection>`:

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

``CASE``
~~~~~~~~

``case`` and ``case_when`` build the searched ``CASE`` form. See
:ref:`conditional expressions <conditional-expression>`:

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

Functions
---------

``fn()`` builds any call by name, including dot-qualified names. These functions have
their own builders:

.. list-table::
   :header-rows: 1

   * - Builder
     - Renders
   * - ``count(value)``
     - ``count(value)``
   * - ``count(value, distinct=True)``
     - ``count(DISTINCT value)``
   * - ``count(asterisk())``
     - ``count(*)``
   * - ``coalesce(value, *fallbacks)``
     - ``coalesce(value, ...)``
   * - ``element_id(value)``
     - ``elementId(value)``
   * - ``head(value)``
     - ``head(value)``
   * - ``length(path)``
     - ``length(path)``
   * - ``nodes(path)``
     - ``nodes(path)``
   * - ``properties(value)``
     - ``properties(value)``
   * - ``relationships(path)``
     - ``relationships(path)``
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

See :ref:`Call functions <functions>` for the argument, operand and naming rules:

.. code-block:: python

    from cypher_dsl import (
        Configuration,
        Renderer,
        coalesce,
        count,
        element_id,
        head,
        match,
        name,
        node,
        properties,
        size,
        to_boolean,
        to_boolean_or_null,
        to_float,
        to_float_or_null,
        to_integer,
        to_integer_or_null,
        type_,
    )

    person = node("Person", name="p")
    acted = person.relationship_to(node("Movie"), "ACTED_IN", name="r")
    statement = match(acted).returning(
        count(person).alias("people"),
        element_id(person).alias("identifier"),
        coalesce(person["nickname"], "unknown").alias("nickname"),
        head(person["tags"]).alias("first_tag"),
        properties(person).alias("props"),
        size(person["tags"]).alias("tag_count"),
        to_boolean(person["enabled"]).alias("enabled"),
        to_boolean_or_null(person["enabled"]).alias("enabled_or_null"),
        to_float(person["rating"]).alias("rating"),
        to_float_or_null(person["rating"]).alias("rating_or_null"),
        to_integer(person["age"]).alias("age"),
        to_integer_or_null(person["age"]).alias("age_or_null"),
        type_(name("r")).alias("kind"),
    )
    renderer = Renderer.get(Configuration(server_version="5.26", pretty_print=True))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)-[r:ACTED_IN]->(:Movie)
    RETURN count(p) AS people,
      elementId(p) AS identifier,
      coalesce(p.nickname, 'unknown') AS nickname,
      head(p.tags) AS first_tag,
      properties(p) AS props,
      size(p.tags) AS tag_count,
      toBoolean(p.enabled) AS enabled,
      toBooleanOrNull(p.enabled) AS enabled_or_null,
      toFloat(p.rating) AS rating,
      toFloatOrNull(p.rating) AS rating_or_null,
      toInteger(p.age) AS age,
      toIntegerOrNull(p.age) AS age_or_null,
      type(r) AS kind

Targets
-------

The rendered text depends on the declared release and language. See :doc:`targets`.

.. _support-delegated:

What Neo4j checks
-----------------

The library holds no catalogue, no data and no server connection, so these checks are left
to the server:

- Endpoint legality when a write pattern names an already bound node. The reference
  occurrence sends only the name, with no labels and no property map for the server to
  compare. Whether the statement is legal is Neo4j's check.
- Column agreement across ``UNION`` branches.
- The output columns a procedure produces, and whether a ``YIELD`` item names one.
- Whether a grouping key and the projected aggregates form a legal ``GROUP BY``.
- Which query bodies ``EXISTS``, ``COUNT`` and ``COLLECT`` accept, including a writing
  body.
- Query parts: in Cypher 5, a ``WITH`` between a write clause and a later reading
  clause. The
  `WITH manual <https://neo4j.com/docs/cypher-manual/current/clauses/with/>`_ states that
  Cypher 25 no longer requires it.
- Whether ``nodes()``, ``relationships()`` and ``length()`` receive a path, and whether a
  scalar function receives an argument of the kind the server requires.
- Whether a group variable is used as a write endpoint or an update target, and whether a
  write endpoint is legal at all.
- Whether a pattern makes sense for the graph: label existence, node versus path, and
  property types.
- ``SEARCH`` index resolution: whether the named index exists, is a vector or full-text
  index of the kind the binding needs, and carries the properties a vector filter uses.
  The `SEARCH manual <https://neo4j.com/docs/cypher-manual/25/clauses/search/>`_ states
  those rules and the pattern shapes a search accepts.
- Whether a search query, limit, analyzer or skip expression has the type the server
  requires, and whether a vector filter predicate is one the server allows.
- Whether a parameter can stand in for an index name. Neo4j 2026.10.2 rejects one in a
  ``FULLTEXT INDEX`` clause, and a ``VECTOR INDEX`` clause does not accept one.

.. _support-not-yet:

Not yet
-------
The entries below are the known missing constructs. The list is not exhaustive. The order
is not the priority. Use the linked GitHub issues to vote.

- ``FOREACH (x IN list | SET ...)``: an updating loop. Tracked in
  `#2 <https://github.com/neo-technology-field/cypher-dsl-python/issues/2>`_.
- ``CASE <expr> WHEN ... THEN ... ELSE ... END``: the simple ``CASE`` form. The
  searched form is built. Tracked in
  `#3 <https://github.com/neo-technology-field/cypher-dsl-python/issues/3>`_.
- ``INTEGER | FLOAT``: a closed union of type names in a type predicate. The simple
  type names are built. Tracked in
  `#4 <https://github.com/neo-technology-field/cypher-dsl-python/issues/4>`_.
- ``LIST<...>``, ``VECTOR<...>``, ``INTEGER LIST`` and ``INTEGER ARRAY``: parametrised
  and postfix types in a type predicate. Tracked in
  `#5 <https://github.com/neo-technology-field/cypher-dsl-python/issues/5>`_.
- Match modes and path modes: ``DIFFERENT RELATIONSHIPS``, ``REPEATABLE ELEMENTS``,
  ``WALK``, ``TRAIL`` and ``ACYCLIC``, the grammar that surrounds a path pattern beside
  the :ref:`path selectors <path-selector>`. They are Cypher 25 only. Tracked in
  `#6 <https://github.com/neo-technology-field/cypher-dsl-python/issues/6>`_.
- ``USING INDEX``, ``INDEX SEEK``, ``SCAN``, ``JOIN``: planner hints. Tracked in
  `#7 <https://github.com/neo-technology-field/cypher-dsl-python/issues/7>`_.

.. _support-not-planned:

Not planned
-----------
These constructs are not planned. They have no place in a query builder, or they are
alternate spellings for constructs the builders already produce.

- ``LOAD CSV``: a loading tool for demos, not query construction. The builders do not
  produce it.
- ``EXPLAIN`` and ``PROFILE``: developer tooling.
- ``-[:R*1..3]->``: the legacy variable-length syntax, superseded by quantified path
  patterns.
- ``shortestPath()`` and ``allShortestPaths()``: the functions the path selectors
  replace. ``SHORTEST k``, ``ALL SHORTEST`` and ``ANY k`` express them in ``MATCH``,
  where a path variable holds the result, and a shortest path projected per row is a
  ``CALL`` subquery that returns it.
- ``ANY``: a synonym of ``ANY 1``. Use ``any_paths()``, whose count says what the bare
  word leaves implicit.
- ``ANY SHORTEST``: a synonym of ``SHORTEST 1``. Use ``shortest(1)``.
- ``PATH`` and ``PATHS``: filler words after a selector, such as ``ALL PATHS`` for
  ``ALL``. The built selectors leave them out.
- ``CREATE INDEX``, ``CREATE CONSTRAINT`` and graph types: schema management, not query
  construction.
- ``SHOW INDEXES`` and the other ``SHOW`` commands: administrative and introspection
  commands. Procedure calls cover the introspection the builders support.
- ``USE database``: the executing session selects the database. ``USE`` serves shells
  and the Browser, and a builder cannot validate a graph it never connects to.
- ``OFFSET``: a synonym of ``SKIP``. Use ``skip()``.
- ``INSERT``: a synonym of ``CREATE`` that requires ``&`` between labels. Use
  ``create()``.
- ``IS TYPED``: the long spelling of ``IS ::``. Use ``is_type()``.
- ``UNION DISTINCT`` and brace-grouped unions: explicit spellings of ``UNION``, which
  already removes duplicates.
- ``FILTER`` and ``LET``: clauses for what ``WHERE`` and ``WITH ... AS`` already do.
- ``GROUP BY ()``: the empty grouping. An aggregate-only projection already groups every
  row, so the form states what the projection already means.
- ``FOR x IN [1, 2, 3]``: a row producer that ``unwind()`` already covers.
- ``FINISH``: a query that returns nothing already ends at its write clause.
- ``NEXT`` and standalone ``WHEN ... THEN ... ELSE ...``: conditional and sequential
  forms that a ``CALL`` subquery with a filter and a ``WITH`` boundary already cover.
