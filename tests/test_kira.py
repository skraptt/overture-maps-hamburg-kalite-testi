import pytest

from kira import hesap
from kira import mietenspiegel as ms


def test_table_shape():
    assert len(ms.TABLE) == 90
    assert ms.TABLE[(5, "P")] is None and ms.TABLE[(9, "I")] is None
    assert sum(c is None for c in ms.TABLE.values()) == 2


@pytest.mark.parametrize("row,col,median,low,high,limited", [
    (1, "C", 13.77, 10.81, 17.17, False),   # first cell of the PDF
    (1, "P", 19.78, 13.05, 25.01, False),
    (3, "K", 6.76, 6.25, 9.48, False),
    (4, "P", 17.18, 13.50, 20.93, False),
    (5, "M", 14.19, 12.02, 17.11, True),    # 17*
    (5, "N", 15.91, 14.05, 19.91, True),    # 27*
    (6, "P", 20.24, 15.65, 31.65, False),
    (9, "H", 13.02, 12.24, 17.49, True),    # 17*
    (9, "P", 22.34, 17.43, 25.46, True),    # 22*
])
def test_spot_values_from_pdf(row, col, median, low, high, limited):
    c = ms.TABLE[(row, col)]
    assert (c.median, c.low, c.high, c.limited) == (median, low, high, limited)


def test_every_median_inside_its_range():
    for c in ms.TABLE.values():
        if c:
            assert c.low <= c.median <= c.high


def test_baualter_and_size():
    assert ms.baualter_column(1905) == "C"
    assert ms.baualter_column(1948, 6) == "F" and ms.baualter_column(1948, 7) == "H"
    assert ms.baualter_column(2024) == "P" and ms.baualter_column(2025) is None
    assert ms.size_row(40.9, "normal")[0] == 1 and ms.size_row(41, "normal")[0] == 2
    assert ms.size_row(200, "normal")[0] == 4 and ms.size_row(200, "gut")[0] == 9


def test_estimate_room_share():
    i = hesap.Inputs(flat_m2=75, room_m2=14, persons=3, year=1905, wohnlage="normal",
                     bedrooms_m2=42, nebenkosten_eur=225)
    r = hesap.estimate(i)
    # common = 75 - 42 = 33 -> 11 m² each -> share 25 m²
    assert r["share_m2"] == pytest.approx(25)
    res = r["results"][0]
    assert res["cell"].median == 11.57          # normal, 66–91 m², bis 1918
    assert res["kalt"]["median"] == pytest.approx(25 * 11.57)
    assert r["nebenkosten_room"] == pytest.approx(225 * 25 / 75)


def test_unknown_wohnlage_gives_both():
    r = hesap.estimate(hesap.Inputs(60, 12, 2, 1970, "unknown"))
    assert [x["wohnlage"] for x in r["results"]] == ["normal", "gut"]


def test_invalid_inputs():
    with pytest.raises(ValueError):
        hesap.estimate(hesap.Inputs(50, 60, 2, 1970, "normal"))
    with pytest.raises(ValueError):
        hesap.estimate(hesap.Inputs(50, 10, 1, 1970, "normal"))
