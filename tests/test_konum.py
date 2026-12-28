from kira import konum


def test_context_from_fake_overpass(monkeypatch):
    lat, lon = 53.5530, 9.9300
    fake = {"elements": [
        {"type": "node", "id": 1, "lat": 53.5520, "lon": 9.9300,
         "tags": {"railway": "station", "station": "subway", "name": "Teststation"}},
        {"type": "node", "id": 2, "lat": 53.5532, "lon": 9.9300, "tags": {"shop": "supermarket", "name": "Markt"}},
        {"type": "node", "id": 3, "lat": 53.5531, "lon": 9.9301, "tags": {"amenity": "cafe", "name": "Kafe"}},
        {"type": "node", "id": 4, "lat": 53.5600, "lon": 9.9300, "tags": {"amenity": "cafe"}},   # ~780 m
        {"type": "way", "id": 5, "center": {"lat": 53.5540, "lon": 9.9300},
         "tags": {"leisure": "park", "name": "Park"}},
    ]}
    monkeypatch.setattr(konum.osm, "run_query", lambda q, **kw: fake)
    c = konum.context(lat, lon)
    assert c["stations"][0][1:] == ("Teststation", "U-Bahn")
    assert 100 < c["stations"][0][0] < 125
    assert c["nearest_supermarket"][1] == "Markt"
    assert c["cafes_restaurants_500m"] == 1
    assert c["nearest_park"][1] == "Park"
    assert 3.5 < c["center_km"] < 4.5
