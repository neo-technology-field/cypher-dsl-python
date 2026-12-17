"""Public-DSL transcriptions for the spatial values page statements in the Cypher Manual.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/values-and-types/spatial.json``; these transcriptions do not restate it. A point
is a ``point`` call whose coordinates are a ``map_`` argument, and a point component is read
as a property of the bound variable.
"""

from collections.abc import Callable

from cypher_dsl import (
    ExpressionInput,
    FunctionInvocation,
    Statement,
    fn,
    map_,
    name,
    returning,
    to_float,
    to_integer,
    with_,
)


def point_map(**coordinates: ExpressionInput) -> FunctionInvocation:
    """Return a point invocation whose coordinate map keeps the keyword order given."""
    return fn("point", map_(dict(coordinates)))


def distance_between_points() -> Statement:
    """Bind two WGS-84 points and return their distance in whole kilometres."""
    first = point_map(latitude=to_float("13.43"), longitude=to_float("56.21")).alias("p1")
    second = point_map(latitude=to_float("13.10"), longitude=to_float("56.41")).alias("p2")
    kilometres = to_integer(fn("point.distance", name("p1"), name("p2")) / 1000).alias("km")
    return with_(first, second).returning(kilometres).build()


def distance_across_dimensions() -> Statement:
    """Return the distance between a 2D and a 3D point, and between the two 2D points."""
    two_d = point_map(x=3, y=0).alias("p2d")
    three_d = point_map(x=0, y=4, z=1).alias("p3d")
    flattened = point_map(x=name("p3d")["x"], y=name("p3d")["y"])
    return (
        with_(two_d, three_d)
        .returning(
            fn("point.distance", name("p2d"), name("p3d")).alias("bad"),
            fn("point.distance", name("p2d"), flattened).alias("good"),
        )
        .build()
    )


def point_types() -> Statement:
    """Return one point of each coordinate kind: 2D and 3D cartesian, 2D and 3D geographic."""
    return returning(
        point_map(x=3, y=0).alias("cartesian_2d"),
        point_map(x=0, y=4, z=1).alias("cartesian_3d"),
        point_map(latitude=12, longitude=56).alias("geo_2d"),
        point_map(latitude=12, longitude=56, height=1000).alias("geo_3d"),
    ).build()


def cartesian_components() -> Statement:
    """Return the coordinates, CRS and SRID of a 2D cartesian point."""
    point = name("p")
    return (
        with_(point_map(x=3, y=4).alias("p"))
        .returning(
            point["x"].alias("x"),
            point["y"].alias("y"),
            point["crs"].alias("crs"),
            point["srid"].alias("srid"),
        )
        .build()
    )


def geographic_components() -> Statement:
    """Return the longitude, latitude, height and derived components of a 3D geographic point."""
    point = name("p")
    return (
        with_(point_map(latitude=3, longitude=4, height=4321).alias("p"))
        .returning(
            point["latitude"].alias("latitude"),
            point["longitude"].alias("longitude"),
            point["height"].alias("height"),
            point["x"].alias("x"),
            point["y"].alias("y"),
            point["z"].alias("z"),
            point["crs"].alias("crs"),
            point["srid"].alias("srid"),
        )
        .build()
    )


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "values-and-types/spatial#distance_between_points": distance_between_points,
    "values-and-types/spatial#distance_across_dimensions": distance_across_dimensions,
    "values-and-types/spatial#point_types": point_types,
    "values-and-types/spatial#cartesian_components": cartesian_components,
    "values-and-types/spatial#geographic_components": geographic_components,
}
