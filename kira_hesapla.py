#!/usr/bin/env python3
"""WG odası için tavsiye kira (Hamburg) – resmi Mietenspiegel 2025'e dayalı.

Örnek:
    python kira_hesapla.py                       # soruları tek tek sorar
    python kira_hesapla.py --adres "Bahrenfelder Straße 100, Hamburg" --daire 75 --oda 14 \\
        --kisi 3 --yil 1905 --konum normal --nebenkosten 250
"""
from __future__ import annotations

import argparse

from kira import hesap, konum


BAUALTER_TR = {
    "C": "1918 ve öncesi", "F": "1919 – Haziran 1948", "H": "Haziran 1948 – 1960", "I": "1961–1967",
    "K": "1968–1977", "L": "1978–1993", "M": "1994–2010", "N": "2011–2015", "O": "2016–2020",
    "P": "2021–2024", None: "2025 ve sonrası",
}
SIZE_TR = {1: "41 m²'den küçük", 2: "41–66 m²", 3: "66–91 m²", 4: "91 m² ve üstü",
           5: "41 m²'den küçük", 6: "41–66 m²", 7: "66–91 m²", 8: "91–131 m²", 9: "131 m² ve üstü"}


def _num(x: float, d: int = 0) -> str:
    s = f"{x:,.{d}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def ask(prompt: str, cast=str, optional: bool = False, choices=None):
    while True:
        v = input(f"{prompt}{' (boş bırakılabilir)' if optional else ''}: ").strip()
        if not v and optional:
            return None
        try:
            v = cast(v.replace(",", ".")) if cast is not str else v
        except ValueError:
            print("  Sayı girin, örneğin 14 ya da 14,5.")
            continue
        if choices and v not in choices:
            print(f"  Şunlardan biri: {', '.join(choices)}")
            continue
        if v == "" and not optional:
            continue
        return v


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adres", help="Dairenin adresi (konum bilgisi için, isteğe bağlı)")
    ap.add_argument("--daire", type=float, help="Dairenin toplam büyüklüğü, m²")
    ap.add_argument("--oda", type=float, help="Kiralanacak odanın büyüklüğü, m²")
    ap.add_argument("--kisi", type=int, help="WG'de yaşayacak toplam kişi (yeni kişi dahil)")
    ap.add_argument("--yil", type=int, help="Binanın yapım yılı")
    ap.add_argument("--konum", choices=["normal", "gut", "bilmiyorum"],
                    help="Mietenspiegel konum sınıfı (Wohnlage)")
    ap.add_argument("--yatak-odalari", type=float, help="Tüm yatak odalarının toplamı, m² (isteğe bağlı)")
    ap.add_argument("--nebenkosten", type=float,
                    help="Dairenin aylık yan giderleri (Betriebskosten + ısınma), € (isteğe bağlı)")
    ap.add_argument("--konumsuz", action="store_true", help="Adres/konum bilgisini atla")
    a = ap.parse_args()

    print("\nWG odası kira tahmini – Hamburg (Mietenspiegel 2025)\n")
    adres = a.adres if a.adres is not None or a.konumsuz else ask("Adres (sokak, numara)", optional=True)
    daire = a.daire or ask("Dairenin toplam büyüklüğü (m²)", float)
    oda = a.oda or ask("Kiralanacak oda (m²)", float)
    kisi = a.kisi or ask("WG'de toplam kaç kişi yaşayacak (yeni kişi dahil)", int)
    yil = a.yil or ask("Bina hangi yıl yapıldı", int)
    lage = a.konum or ask("Konum sınıfı: normal / gut / bilmiyorum", choices=["normal", "gut", "bilmiyorum"])
    yatak = a.yatak_odalari if a.yatak_odalari is not None else (
        None if (a.daire and a.oda) else ask("Tüm yatak odalarının toplamı (m²)", float, optional=True))
    nk = a.nebenkosten if a.nebenkosten is not None else (
        None if (a.daire and a.oda) else ask("Dairenin aylık yan giderleri, ısınma dahil (€)", float, optional=True))

    inp = hesap.Inputs(flat_m2=daire, room_m2=oda, persons=kisi, year=yil,
                       wohnlage="unknown" if lage == "bilmiyorum" else lage,
                       bedrooms_m2=yatak, nebenkosten_eur=nk)
    try:
        r = hesap.estimate(inp)
    except ValueError as e:
        print(f"\nHata: {e}")
        return

    line = "─" * 60
    print(f"\n{line}")
    print(f"Odanın payı: {_num(r['share_m2'], 1)} m²  "
          f"(oda {_num(oda, 1)} m² + ortak alanın 1/{kisi}'i: {_num(r['common_m2'] / kisi, 1)} m²)")
    if r["bedrooms_assumed"]:
        print("  Not: Diğer odaların da aynı büyüklükte olduğu varsayıldı (--yatak-odalari ile düzeltin).")

    for res in r["results"]:
        lk, cell = res["lookup"], res["cell"]
        lage_tr = "Normal konum" if res["wohnlage"] == "normal" else "İyi konum"
        print(f"\n▸ {lage_tr} · yapım yılı {BAUALTER_TR[lk['col']]} · daire {SIZE_TR[lk['row']]}")
        if lk["col"] is None:
            print("  2025 ve sonrası yapılan binalar Mietenspiegel 2025'te yok.")
            continue
        if cell is None:
            print("  Tabloda bu hücre boş: yeterli veri olmadığı için resmi değer yok.")
            continue
        k = res["kalt"]
        print(f"  Soğuk kira (Kaltmiete), oda: ~{_num(k['median'])} €   "
              f"(aralık {_num(k['low'])}–{_num(k['high'])} €)")
        print(f"  Mietenspiegel: {_num(cell.median, 2)} €/m² medyan, aralık "
              f"{_num(cell.low, 2)}–{_num(cell.high, 2)} €/m²"
              + ("  ⚠ 30'dan az kayda dayanıyor" if cell.limited else ""))
        if r["nebenkosten_room"] is not None:
            nkr = r["nebenkosten_room"]
            print(f"  + yan giderler: ~{_num(nkr)} €  →  sıcak kira: ~{_num(k['median'] + nkr)} € "
                  f"(aralık {_num(k['low'] + nkr)}–{_num(k['high'] + nkr)} €)")
    if r["nebenkosten_room"] is None:
        print("\n  Yan giderler girilmedi; yukarıdakiler sadece soğuk kira.")

    m = r["market"]
    print(f"\nKarşılaştırma: {m['label']}: ~{m['eur']} €")
    print("  Mietenspiegel mevcut kiraları yansıtır; yeni ilanlar genelde daha yüksektir.")

    if adres and not a.konumsuz:
        print(f"\n{line}\nKonum: {adres}")
        try:
            g = konum.geocode(adres if "hamburg" in adres.lower() else adres + ", Hamburg")
            if not g:
                print("  Adres bulunamadı.")
            else:
                c = konum.context(g[0], g[1])
                print(f"  Merkeze (Rathaus) uzaklık: {_num(c['center_km'], 1)} km")
                for d, name, kind in c["stations"]:
                    print(f"  {kind}: {name} – {_num(d)} m")
                if c["nearest_supermarket"]:
                    d, name = c["nearest_supermarket"]
                    print(f"  En yakın süpermarket: {name} – {_num(d)} m "
                          f"({c['supermarkets_1km']} tane 1 km içinde)")
                if c["nearest_park"]:
                    d, name = c["nearest_park"]
                    print(f"  En yakın park: {name} – {_num(d)} m")
                print(f"  500 m içinde kafe/restoran: {c['cafes_restaurants_500m']}")
                print("  Bu bilgiler açıklama içindir; fiyata eklenmez.")
        except Exception as e:  # network problems must not hide the estimate
            first = str(e).splitlines()[0] if str(e) else type(e).__name__
            print(f"  Konum bilgisi alınamadı ({first}). Tahmin bundan etkilenmez.")

    print(f"\n{line}")
    print(f"Kaynak: {r['source']}. Tahmindir, hukuki değerlendirme değildir.")
    print("Mobilyalı oda, bina donanımı ve sözleşme koşulları kirayı değiştirebilir.")


if __name__ == "__main__":
    main()
