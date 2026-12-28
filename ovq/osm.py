"""Fetch shops, restaurants and cafes from OpenStreetMap via the Overpass API."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import pandas as pd
import requests

DEFAULT_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# Tried in order when the default server is overloaded or broken
FALLBACK_OVERPASS_URLS = [
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]
RETRY_STATUS = {429, 502, 503, 504}
HEADERS = {"User-Agent": "overture-osm-places-quality/0.1 (research script)"}


def build_query(bbox: tuple[float, float, float, float], timeout: int = 120) -> str:
    west, south, east, north = bbox
    b = f"{south},{west},{north},{east}"  # Overpass order: S,W,N,E
    return f"""[out:json][timeout:{timeout}];
(
  nwr["shop"]({b});
  nwr["amenity"~"^(restaurant|cafe)$"]({b});
);
out center tags;"""


def _fetch_once(query: str, url: str, timeout: int) -> dict:
    r = requests.post(url, data={"data": query}, headers=HEADERS, timeout=timeout)
    if r.status_code in RETRY_STATUS:
        raise _Retryable(f"HTTP {r.status_code}")
    r.raise_for_status()
    try:
        return r.json()
    except ValueError:
        # Overpass reports server-side errors as an HTML page with HTTP 200
        msg = re.sub(r"<[^>]+>", " ", r.text)
        msg = re.sub(r"\s+", " ", msg).strip()
        raise _Retryable(f"no JSON: {msg[-200:]}") from None


class _Retryable(Exception):
    pass


def fetch_raw(bbox, url: str = DEFAULT_OVERPASS_URL, timeout: int = 180,
              attempts: int = 3, fallback: bool = True) -> dict:
    """Shops/restaurants/cafes in bbox (see build_query)."""
    return run_query(build_query(bbox), url=url, timeout=timeout, attempts=attempts, fallback=fallback)


def run_query(query: str, url: str = DEFAULT_OVERPASS_URL, timeout: int = 180,
              attempts: int = 3, fallback: bool = True) -> dict:
    """Run any Overpass QL query; retry overload errors with backoff, then try mirror servers."""
    urls = [url] + ([u for u in FALLBACK_OVERPASS_URLS if u != url] if fallback else [])
    errors = []
    for u in urls:
        for i in range(attempts):
            try:
                return _fetch_once(query, u, timeout)
            except (_Retryable, requests.ConnectionError, requests.Timeout) as e:
                errors.append(f"{u} (try {i + 1}): {e}")
                print(f"  Overpass {u} failed ({e})", end="")
                if i + 1 < attempts:
                    wait = 10 * (i + 1)
                    print(f" – retrying in {wait}s")
                    time.sleep(wait)
                else:
                    print(" – giving up on this server")
    raise RuntimeError("All Overpass servers failed:\n  " + "\n  ".join(errors))


def elements_to_df(raw: dict, bbox=None) -> pd.DataFrame:
    rows = []
    for el in raw.get("elements", []):
        tags = el.get("tags", {})
        if el["type"] == "node":
            lon, lat = el.get("lon"), el.get("lat")
        else:  # way / relation -> 'out center'
            c = el.get("center") or {}
            lon, lat = c.get("lon"), c.get("lat")
        if lon is None or lat is None:
            continue
        if "shop" in tags:
            kind, value = "shop", tags["shop"]
        else:
            kind, value = "amenity", tags.get("amenity")
        rows.append({
            "osm_id": f"{el['type']}/{el['id']}",
            "name": tags.get("name"),
            "osm_tag": f"{kind}={value}",
            "lon": lon,
            "lat": lat,
            "opening_hours": tags.get("opening_hours"),
            "website": tags.get("website") or tags.get("contact:website"),
            "brand": tags.get("brand"),
        })
    df = pd.DataFrame(rows, columns=["osm_id", "name", "osm_tag", "lon", "lat",
                                     "opening_hours", "website", "brand"])
    if bbox is not None and len(df):  # 'center' of large ways may lie just outside
        w, s, e, n = bbox
        df = df[df.lon.between(w, e) & df.lat.between(s, n)]
    return df.drop_duplicates("osm_id").reset_index(drop=True)


def fetch_places(bbox, url: str = DEFAULT_OVERPASS_URL, cache: Path | None = None,
                 use_cache: bool = False) -> pd.DataFrame:
    if use_cache and cache and cache.exists():
        raw = json.loads(cache.read_text())
    else:
        raw = fetch_raw(bbox, url=url)
        if cache:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(raw))
    return elements_to_df(raw, bbox)
