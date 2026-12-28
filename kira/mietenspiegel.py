"""Hamburger Mietenspiegel 2025 tablosu (Erhebungsstichtag 01.04.2025).

Nettokaltmiete ohne Heizung und ohne Betriebskosten, EUR/m², for flats "mit Bad und
Sammelheizung". Values transcribed exactly from the official table
(d-mietenspiegel-tabelle-2025-data.pdf, Behörde für Stadtentwicklung und Wohnen).
"Mittelwert" is the median. Empty cells have no statistically reliable value;
cells marked limited are based on fewer than 30 records.

The official table states: "Jede Verwendung dieser Tabelle mit abweichenden Werten ist
unzulässig" and that it can only be applied correctly together with the explanations in
the brochure "Hamburger Mietenspiegel 2025". This module therefore only looks values up
and never alters them.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

SOURCE = "Hamburger Mietenspiegel 2025 (Stichtag 01.04.2025), Behörde für Stadtentwicklung und Wohnen"

# Baualtersklasse / Bezugsfertigkeit: (column, first day, last day)
BAUALTER = [
    ("C", date(1, 1, 1), date(1918, 12, 31)),
    ("F", date(1919, 1, 1), date(1948, 6, 20)),
    ("H", date(1948, 6, 21), date(1960, 12, 31)),
    ("I", date(1961, 1, 1), date(1967, 12, 31)),
    ("K", date(1968, 1, 1), date(1977, 12, 31)),
    ("L", date(1978, 1, 1), date(1993, 12, 31)),
    ("M", date(1994, 1, 1), date(2010, 12, 31)),
    ("N", date(2011, 1, 1), date(2015, 12, 31)),
    ("O", date(2016, 1, 1), date(2020, 12, 31)),
    ("P", date(2021, 1, 1), date(2024, 12, 31)),
]
BAUALTER_LABEL = {
    "C": "bis 31.12.1918", "F": "1.1.1919 bis 20.6.1948", "H": "21.6.1948 bis 1960",
    "I": "1961 bis 1967", "K": "1968 bis 1977", "L": "1978 bis 1993", "M": "1994 bis 2010",
    "N": "2011 bis 2015", "O": "2016 bis 2020", "P": "2021 bis 2024",
}
COLS = [c for c, _, _ in BAUALTER]

# Wohnfläche classes per Wohnlage: (row number, lower bound incl., upper bound excl., label)
SIZE_CLASSES = {
    "normal": [(1, 0, 41, "bis unter 41 m²"), (2, 41, 66, "41 m² bis unter 66 m²"),
               (3, 66, 91, "66 m² bis unter 91 m²"), (4, 91, float("inf"), "ab 91 m²")],
    "gut": [(5, 0, 41, "bis unter 41 m²"), (6, 41, 66, "41 m² bis unter 66 m²"),
            (7, 66, 91, "66 m² bis unter 91 m²"), (8, 91, 131, "91 m² bis unter 131 m²"),
            (9, 131, float("inf"), "ab 131 m²")],
}

# Row -> 10 cells in column order C F H I K L M N O P. "-" = empty, "*" = fewer than 30 records.
_RAW = {
    1: "13.77 10.81-17.17|10.49 9.57-12.88|9.46 8.52-12.42|9.01 8.01-14.05|10.26 8.28-14.16|"
       "11.55 8.57-14.93|12.23 10.17-16.37|18.50 16.19-19.66|16.64 13.72-18.86|19.78 13.05-25.01",
    2: "11.50 9.65-15.00|9.34 7.95-12.41|8.59 7.70-11.31|7.56 7.25-10.82|9.73 7.33-13.66|"
       "9.33 7.69-12.91|11.35 9.12-13.72|15.26 12.18-18.03|14.77 12.18-18.83|17.41 12.00-21.15",
    3: "11.57 9.16-15.61|9.29 7.81-11.94|8.50 7.80-11.13|6.93 6.44-10.00|6.76 6.25-9.48|"
       "8.59 7.17-12.32|10.69 8.93-13.50|14.86 11.95-17.32|15.28 12.18-18.44|17.61 14.26-21.42",
    4: "10.89 9.49-14.72|11.94 8.46-13.37|11.10 6.87-14.52|8.00 6.92-12.49|7.73 6.40-11.18|"
       "8.95 6.57-11.59|11.92 9.62-14.51|15.17 12.22-18.32|14.31 12.76-18.33|17.18 13.50-20.93",
    5: "13.02 6.60-15.30|12.01 9.44-14.40|13.50 9.48-16.06|12.89 11.06-15.66|13.46 11.48-17.67|"
       "13.74 9.24-16.10|14.19 12.02-17.11*|15.91 14.05-19.91*|19.37 16.77-25.04|-",
    6: "12.93 10.80-16.56|11.41 9.30-14.73|11.04 8.34-14.83|10.48 7.97-14.02|12.43 9.05-16.47|"
       "11.95 9.06-15.45|13.78 10.72-15.76|16.12 13.20-18.69|16.08 13.17-20.30|20.24 15.65-31.65",
    7: "13.62 10.97-17.04|11.74 8.53-16.00|11.42 8.44-14.96|9.48 7.40-13.50|11.39 7.83-15.28|"
       "12.04 8.62-15.92|13.18 10.03-16.29|16.07 13.63-18.44|16.43 13.89-20.25|18.38 13.96-24.70",
    8: "12.54 10.47-16.95|11.50 8.59-14.80|13.36 9.34-15.80|11.73 9.62-14.35|12.51 9.68-15.68|"
       "12.39 9.94-14.84|14.63 11.59-19.00|15.58 12.74-19.09|16.55 14.67-20.00|19.60 15.66-23.25",
    9: "12.92 10.80-16.25|14.23 11.52-16.82|13.02 12.24-17.49*|-|13.04 11.55-16.24*|"
       "14.31 11.04-17.84*|16.00 12.06-19.31|18.19 15.12-21.45|19.14 15.96-24.59|22.34 17.43-25.46*",
}


@dataclass(frozen=True)
class Cell:
    row: int
    col: str
    median: float
    low: float
    high: float
    limited: bool  # fewer than 30 records


def _parse() -> dict[tuple[int, str], Cell | None]:
    table: dict[tuple[int, str], Cell | None] = {}
    for row, raw in _RAW.items():
        cells = raw.split("|")
        assert len(cells) == 10, row
        for col, c in zip(COLS, cells):
            c = c.strip()
            if c == "-":
                table[(row, col)] = None
                continue
            limited = c.endswith("*")
            med, span = c.rstrip("*").split()
            lo, hi = span.split("-")
            table[(row, col)] = Cell(row, col, float(med), float(lo), float(hi), limited)
    return table


TABLE = _parse()


def baualter_column(year: int, month: int = 1) -> str | None:
    """Column for the year of Bezugsfertigkeit; None for 2025+ (not covered)."""
    d = date(year, month, 1) if year >= 1 else date(1, 1, 1)
    for col, start, end in BAUALTER:
        if start <= d <= end:
            return col
    return None


def size_row(flat_m2: float, wohnlage: str) -> tuple[int, str]:
    for row, lo, hi, label in SIZE_CLASSES[wohnlage]:
        if lo <= flat_m2 < hi:
            return row, label
    raise ValueError(f"invalid flat size: {flat_m2}")


def lookup(year: int, flat_m2: float, wohnlage: str, month: int = 1) -> dict:
    """Return the table cell for a flat, with the labels needed to explain it."""
    if wohnlage not in SIZE_CLASSES:
        raise ValueError("wohnlage must be 'normal' or 'gut'")
    col = baualter_column(year, month)
    row, size_label = size_row(flat_m2, wohnlage)
    cell = TABLE.get((row, col)) if col else None
    return {
        "col": col, "row": row, "cell": cell,
        "baualter_label": BAUALTER_LABEL.get(col, "2025 und später (nicht im Mietenspiegel)"),
        "size_label": size_label, "wohnlage": wohnlage,
    }
