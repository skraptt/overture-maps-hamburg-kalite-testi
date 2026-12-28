import pandas as pd

from ovq.category import add_groups, osm_group, overture_group


def test_overture_groups():
    assert overture_group("food_and_drink > restaurant > burger_restaurant", "food_and_drink") == "restaurant"
    assert overture_group("food_and_drink > casual_eatery > cafe", "food_and_drink") == "cafe"
    assert overture_group("food_and_drink > casual_eatery > bakery", "food_and_drink") == "food_shop"
    assert overture_group("shopping > food_and_beverage_store", "shopping") == "food_shop"
    assert overture_group("shopping > fashion_and_apparel_store > clothing_store", "shopping") == "other_shop"
    assert overture_group("health_care > dentist", "health_care") == "service"
    assert overture_group("lifestyle_services > beauty_and_spa > hair_salon", "lifestyle_services") == "service"
    assert overture_group("shopping > kiosk", "shopping") == "food_shop"
    assert overture_group("shopping > convenience_store", "shopping") == "food_shop"
    assert overture_group(None, None) == "unknown"


def test_osm_groups():
    assert osm_group("amenity=cafe") == "cafe"
    assert osm_group("amenity=restaurant") == "restaurant"
    assert osm_group("shop=bakery") == "food_shop"
    assert osm_group("shop=clothes") == "other_shop"
    assert osm_group("shop=hairdresser") == "service"
    assert osm_group("shop=kiosk") == "food_shop"


def test_add_groups_flags_mismatch():
    t = pd.DataFrame({
        "status": ["matched", "matched", "osm_only"],
        "overture_id": ["a", "b", None],
        "osm_id": ["n/1", "n/2", "n/3"],
        "ov_category_path": ["food_and_drink > restaurant > burger_restaurant",
                             "food_and_drink > casual_eatery > cafe", None],
        "ov_category_top": ["food_and_drink", "food_and_drink", None],
        "osm_tag": ["amenity=cafe", "amenity=cafe", "shop=clothes"],
    })
    out = add_groups(t)
    assert list(out["category_match"][:2]) == [False, True]
    assert pd.isna(out["category_match"][2])
