"""Query Overture Maps places for a bounding box straight from S3 with DuckDB.

Only the row groups whose `bbox` statistics overlap the area are read; the full
release (hundreds of GB) is never downloaded.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

import duckdb
import pandas as pd
import requests

BUCKET = "overturemaps-us-west-2"
REGION = "us-west-2"
LIST_URL = f"https://{BUCKET}.s3.{REGION}.amazonaws.com/"
_RELEASE_RE = re.compile(r"^release/(\d{4}-\d{2}-\d{2}\.\d+)/$")


def latest_release(timeout: float = 30) -> str:
    """Return the newest release name (e.g. '2026-11-18.0') from the public bucket listing."""
    r = requests.get(
        LIST_URL,
        params={"list-type": "2", "prefix": "release/", "delimiter": "/"},
        timeout=timeout,
    )
    r.raise_for_status()
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    root = ET.fromstring(r.content)
    releases = []
    for p in root.findall("s3:CommonPrefixes/s3:Prefix", ns):
        m = _RELEASE_RE.match(p.text or "")
        if m:
            releases.append(m.group(1))
    if not releases:
        raise RuntimeError("No Overture releases found in the S3 listing")
    # 'YYYY-MM-DD.N' sorts correctly once N is compared numerically
    return max(releases, key=lambda s: (s.split(".")[0], int(s.split(".")[1])))


def _load_httpfs(con: duckdb.DuckDBPyConnection) -> None:
    try:
        con.sql("INSTALL httpfs; LOAD httpfs;")
    except duckdb.Error:
        # Fallback for networks where extensions.duckdb.org is unreachable:
        # pip install duckdb-extensions duckdb-extension-httpfs (same version as duckdb)
        from duckdb_extensions import import_extension

        import_extension("httpfs", con=con)
        con.sql("LOAD httpfs;")


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    _load_httpfs(con)
    # Anonymous access; an explicit secret stops DuckDB from picking up unrelated
    # AWS credentials from the environment.
    con.sql(
        f"CREATE OR REPLACE SECRET overture_anon "
        f"(TYPE s3, PROVIDER config, KEY_ID '', SECRET '', REGION '{REGION}')"
    )
    con.sql("SET enable_progress_bar = false")
    return con


QUERY = """
SELECT
    id                                   AS overture_id,
    names.primary                        AS name,
    basic_category,
    taxonomy.primary                     AS category,
    taxonomy.hierarchy[1]                AS category_top,
    array_to_string(taxonomy.hierarchy, ' > ') AS category_path,
    confidence,
    operating_status,
    -- places are points, so bbox.xmin/ymin are the coordinates (no spatial extension needed)
    bbox.xmin                            AS lon,
    bbox.ymin                            AS lat,
    addresses[1].freeform                AS address,
    websites[1]                          AS website,
    array_to_string(list_distinct([s.dataset FOR s IN sources]), ';') AS source_datasets,
    array_to_string(list_distinct([s.license FOR s IN sources]), ';') AS source_licenses
FROM read_parquet(
    's3://{bucket}/release/{release}/theme=places/type=place/*',
    hive_partitioning = true
)
WHERE bbox.xmin BETWEEN ? AND ?
  AND bbox.ymin BETWEEN ? AND ?
"""


def fetch_places(bbox: tuple[float, float, float, float], release: str | None = None,
                 con: duckdb.DuckDBPyConnection | None = None) -> tuple[pd.DataFrame, str]:
    """Return (places DataFrame, release name) for bbox = (west, south, east, north)."""
    release = release or latest_release()
    con = con or connect()
    west, south, east, north = bbox
    sql = QUERY.format(bucket=BUCKET, release=release)
    df = con.execute(sql, [west, east, south, north]).df()
    return df, release


# Overture categories that correspond to the OSM query
# (shop=*, amenity=restaurant, amenity=cafe). Bakeries, delis and candy stores are
# shop=* in OSM; fast food, ice cream, bars are *not* in the OSM query.
COMPARABLE_LEAVES = {"cafe", "coffee_shop", "tea_room", "bistro",
                     "bakery", "delicatessen", "candy_store"}


def is_comparable(df: pd.DataFrame) -> pd.Series:
    path = df["category_path"].fillna("")
    leaf = path.str.split(" > ").str[-1]
    return (
        (df["category_top"] == "shopping")
        | path.str.startswith("food_and_drink > restaurant")
        | leaf.isin(COMPARABLE_LEAVES)
    )
