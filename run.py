#!/usr/bin/env python3
"""Compare Overture Maps places with OpenStreetMap for Hamburg-Ottensen.

Usage:
    python run.py                      # latest Overture release + live Overpass query
    python run.py --release 2026-11-18.0
    python run.py --osm-cache          # reuse data/osm_overpass.json from a previous run
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from ovq import OTTENSEN_BBOX, match, osm, overture, report
from ovq.mapview import build_map

ROOT = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bbox", type=float, nargs=4, metavar=("W", "S", "E", "N"), default=OTTENSEN_BBOX)
    ap.add_argument("--release", help="Overture release, e.g. 2026-11-18.0 (default: latest)")
    ap.add_argument("--max-dist", type=float, default=50.0, help="max match distance in metres (default 50)")
    ap.add_argument("--min-score", type=float, default=80.0, help="min name similarity 0-100 (default 80)")
    ap.add_argument("--overpass-url", default=osm.DEFAULT_OVERPASS_URL)
    ap.add_argument("--osm-cache", action="store_true", help="reuse the cached Overpass response")
    ap.add_argument("--out", type=Path, default=ROOT / "output")
    args = ap.parse_args()
    bbox = tuple(args.bbox)
    args.out.mkdir(parents=True, exist_ok=True)

    print(f"bbox (W,S,E,N): {bbox}")
    release = args.release or overture.latest_release()
    print(f"Overture release: {release} – querying S3 ...")
    ov, release = overture.fetch_places(bbox, release=release)
    ov["comparable"] = overture.is_comparable(ov)
    print(f"  {len(ov)} Overture places ({int(ov['comparable'].sum())} shop/restaurant/cafe)")

    cache = ROOT / "data" / "osm_overpass.json"
    print("OSM: querying Overpass ..." if not (args.osm_cache and cache.exists()) else f"OSM: using {cache}")
    osm_df = osm.fetch_places(bbox, url=args.overpass_url, cache=cache, use_cache=args.osm_cache)
    osm_fetched = datetime.fromtimestamp(cache.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    print(f"  {len(osm_df)} OSM shops/restaurants/cafes")

    pairs = match.match(ov, osm_df, max_dist_m=args.max_dist, min_score=args.min_score)
    table = report.combine(ov, osm_df, pairs)
    meta = {
        "area": "Hamburg-Ottensen",
        "bbox_wsen": ",".join(f"{x:.4f}" for x in bbox),
        "overture_release": release,
        "osm_fetched_at": osm_fetched,
        "max_distance_m": args.max_dist,
        "min_name_score": args.min_score,
    }
    summary = report.summarize(table, meta)

    csv_path = args.out / "places_comparison.csv"
    sum_path = args.out / "summary.csv"
    map_path = args.out / "map.html"
    table.to_csv(csv_path, index=False)
    summary.to_csv(sum_path, index=False)
    build_map(table, summary, bbox, map_path, title=f"Overture vs OSM – Hamburg-Ottensen")

    report.print_summary(summary)
    print(f"\nWrote {csv_path}\n      {sum_path}\n      {map_path}")


if __name__ == "__main__":
    main()
