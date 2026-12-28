"""Coarse category groups, so Overture's taxonomy and OSM tags can be compared.

The two vocabularies never line up one-to-one (Overture 'burger_restaurant' vs OSM
'amenity=restaurant'), so both sides are reduced to a handful of groups and a
matched pair counts as consistent when both land in the same group.
"""
from __future__ import annotations

import pandas as pd

GROUPS = ["restaurant", "cafe", "food_shop", "other_shop", "service", "unknown"]

GROUP_TR = {
    "restaurant": "Restoran",
    "cafe": "Kafe",
    "food_shop": "Gıda dükkânı (fırın, market…)",
    "other_shop": "Diğer dükkân",
    "service": "Hizmet (kuaför, güzellik, tamir…)",
    "unknown": "Kategori yok",
}

_OV_CAFE = {"cafe", "coffee_shop", "tea_room", "cafe_and_coffee_shop"}
_OV_FOOD_SHOP = {"bakery", "delicatessen", "candy_store", "dessert_shop", "ice_cream_shop",
                 "donut_shop", "chocolatier", "kiosk", "convenience_store", "grocery_store",
                 "supermarket", "liquor_store", "wine_store", "beverage_store", "butcher_shop",
                 "organic_grocery_store", "health_food_store", "specialty_food_store", "tea_store",
                 "coffee_roastery", "farmers_market", "fruits_and_vegetables_store"}
_OV_RESTAURANT_LEAVES = {"bistro", "fast_food_restaurant", "diner", "gastropub", "tapas_bar",
                         "sandwich_shop", "food_truck_stand"}

# OSM shop=* values that are services rather than retail. OSM files these under
# shop=*, Overture under services / lifestyle / health, so they form their own group.
_OSM_SERVICE = {"hairdresser", "beauty", "tattoo", "massage", "car_repair", "travel_agency",
                "funeral_directors", "copyshop", "laundry", "dry_cleaning", "tailor", "piercing",
                "nails", "cosmetics_service", "locksmith", "shoe_repair", "repair", "hearing_aids",
                "photo_studio", "rental", "estate_agent", "insurance", "money_lender", "pawnbroker",
                "bookmaker", "lottery", "storage_rental", "e-cigarette_service", "tanning"}

# OSM shop=* values that sell food or drink
_OSM_FOOD = {"bakery", "pastry", "deli", "butcher", "greengrocer", "confectionery", "chocolate",
             "supermarket", "convenience", "kiosk", "alcohol", "wine", "beverages", "coffee", "tea",
             "cheese", "seafood", "spices", "health_food", "organic", "farm", "ice_cream", "frozen_food",
             "food", "dairy", "nuts", "pasta", "water"}


def overture_group(path, top) -> str:
    if not isinstance(path, str) or not path.strip():
        return "unknown"
    parts = [p.strip() for p in path.split(">")]
    leaf = parts[-1]
    if leaf in _OV_CAFE:
        return "cafe"
    if leaf in _OV_FOOD_SHOP or "food_and_beverage_store" in parts:
        return "food_shop"
    if top == "food_and_drink":
        if ((len(parts) > 1 and parts[1] == "restaurant") or leaf in _OV_RESTAURANT_LEAVES
                or leaf.endswith("_restaurant")):
            return "restaurant"
        return "service"  # bars, pubs, other venues: not retail, not in the OSM query
    if top == "shopping":
        return "other_shop"
    return "service"


def osm_group(tag) -> str:
    if not isinstance(tag, str) or "=" not in tag:
        return "unknown"
    key, value = tag.split("=", 1)
    if key == "amenity":
        return {"restaurant": "restaurant", "cafe": "cafe"}.get(value, "service")
    if key == "shop":
        if value in _OSM_SERVICE:
            return "service"
        return "food_shop" if value in _OSM_FOOD else "other_shop"
    return "unknown"


def add_groups(table: pd.DataFrame) -> pd.DataFrame:
    """Add cat_group_ov, cat_group_osm and, for matched pairs, category_match."""
    t = table.copy()
    t["cat_group_ov"] = [overture_group(p, top) if pd.notna(i) else None
                         for p, top, i in zip(t["ov_category_path"], t["ov_category_top"], t["overture_id"])]
    t["cat_group_osm"] = [osm_group(tag) if pd.notna(i) else None for tag, i in zip(t["osm_tag"], t["osm_id"])]
    matched = t["status"] == "matched"
    known = matched & (t["cat_group_ov"] != "unknown") & (t["cat_group_osm"] != "unknown")
    t["category_match"] = pd.Series(pd.NA, index=t.index, dtype="boolean")
    t.loc[known, "category_match"] = t.loc[known, "cat_group_ov"] == t.loc[known, "cat_group_osm"]
    return t
