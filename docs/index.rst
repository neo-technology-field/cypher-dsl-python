cypher-dsl
==========

.. meta::
   :description: Starts with building and rendering a statement and points to the page for
      the next task

Build Cypher queries as Python syntax objects and render them to Cypher text plus parameters. The
library covers a read and write subset of Cypher 5, plus the Cypher 25 syntax it models.
:doc:`support` maps that surface to the Cypher 25 cheat sheet.

The library does not connect to a database. :doc:`getting-started` shows how to install the
package and build the first statement. :doc:`targets` explains release and language selection.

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

Every render returns its own parameter dictionary. :doc:`parameters` explains bindings,
literals and unbound names.

.. toctree::
   :maxdepth: 2
   :caption: Guide

   getting-started
   patterns
   reading
   writing
   composing
   subqueries
   procedures
   parameters
   targets
   running

.. toctree::
   :maxdepth: 2
   :caption: Optional add-on

   model

.. toctree::
   :maxdepth: 2
   :caption: Reference

   support
   errors
   api
