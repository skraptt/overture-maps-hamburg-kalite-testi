"""Location context for an address: geocoding (Nominatim) + nearby places (OSM / Overpass).

The context is shown as explanation next to the estimate. It does not change the price:
without observed rents per location there is no measured effect to apply.
"""
from __future__ import annotations

import math

import requests

from ovq import osm

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
RATHAUS = (53.5503, 9.9927)  # Hamburger Rathaus (lat, lon)
RADIUS_M = 1000


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    r = 6_371_008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def geocode(address: str, timeout: float = 30) -> tuple[float, float, str] | None:
    """Address -> (lat, lon, display name) via Nominatim (one request; usage policy: max 1/s)."""
    r = requests.get(NOMINATIM_URL, params={"q": address, "format": "json", "limit": 1,
                                            "countrycodes": "de"},
                     headers=osm.HEADERS, timeout=timeout)
    r.raise_for_status()
    hits = r.json()
    if not hits:
        return None
    h = hits[0]
    return float(h["lat"]), float(h["lon"]), h.get("display_name", address)


def _query(lat: float, lon: float, radius: int = RADIUS_M) -> str:
    a = f"(around:{radius},{lat},{lon})"
    return f"""[out:json][timeout:60];
(
  nwr["railway"~"^(station|halt)$"]{a};
  nwr["station"="subway"]{a};
  nwr["shop"="supermarket"]{a};
  nwr["amenity"~"^(cafe|restaurant)$"]{a};
  nwr["leisure"="park"]{a};
);
out center tags;"""


def _station_kind(tags: dict) -> str:
    if tags.get("station") == "subway" or tags.get("subway") == "yes":
        return "U-Bahn"
    if tags.get("light_rail") == "yes" or "S-Bahn" in tags.get("network", "") or tags.get("station") == "light_rail":
        return "S-Bahn"
    return "Tren / S-Bahn"


def context(lat: float, lon: float, overpass_url: str = osm.DEFAULT_OVERPASS_URL) -> dict:
    raw = osm.run_query(_query(lat, lon), url=overpass_url, timeout=90)
    stations, markets, parks, food = [], [], [], 0
    seen_station_names = set()
    for el in raw.get("elements", []):
        tags = el.get("tags", {})
        if el["type"] == "node":
            plat, plon = el.get("lat"), el.get("lon")
        else:
            c = el.get("center") or {}
            plat, plon = c.get("lat"), c.get("lon")
        if plat is None:
            continue
        d = haversine_m(lat, lon, plat, plon)
        name = tags.get("name", "isimsiz")
        if tags.get("railway") in ("station", "halt") or tags.get("station") == "subway":
            key = (name, _station_kind(tags))
            if key not in seen_station_names:
                seen_station_names.add(key)
                stations.append((d, name, _station_kind(tags)))
        elif tags.get("shop") == "supermarket":
            markets.append((d, name))
        elif tags.get("leisure") == "park":
            parks.append((d, name))
        elif tags.get("amenity") in ("cafe", "restaurant") and d <= 500:
            food += 1
    stations.sort(), markets.sort(), parks.sort()
    return {
        "lat": lat, "lon": lon,
        "center_km": haversine_m(lat, lon, *RATHAUS) / 1000,
        "stations": stations[:3],
        "nearest_supermarket": markets[0] if markets else None,
        "supermarkets_1km": len(markets),
        "nearest_park": parks[0] if parks else None,
        "cafes_restaurants_500m": food,
        "radius_m": RADIUS_M,
    }
