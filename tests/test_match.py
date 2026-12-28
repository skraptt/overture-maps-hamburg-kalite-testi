import pandas as pd

from ovq.match import match, normalize_name


def test_normalize():
    assert normalize_name("Café Müller & Söhne GmbH") == "cafe mueller und soehne"
    assert normalize_name(None) == ""


def test_match_distance_and_name():
    ov = pd.DataFrame({
        "name": ["Café Elbe", "Bäckerei Schmidt", "Far Away Shop", None],
        "lat": [53.5500, 53.5510, 53.5600, 53.5520],
        "lon": [9.9200, 9.9210, 9.9300, 9.9220],
    })
    osm = pd.DataFrame({
        "name": ["Cafe Elbe", "Baeckerei Schmidt", "Far Away Shop", "Kiosk"],
        # ~22 m, ~30 m, ~1.1 km, unrelated
        "lat": [53.5502, 53.55127, 53.5700, 53.5520],
        "lon": [9.9200, 9.9210, 9.9300, 9.9220],
    })
    pairs = match(ov, osm, max_dist_m=50, min_score=80)
    got = set(zip(pairs.ov_idx, pairs.osm_idx))
    assert got == {(0, 0), (1, 1)}
    assert (pairs.distance_m <= 50).all()


def test_one_to_one():
    ov = pd.DataFrame({"name": ["Rewe", "Rewe"], "lat": [53.55, 53.5501], "lon": [9.92, 9.92]})
    osm = pd.DataFrame({"name": ["REWE"], "lat": [53.55], "lon": [9.92]})
    pairs = match(ov, osm)
    assert len(pairs) == 1 and pairs.ov_idx.iloc[0] == 0
