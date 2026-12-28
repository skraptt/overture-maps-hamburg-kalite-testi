"""Build the combined comparison table and summary statistics."""
from __future__ import annotations

import pandas as pd

from .category import GROUP_TR, add_groups

CONF_BINS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0000001]
CONF_LABELS = ["0.0-0.2", "0.2-0.4", "0.4-0.6", "0.6-0.8", "0.8-1.0"]


def combine(ov: pd.DataFrame, osm: pd.DataFrame, pairs: pd.DataFrame) -> pd.DataFrame:
    """One row per matched pair, per unmatched Overture record and per unmatched OSM record."""
    o = ov.add_prefix("ov_").rename(columns={"ov_overture_id": "overture_id"})
    s = osm.add_prefix("osm_").rename(columns={"osm_osm_id": "osm_id", "osm_osm_tag": "osm_tag"})

    m = (pairs.merge(o, left_on="ov_idx", right_index=True)
              .merge(s, left_on="osm_idx", right_index=True))
    m["status"] = "matched"
    ov_only = o.loc[~o.index.isin(pairs["ov_idx"])].assign(status="overture_only")
    osm_only = s.loc[~s.index.isin(pairs["osm_idx"])].assign(status="osm_only")

    out = pd.concat([m, ov_only, osm_only], ignore_index=True)
    out = out.drop(columns=["ov_idx", "osm_idx"], errors="ignore")
    out["ov_confidence_bin"] = pd.cut(out["ov_confidence"], CONF_BINS, labels=CONF_LABELS, right=False)
    out = add_groups(out)
    first = ["status", "overture_id", "ov_name", "osm_id", "osm_name", "distance_m", "name_score",
             "ov_comparable", "ov_category", "osm_tag", "cat_group_ov", "cat_group_osm", "category_match",
             "ov_confidence", "ov_confidence_bin", "ov_operating_status"]
    return out[first + [c for c in out.columns if c not in first]]


def _pct(a: int, b: int) -> float:
    return round(100.0 * a / b, 1) if b else float("nan")


def summarize(table: pd.DataFrame, meta: dict) -> pd.DataFrame:
    rows = []

    def add(section, metric, value):
        rows.append({"section": section, "metric": metric, "value": value})

    for k, v in meta.items():
        add("run", k, v)

    ov = table[table["overture_id"].notna()]
    osm = table[table["osm_id"].notna()]
    matched = table[table["status"] == "matched"]
    ov_cmp = ov[ov["ov_comparable"] == True]  # noqa: E712
    osm_named = osm[osm["osm_name"].notna() & (osm["osm_name"].astype(str).str.strip() != "")]

    add("counts", "overture_records_total", len(ov))
    add("counts", "overture_records_comparable_categories", len(ov_cmp))
    add("counts", "osm_records_total", len(osm))
    add("counts", "osm_records_with_name", len(osm_named))
    add("counts", "matched_pairs", len(matched))
    add("counts", "overture_only_total", int((ov["status"] == "overture_only").sum()))
    add("counts", "overture_only_comparable_categories", int((ov_cmp["status"] == "overture_only").sum()))
    add("counts", "osm_only_total", int((osm["status"] == "osm_only").sum()))
    add("counts", "osm_only_with_name", int((osm_named["status"] == "osm_only").sum()))

    add("match_rate_pct", "osm_found_in_overture (matched / OSM with name)", _pct(len(matched), len(osm_named)))
    add("match_rate_pct", "osm_found_in_overture (matched / all OSM)", _pct(len(matched), len(osm)))
    add("match_rate_pct", "overture_comparable_found_in_osm",
        _pct(int((ov_cmp["status"] == "matched").sum()), len(ov_cmp)))
    add("match_rate_pct", "overture_all_found_in_osm", _pct(len(matched), len(ov)))
    if len(matched):
        add("match_quality", "median_distance_m", round(float(matched["distance_m"].median()), 1))
        add("match_quality", "median_name_score", round(float(matched["name_score"].median()), 1))

    def dist(section, series):
        vc = series.value_counts(dropna=False, sort=False)
        for k, v in vc.items():
            add(section, "NULL" if pd.isna(k) else str(k), int(v))

    dist("confidence_all_overture", ov["ov_confidence_bin"])
    for st in ("matched", "overture_only"):
        sub = ov_cmp[ov_cmp["status"] == st]
        dist(f"confidence_comparable_{st}", sub["ov_confidence_bin"])
        add(f"confidence_comparable_{st}", "mean", round(float(sub["ov_confidence"].mean()), 3) if len(sub) else None)
    add("confidence_all_overture", "mean", round(float(ov["ov_confidence"].mean()), 3))
    add("confidence_all_overture", "median", round(float(ov["ov_confidence"].median()), 3))

    # Category consistency of matched pairs (coarse groups, see ovq/category.py)
    known = matched[matched["category_match"].notna()]
    bad = known[known["category_match"] == False]  # noqa: E712
    add("category_check", "matched_pairs_with_both_categories", len(known))
    add("category_check", "consistent", int((known["category_match"] == True).sum()))  # noqa: E712
    add("category_check", "inconsistent", len(bad))
    add("category_check", "inconsistent_pct", _pct(len(bad), len(known)))
    grp = (bad.groupby(["cat_group_ov", "cat_group_osm"]).size().sort_values(ascending=False))
    for (g_ov, g_osm), n in grp.items():
        add("category_mismatch_groups", f"{GROUP_TR[g_ov]} → {GROUP_TR[g_osm]}", int(n))
    top = (bad.groupby(["ov_category", "osm_tag"]).size().sort_values(ascending=False).head(15))
    for (c_ov, c_osm), n in top.items():
        add("category_mismatch_top", f"{c_ov} → {c_osm}", int(n))

    dist("operating_status_all_overture", ov["ov_operating_status"])
    for st in ("matched", "overture_only"):
        dist(f"operating_status_comparable_{st}", ov_cmp[ov_cmp["status"] == st]["ov_operating_status"])
    return pd.DataFrame(rows)


def print_summary(summary: pd.DataFrame) -> None:
    for section, grp in summary.groupby("section", sort=False):
        print(f"\n[{section}]")
        for _, r in grp.iterrows():
            print(f"  {r['metric']:<52} {r['value']}")
