Getting started
===============

.. meta::
   :description: Shows how to install the library, build and render a statement, read
      related nodes and write data

The library builds syntax objects. Rendering turns them into Cypher text and a separate
parameter dictionary. Nothing here talks to a server, so the examples run in a unit test
without a database.

Install the package
-------------------

The distribution name is ``cypher-dsl`` and the import name is ``cypher_dsl``. Python 3.11
to 3.15 are supported. Install it from PyPI:

.. code-block:: shell

    pip install cypher-dsl

In a uv project, use ``uv add cypher-dsl``. The package has no runtime dependencies and
ships ``py.typed``.

Build and render a statement
----------------------------

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    movie = node("Movie", name="m")
    statement = (
        match(movie)
        .where(movie["released"] < param("year", 2000))
        .returning(movie["title"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    first = renderer.render(statement)
    second = renderer.render(statement)

    print(first.cypher)
    print(first.parameters)
    print(first.parameters is second.parameters)

.. code-block:: text

    MATCH (m:Movie) WHERE m.released < $year RETURN m.title
    {'year': 2000}
    False

.. _statement:
.. _clause:

The value you build is a statement: a sequence of clauses, here ``MATCH``, ``WHERE`` and
``RETURN``. A clause is one Cypher keyword together with its content. ``WHERE`` is an
attached subclause in this library, and it belongs to the clause it filters, so the
statement above is a ``MATCH`` with an attached ``WHERE`` and a ``RETURN``.

Rendering does not change the statement, and every render returns its own parameter
dictionary: changing one result's dictionary leaves the statement and other results alone.

To reuse one query with different request values, build its parameter with no value:

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    movie = node("Movie", name="m")
    statement = (
        match(movie)
        .where(movie["released"] < param("year"))
        .returning(movie["title"])
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    rendered = renderer.render(statement)

    print(rendered.cypher)
    print(rendered.parameters)
    print(sorted(rendered.unbound_parameters))

.. code-block:: text

    MATCH (m:Movie) WHERE m.released < $year RETURN m.title
    {}
    ['year']

``param("year")`` is an unbound parameter: the render reports it in
``unbound_parameters``, and the code that runs the query supplies the value. The text is
identical for every request, so it can be cached and logged. With the Neo4j driver, the
call is ``session.run(rendered.cypher, {"year": 1999})``. See :doc:`running` for the
handoff and :doc:`parameters` for the binding rules.

Read related nodes
------------------

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, desc, match, node, param

    person = node("Person", name="p")
    movie = node("Movie", name="m")
    acted_in = person.relationship_to(movie, "ACTED_IN", name="r")

    statement = (
        match(acted_in)
        .where(movie["released"] > param("since", 2000))
        .returning(person["display_name"].alias("actor"), movie["title"])
        .order_by(desc(movie["released"]))
        .limit(10)
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(statement).cypher)

.. code-block:: cypher

    MATCH (p:Person)-[r:ACTED_IN]->(m:Movie)
      WHERE m.released > $since
    RETURN p.display_name AS actor, m.title
      ORDER BY m.released DESC LIMIT 10

``relationship_from`` and ``relationship_with`` build incoming and undirected patterns.
``with_labels`` adds labels to an existing pattern instead of creating a second one.

Write data
----------

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, assign, merge, node, param

    person = node("Person", name="p", properties={"email": param("email")})
    upsert = (
        merge(person)
        .on_create(assign(person["created_at"], param("now")))
        .on_match(assign(person["seen_at"], param("now")))
        .returning(person)
    )

    renderer = Renderer.get(Configuration(server_version="5.26"))
    print(renderer.render(upsert).cypher)

.. code-block:: cypher

    MERGE (p:Person {email: $email})
      ON CREATE SET p.created_at = $now
      ON MATCH SET p.seen_at = $now
    RETURN p

``set_`` updates existing nodes, ``delete`` and ``detach_delete`` remove data, and
``unwind`` feeds a bulk write. :doc:`writing` documents these clauses. :doc:`reading`
documents condition operators and ``raw()`` expression text.

What is not available
---------------------

- No OGM, driver connection, transaction or schema installation. Those belong to the
  caller's application or test harness.
- No Cypher parser. The input is Python construction, not Cypher text.
- No automatic parameter binding. A caller decides what becomes a parameter.
- No inline bytes literal. Bind ``bytes`` with ``param()`` and pass it to the driver.
- No complete semantic validator. Clause order, known references, parameter bindings and
  target floors are checked. :ref:`What Neo4j checks <support-delegated>` lists what is
  left to the server.
