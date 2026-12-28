"""WG room estimate from the Mietenspiegel cell of the whole flat.

Room share = own room + an equal share of the common area (kitchen, bath, hall,
living room). Common area = flat size - all bedrooms. Kaltmiete of the room =
share × EUR/m² of the flat's Mietenspiegel cell (median, and the table's range).
"""
from __future__ import annotations

from dataclasses import dataclass

from . import mietenspiegel as ms

# Reference: market average for a WG room in Hamburg (warm rent, all-in)
MARKET_REFERENCE = {
    "eur": 620,
    "label": "WG-Gesucht, Hamburg ortalaması, 2025/26 kış dönemi (sıcak kira)",
    "url": "https://www.wg-gesucht.de/presse/studentische-wohnkosten/wintersemester-2025-2026",
}


@dataclass
class Inputs:
    flat_m2: float
    room_m2: float
    persons: int               # everyone living in the WG, incl. the new person
    year: int                  # year the building was completed (Bezugsfertigkeit)
    wohnlage: str              # "normal", "gut" or "unknown"
    bedrooms_m2: float | None = None   # all bedrooms together; default: room_m2 × persons
    nebenkosten_eur: float | None = None  # monthly Betriebskosten + heating for the whole flat
    month: int = 1


def validate(i: Inputs) -> list[str]:
    errs = []
    if i.flat_m2 <= 0 or i.room_m2 <= 0:
        errs.append("Daire ve oda büyüklüğü 0'dan büyük olmalı.")
    if i.room_m2 >= i.flat_m2:
        errs.append("Oda, dairenin tamamından küçük olmalı.")
    if i.persons < 2:
        errs.append("WG için en az 2 kişi olmalı.")
    if i.bedrooms_m2 is not None and not (i.room_m2 <= i.bedrooms_m2 < i.flat_m2):
        errs.append("Yatak odalarının toplamı, odadan büyük ve daireden küçük olmalı.")
    if i.wohnlage not in ("normal", "gut", "unknown"):
        errs.append("Konum sınıfı 'normal', 'gut' ya da 'unknown' olmalı.")
    return errs


def room_share_m2(i: Inputs) -> tuple[float, float, bool]:
    """(share in m², common area in m², bedrooms value was assumed)"""
    assumed = i.bedrooms_m2 is None
    bedrooms = i.bedrooms_m2 if not assumed else min(i.room_m2 * i.persons, 0.85 * i.flat_m2)
    common = max(i.flat_m2 - bedrooms, 0.0)
    return i.room_m2 + common / i.persons, common, assumed


def estimate(i: Inputs) -> dict:
    errs = validate(i)
    if errs:
        raise ValueError(" ".join(errs))
    share, common, assumed = room_share_m2(i)
    lagen = ["normal", "gut"] if i.wohnlage == "unknown" else [i.wohnlage]
    results = []
    for lage in lagen:
        lk = ms.lookup(i.year, i.flat_m2, lage, i.month)
        cell = lk["cell"]
        res = {"wohnlage": lage, "lookup": lk, "cell": cell}
        if cell:
            res["kalt"] = {k: share * getattr(cell, k) for k in ("low", "median", "high")}
            res["flat_kalt_median"] = i.flat_m2 * cell.median
        results.append(res)
    nk_room = None
    if i.nebenkosten_eur is not None:
        nk_room = i.nebenkosten_eur * share / i.flat_m2
    return {"inputs": i, "share_m2": share, "common_m2": common, "bedrooms_assumed": assumed,
            "results": results, "nebenkosten_room": nk_room, "market": MARKET_REFERENCE,
            "source": ms.SOURCE}
