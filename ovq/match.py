"""Match Overture and OSM points by name similarity and distance."""
from __future__ import annotations

import re
import unicodedata

import numpy as np
import pandas as pd
from rapidfuzz import fuzz

EARTH_RADIUS_M = 6_371_008.8

_LEGAL = r"\b(gmbh|mbh|ug|kg|ohg|ag|ek|e\s?k|e\s?v|co|inh|haftungsbeschrankt)\b"
_TRANSLIT = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def normalize_name(name) -> str:
    if name is None or (isinstance(name, float) and np.isnan(name)):
        return ""
    s = str(name).lower().translate(_TRANSLIT).replace("&", " und ")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(_LEGAL, " ", s)
    return re.sub(r"\s+", " ", s).strip()


def name_score(a: str, b: str) -> float:
    """0-100. token_set_ratio tolerates extra words ('Café Elbe' vs 'Elbe Café Ottensen')."""
    if not a or not b:
        return 0.0
    return float(fuzz.token_set_ratio(a, b))


def haversine_matrix(lat1, lon1, lat2, lon2) -> np.ndarray:
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    dlat = lat2[None, :] - lat1[:, None]
    dlon = lon2[None, :] - lon1[:, None]
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1)[:, None] * np.cos(lat2)[None, :] * np.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


def match(ov: pd.DataFrame, osm: pd.DataFrame, max_dist_m: float = 50.0,
          min_score: float = 80.0) -> pd.DataFrame:
    """Greedy one-to-one matching.

    Candidate pairs: distance <= max_dist_m and name score >= min_score. Pairs are
    taken in order of (score desc, distance asc); each record is used once.
    Returns columns: ov_idx, osm_idx, distance_m, name_score.
    """
    cols = ["ov_idx", "osm_idx", "distance_m", "name_score"]
    if ov.empty or osm.empty:
        return pd.DataFrame(columns=cols)

    ov_norm = ov["name"].map(normalize_name).to_numpy()
    osm_norm = osm["name"].map(normalize_name).to_numpy()

    cands = []
    chunk = 2000
    for start in range(0, len(ov), chunk):
        part = ov.iloc[start:start + chunk]
        d = haversine_matrix(part["lat"].to_numpy(), part["lon"].to_numpy(),
                             osm["lat"].to_numpy(), osm["lon"].to_numpy())
        ii, jj = np.nonzero(d <= max_dist_m)
        for i, j in zip(ii, jj):
            gi = start + i
            sc = name_score(ov_norm[gi], osm_norm[j])
            if sc >= min_score:
                cands.append((gi, j, float(d[i, j]), sc))

    cands.sort(key=lambda t: (-t[3], t[2]))
    used_ov, used_osm, out = set(), set(), []
    for gi, j, dist, sc in cands:
        if gi in used_ov or j in used_osm:
            continue
        used_ov.add(gi)
        used_osm.add(j)
        out.append((ov.index[gi], osm.index[j], round(dist, 1), sc))
    return pd.DataFrame(out, columns=cols)
