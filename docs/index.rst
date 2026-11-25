cypher-dsl
==========

.. meta::
   :description: Starts with building and rendering a statement and points to the page for
      the next task

Build Cypher queries as Python syntax objects and render them to text plus parameters. The
library covers a read and write subset of Cypher 5, plus the Cypher 25 syntax it models:
``GROUP BY``, ``IS LABELED`` and dynamic label predicates. :doc:`support` lists exactly
which cheat-sheet features it covers and which it does not. It does not connect to a
database, so building a :ref:`statement <statement>` and executing it stay separate
concerns.

.. docs-test: asserts

.. code-block:: python

    from cypher_dsl import Configuration, Renderer, match, node, param

    movie = node("Movie", name="m")
    statement = (
        match(movie)
        .where(movie["released"] < param("year", 2000))
        .returning(movie["title"])
    )
    renderer = Renderer.get(Configuration(server_version="5.26"))
    rendered = renderer.render(statement)

    assert rendered.cypher == (
        "MATCH (m:Movie) WHERE m.released < $year RETURN m.title"
    )
    assert rendered.parameters == {"year": 2000}

Rendering does not change the statement, and every render returns its own parameter
dictionary: changing one result's dictionary leaves the statement and other results alone.
To reuse one query with different request values, build the parameter with ``param(name)``
and no value. The render reports it under ``unbound_parameters``, and the code that runs
the query supplies the value. Request data goes through ``param()`` and never through
string interpolation.

.. toctree::
   :maxdepth: 2
   :caption: Contents

   getting-started
   support
   patterns
   reading
   writing
   composing
   subqueries
   procedures
   parameters
   targets
   running
   agent-context
   errors
   api
