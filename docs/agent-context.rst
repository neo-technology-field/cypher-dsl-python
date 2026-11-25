Agent context for a consuming project
=====================================

.. meta::
   :description: States the library rules a consuming project can paste into its
      AGENTS.md

A project that uses this library can paste the block below into its own ``AGENTS.md``, so
a coding agent works from the library's actual behaviour rather than from a guess.

.. code-block:: text

    ## cypher-dsl

    Build Cypher queries as Python syntax objects and render them to text plus
    parameters. Import the builders from `cypher_dsl`. The library has no runtime
    dependencies and never opens a database connection.

    ### Finalised queries are frozen, render parameter dictionaries are mutable

    `match`, `optional_match`, `create`, `merge`, `unwind`, `returning`, `with_`
    and the procedure calls return a `Builder`. Fluent clause methods such as
    `.where(...)`, `.returning(...)` and `.set_(...)` return a new builder.
    `build()` returns a frozen `Statement`, and `union()` returns a `UnionDraft`.
    Rendering never changes the statement. Each render returns fresh parameter
    dictionaries, so replacing an entry in one leaves the statement and other
    renders alone. Opaque bound values stay caller-owned and are shared by
    identity across renders. Never mutate such a value through a dictionary
    entry.

    ### Unbound parameters belong to the execution layer

    `param(name)` leaves the value open. The rendered text carries `$name`, and
    `rendered.unbound_parameters` names each value the caller still has to supply.
    Pass `rendered.cypher` and `rendered.parameters` to the driver together with
    those values, for example
    `session.run(rendered.cypher, rendered.parameters | {"year": 1999})`.
    `param(name, value)` binds a value when the parameter is built, and it appears
    in `rendered.parameters` rather than in the text. Never interpolate a value
    into Cypher text.

    ### Reuse one renderer per configuration

    `Configuration(server_version="5.26")` declares the target release and, by
    default, `Language.AUTO`. `AUTO` adds a language prefix only when the
    statement's modelled requirements need one. `Language.NONE` never adds a
    prefix, so the database default decides the grammar. The library checks only
    the requirements it models, and `raw()` bypasses that check. The library
    never probes a server, so a declared target that differs from the actual
    one is not detected. Create one renderer per configuration with
    `Renderer.get(configuration)`, or call `statement.render(configuration)`.

    ### The library does not execute queries

    There is no driver, connection, transaction or schema handling in this package.
    Build and render the statement in the application, then execute the rendered
    text through that application's driver. Treat the rendered text as data for
    the driver, and keep every request value in `param()`.
