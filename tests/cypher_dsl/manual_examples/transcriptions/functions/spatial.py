"""Public-DSL transcriptions for the spatial functions page.

Each transcription returns a finalised statement. The expected text lives beside the upstream
source in ``data/functions/spatial.json``; these transcriptions do not restate it. Every example
is an ordinary call the library renders through ``fn``, with the point coordinate map
written by ``map_``.
"""

from collections.abc import Callable

from cypher_dsl import (
    ExpressionInput,
    FunctionInvocation,
    Statement,
    count,
    create,
    fn,
    lit,
    map_,
    match,
    name,
    node,
    returning,
    with_,
)


def point_map(**coordinates: ExpressionInput) -> FunctionInvocation:
    """Return a point invocation whose coordinate map keeps the keyword order given."""
    return fn("point", map_(dict(coordinates)))


def setup_example_graph() -> Statement:
    """Create the train station, the office and the route the page's examples query."""
    copenhagen = node(
        "TrainStation",
        name="copenhagen",
        properties={"latitude": 55.672874, "longitude": 12.564590, "city": "Copenhagen"},
    )
    malmo = node(
        "Office",
        name="malmo",
        properties={"latitude": 55.611784, "longitude": 12.994341, "city": "Malmö"},
    )
    return create(copenhagen, malmo, copenhagen.relationship_to(malmo, "TRAVEL_ROUTE")).build()


def point_from_longitude_latitude() -> Statement:
    """Return a WGS-84 point from a longitude and a latitude."""
    return returning(point_map(longitude=56.7, latitude=12.78).alias("point")).build()


def point_from_xy_wgs84() -> Statement:
    """Return a WGS-84 point from cartesian coordinates with an explicit CRS."""
    return returning(point_map(x=2.3, y=4.5, crs="WGS-84").alias("point")).build()


def office_point() -> Statement:
    """Return a point built from an office node's stored coordinates."""
    office = node("Office", name="p")
    point = fn("point", map_({"longitude": office["longitude"], "latitude": office["latitude"]}))
    return match(office).returning(point.alias("officePoint")).build()


def point_with_height() -> Statement:
    """Return a WGS-84 point with a height."""
    return returning(point_map(longitude=56.7, latitude=12.78, height=8).alias("point")).build()


def point_from_xy() -> Statement:
    """Return a cartesian point from two coordinates."""
    return returning(point_map(x=2.3, y=4.5).alias("point")).build()


def point_from_xyz() -> Statement:
    """Return a cartesian point from three coordinates."""
    return returning(point_map(x=2.3, y=4.5, z=2).alias("point")).build()


def point_from_null() -> Statement:
    """Return a null point from a null argument."""
    return returning(fn("point", lit(None)).alias("p")).build()


def cartesian_distance() -> Statement:
    """Return the distance between two cartesian points bound by WITH."""
    first = point_map(x=2.3, y=4.5, crs="cartesian").alias("p1")
    second = point_map(x=1.1, y=5.4, crs="cartesian").alias("p2")
    return with_(first, second).returning(fn("point.distance", name("p1"), name("p2")).alias("dist")).build()


def geographic_distance() -> Statement:
    """Return the distance between two points with heights bound by WITH."""
    first = point_map(longitude=12.78, latitude=56.7, height=100).alias("p1")
    second = point_map(latitude=56.71, longitude=12.79, height=100).alias("p2")
    return with_(first, second).returning(fn("point.distance", name("p1"), name("p2")).alias("dist")).build()


def travel_distance() -> Statement:
    """Return the rounded distance between a station and its office."""
    station = node("TrainStation", name="t")
    office = node("Office", name="o")
    train_point = fn("point", map_({"longitude": station["longitude"], "latitude": station["latitude"]}))
    office_point = fn("point", map_({"longitude": office["longitude"], "latitude": office["latitude"]}))
    distance = fn("point.distance", name("trainPoint"), name("officePoint"))
    return (
        match(station.relationship_to(office, "TRAVEL_ROUTE"))
        .with_(train_point.alias("trainPoint"), office_point.alias("officePoint"))
        .returning(fn("round", distance).alias("travelDistance"))
        .build()
    )


def distance_with_null() -> Statement:
    """Return the distance from a null point to a WGS-84 point."""
    point = point_map(longitude=56.7, latitude=12.78)
    return returning(fn("point.distance", lit(None), point).alias("d")).build()


def point_within_bbox_cartesian() -> Statement:
    """Return whether a cartesian point lies inside a box bound by WITH."""
    lower_left = point_map(x=0, y=0, crs="cartesian").alias("lowerLeft")
    upper_right = point_map(x=10, y=10, crs="cartesian").alias("upperRight")
    inside = fn("point.withinBBox", point_map(x=5, y=5, crs="cartesian"), name("lowerLeft"), name("upperRight"))
    return with_(lower_left, upper_right).returning(inside.alias("result")).build()


def train_stations_in_bbox() -> Statement:
    """Count the stations inside a WGS-84 box bound by WITH."""
    station = node("TrainStation", name="t")
    lower_left = point_map(longitude=12.53, latitude=55.66).alias("lowerLeft")
    upper_right = point_map(longitude=12.614, latitude=55.70).alias("upperRight")
    station_point = fn("point", map_({"longitude": station["longitude"], "latitude": station["latitude"]}))
    return (
        with_(lower_left, upper_right)
        .match(station)
        .where(fn("point.withinBBox", station_point, name("lowerLeft"), name("upperRight")))
        .returning(count(station))
        .build()
    )


def point_within_bbox_antimeridian() -> Statement:
    """Return whether a point lies inside a box that crosses the antimeridian."""
    lower_left = point_map(longitude=179, latitude=55.66).alias("lowerLeft")
    upper_right = point_map(longitude=-179, latitude=55.70).alias("upperRight")
    inside = fn(
        "point.withinBBox",
        point_map(longitude=180, latitude=55.66),
        name("lowerLeft"),
        name("upperRight"),
    )
    return with_(lower_left, upper_right).returning(inside.alias("result")).build()


def within_bbox_with_null() -> Statement:
    """Return whether a null point lies inside a WGS-84 box."""
    inside = fn(
        "point.withinBBox",
        lit(None),
        point_map(longitude=56.7, latitude=12.78),
        point_map(longitude=57.0, latitude=13.0),
    )
    return returning(inside.alias("in")).build()


TRANSCRIPTIONS: dict[str, Callable[[], Statement]] = {
    "functions/spatial#setup_example_graph": setup_example_graph,
    "functions/spatial#point_from_longitude_latitude": point_from_longitude_latitude,
    "functions/spatial#point_from_xy_wgs84": point_from_xy_wgs84,
    "functions/spatial#office_point": office_point,
    "functions/spatial#point_with_height": point_with_height,
    "functions/spatial#point_from_xy": point_from_xy,
    "functions/spatial#point_from_xyz": point_from_xyz,
    "functions/spatial#point_from_null": point_from_null,
    "functions/spatial#cartesian_distance": cartesian_distance,
    "functions/spatial#geographic_distance": geographic_distance,
    "functions/spatial#travel_distance": travel_distance,
    "functions/spatial#distance_with_null": distance_with_null,
    "functions/spatial#point_within_bbox_cartesian": point_within_bbox_cartesian,
    "functions/spatial#train_stations_in_bbox": train_stations_in_bbox,
    "functions/spatial#point_within_bbox_antimeridian": point_within_bbox_antimeridian,
    "functions/spatial#within_bbox_with_null": within_bbox_with_null,
}
