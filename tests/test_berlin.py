import pytest

from kira import mietspiegel_berlin as b


def test_row_count_and_blocks():
    rows = [r for lage in b.TABLE.values() for blk in lage.values() for r in blk]
    assert len(rows) == 189 and sorted(r[2] for r in rows) == list(range(1, 190))
    for lage in b.TABLE.values():
        assert set(lage) == {a for a, _, _ in b.AGES}


@pytest.mark.parametrize("age,m2,lage,row,lo,med,hi", [
    ("1918", 30, "einfach", 1, 6.53, 9.58, 13.43),
    ("1990O", 120, "einfach", 46, 5.11, 5.60, 6.00),
    ("2015", 200, "einfach", 63, 7.50, 10.38, 15.91),
    ("2024", 80, "einfach", 67, 9.11, 14.11, 19.28),
    ("1918", 75, "mittel", 72, 6.09, 7.90, 11.70),
    ("2024", 55, "mittel", 127, 10.78, 19.92, 24.04),
    ("1918", 75, "gut", 136, 6.25, 8.97, 13.66),
    ("2024", 100, "gut", 189, 10.28, 18.42, 23.49),
])
def test_spot_values_from_pdf(age, m2, lage, row, lo, med, hi):
    c = b.lookup(age, m2, lage)
    assert (c["row"], c["low"], c["median"], c["high"]) == (row, lo, med, hi)


def test_median_inside_range():
    for lage in b.TABLE.values():
        for blk in lage.values():
            for _, _, row, lo, med, hi in blk:
                assert lo <= med <= hi, row
