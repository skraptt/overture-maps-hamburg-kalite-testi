"""Single-file HTML map of the comparison (Leaflet via folium), Turkish UI."""
from __future__ import annotations

import html
import math
from decimal import ROUND_HALF_UP, Decimal

import folium
import pandas as pd
from branca.element import Element

from .category import GROUP_TR

# Categorical slots 1-3 of a palette validated for all-pairs (scatter/map) use,
# including colour-vision-deficiency separation. Grey = de-emphasised context.
COLORS = {
    "matched": "#00b894",
    "overture_only": "#257de0",
    "osm_only": "#f47230",
    "context": "#9a9a9a",
}

STATUS_LABEL = {
    "matched": "İki kaynakta da var",
    "overture_only": "Sadece Overture'da",
    "osm_only": "Sadece OSM'de",
}

OPERATING_LABEL = {
    "open": "Açık",
    "permanently_closed": "Kalıcı olarak kapalı",
    "temporarily_closed": "Geçici olarak kapalı",
}

ATTRIBUTION = (
    "Mekânlar: &copy; Overture Maps Foundation (CDLA-Permissive-2.0; kayıt bazında lisanslar CSV'de) | "
    "Dükkân/kafe/restoranlar: &copy; OpenStreetMap contributors (ODbL)"
)

# Common place types, Turkish. Anything else falls back to a readable English label.
TYPE_TR = {
    "restaurant": "Restoran", "cafe": "Kafe", "coffee_shop": "Kahve dükkânı", "tea_room": "Çay evi",
    "bakery": "Fırın", "pastry": "Pastane", "bistro": "Bistro", "bar": "Bar", "pub": "Pub",
    "fast_food": "Fast food", "fast_food_restaurant": "Fast food", "ice_cream": "Dondurmacı",
    "ice_cream_shop": "Dondurmacı", "delicatessen": "Şarküteri", "deli": "Şarküteri",
    "candy_store": "Şekerci", "confectionery": "Şekerci", "supermarket": "Süpermarket",
    "grocery_store": "Market", "convenience": "Bakkal / market", "convenience_store": "Bakkal / market",
    "kiosk": "Büfe", "greengrocer": "Manav", "butcher": "Kasap", "butcher_shop": "Kasap",
    "alcohol": "İçki dükkânı", "wine": "Şarap dükkânı", "beverages": "İçecek dükkânı",
    "clothes": "Giyim", "clothing_store": "Giyim mağazası", "shoes": "Ayakkabı", "shoe_store": "Ayakkabı mağazası",
    "fashion_and_apparel_store": "Moda ve giyim", "boutique": "Butik", "jewelry": "Kuyumcu",
    "jewelry_store": "Kuyumcu", "bag": "Çanta", "second_hand": "İkinci el", "thrift_store": "İkinci el",
    "hairdresser": "Kuaför", "hair_salon": "Kuaför", "beauty": "Güzellik salonu", "beauty_salon": "Güzellik salonu",
    "cosmetics": "Kozmetik", "chemist": "Drogeri", "drugstore": "Drogeri", "optician": "Gözlükçü",
    "eyewear_and_optician": "Gözlükçü", "florist": "Çiçekçi", "flowers_and_gifts_shop": "Çiçek ve hediye",
    "gift": "Hediyelik", "gift_shop": "Hediyelik", "books": "Kitapçı", "bookstore": "Kitapçı",
    "stationery": "Kırtasiye", "toys": "Oyuncak", "toy_store": "Oyuncakçı", "art": "Sanat",
    "furniture": "Mobilya", "furniture_store": "Mobilya mağazası", "interior_decoration": "Dekorasyon",
    "hardware": "Hırdavat", "hardware_store": "Hırdavat", "doityourself": "Yapı market",
    "electronics": "Elektronik", "electronics_store": "Elektronik mağazası", "computer": "Bilgisayar",
    "mobile_phone": "Cep telefonu", "mobile_phone_store": "Cep telefonu mağazası", "bicycle": "Bisikletçi",
    "bicycle_shop": "Bisikletçi", "sports": "Spor malzemeleri", "sporting_goods": "Spor malzemeleri",
    "tattoo": "Dövme stüdyosu", "laundry": "Çamaşırhane", "dry_cleaning": "Kuru temizleme",
    "copyshop": "Fotokopi", "travel_agency": "Seyahat acentesi", "pet": "Evcil hayvan",
    "pet_store": "Pet shop", "music": "Müzik", "photo": "Fotoğraf", "variety_store": "Her şey dükkânı",
    "department_store": "Büyük mağaza", "shopping_center": "Alışveriş merkezi", "mall": "Alışveriş merkezi",
    "vacant": "Boş dükkân", "food_and_beverage_store": "Gıda ve içecek", "kitchen": "Mutfak",
    "organic": "Organik", "health_food_store": "Organik / sağlıklı gıda", "tobacco": "Tütün",
    "tobacco_shop": "Tütün", "pharmacy": "Eczane", "car_repair": "Oto tamir", "bed": "Yatak", "auto_dealer": "Oto galeri", "car_dealer": "Oto galeri",
    "car": "Oto galeri", "real_estate": "Emlak", "real_estate_agent": "Emlakçı",
}

CUISINE_TR = {
    "italian": "İtalyan", "vietnamese": "Vietnam", "turkish": "Türk", "greek": "Yunan", "indian": "Hint",
    "japanese": "Japon", "sushi": "Suşi", "thai": "Tay", "chinese": "Çin", "portuguese": "Portekiz",
    "spanish": "İspanyol", "mexican": "Meksika", "german": "Alman", "burger": "Burger", "pizza": "Pizza",
    "asian": "Asya", "middle_eastern": "Orta Doğu", "korean": "Kore", "french": "Fransız",
    "american": "Amerikan", "vegan": "Vegan", "vegetarian": "Vejetaryen", "seafood": "Deniz ürünleri",
    "lebanese": "Lübnan", "syrian": "Suriye", "persian": "İran", "afghan": "Afgan", "ethiopian": "Etiyopya",
    "african": "Afrika", "mediterranean": "Akdeniz", "latin_american": "Latin Amerika", "peruvian": "Peru",
    "argentine": "Arjantin", "brazilian": "Brezilya", "austrian": "Avusturya", "scandinavian": "İskandinav",
    "fish": "Balık", "steak": "Et", "kebab": "Kebap", "falafel": "Falafel", "poke": "Poke",
}


def _missing(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x)) or (isinstance(x, str) and not x.strip())


def _e(x) -> str:
    return html.escape(str(x))


def _num(x: float, digits: int = 1) -> str:
    """Turkish number format: 1.234,5 (rounds half up: 64,5 -> 65)"""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    q = Decimal(str(x)).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
    s = f"{q:,.{digits}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def _int(x) -> str:
    return _num(float(x), 0)


def _pct(x: float, digits: int = 0) -> str:
    return "%" + _num(x, digits)


def _readable(key: str) -> str:
    return key.replace("_", " ").strip().capitalize()


def place_type(key) -> str:
    """'burger_restaurant' -> 'Burger restoranı', 'clothes' -> 'Giyim'."""
    if _missing(key):
        return "Bilinmiyor"
    key = str(key)
    if key in TYPE_TR:
        return TYPE_TR[key]
    if key.endswith("_restaurant"):
        cuisine = key[: -len("_restaurant")]
        return f"{CUISINE_TR.get(cuisine, _readable(cuisine))} restoranı"
    return _readable(key)


def osm_type(tag) -> str:
    """'amenity=cafe' -> 'Kafe'."""
    if _missing(tag):
        return "Bilinmiyor"
    value = str(tag).split("=", 1)[-1]
    return place_type(value)


def _sources(s) -> str:
    if _missing(s):
        return "Bilinmiyor"
    names = {"meta": "Meta", "microsoft": "Microsoft", "foursquare": "Foursquare",
             "brightquery": "BrightQuery", "alltheplaces": "AllThePlaces"}
    parts = [p for p in str(s).split(";") if p and p.lower() != "overture"]
    return ", ".join(names.get(p.lower(), p) for p in parts) or "Overture"


def _confidence(c) -> str:
    if _missing(c):
        return "<span class='muted'>Bilinmiyor</span>"
    c = float(c)
    level = "Yüksek" if c >= 0.8 else "Orta" if c >= 0.5 else "Düşük"
    return (f"<span class='meter'><span style='width:{c * 100:.0f}%'></span></span>"
            f"<b>{_pct(c * 100)}</b> <span class='muted'>{level}</span>")


def _row(label: str, value_html: str) -> str:
    return f"<div class='row'><span class='k'>{label}</span><span class='v'>{value_html}</span></div>"


def _popup(r) -> str:
    status = r["status"]
    has_ov = not _missing(r.get("overture_id"))
    has_osm = not _missing(r.get("osm_id"))
    title = r["ov_name"] if has_ov and not _missing(r.get("ov_name")) else r.get("osm_name")
    title = "İsimsiz kayıt" if _missing(title) else title

    color = COLORS["context"] if status == "overture_only" and r.get("ov_comparable") is not True \
        else COLORS[status]
    parts = [
        f"<div class='ovq-card'>",
        f"<span class='badge'><span class='dot' style='background:{color}'></span>{STATUS_LABEL[status]}</span>",
        f"<div class='title'>{_e(title)}</div>",
    ]
    if has_ov:
        op = r.get("ov_operating_status")
        op_label = "Bilinmiyor" if _missing(op) else OPERATING_LABEL.get(op, _readable(op))
        op_html = f"<span class='warn'>{op_label}</span>" if op in ("permanently_closed", "temporarily_closed") \
            else _e(op_label)
        parts += [
            "<div class='sec'>Overture</div>",
            _row("Tür", _e(place_type(r.get("ov_category")))),
            _row("Güven", _confidence(r.get("ov_confidence"))),
            _row("Durum", op_html),
            _row("Kaynak", _e(_sources(r.get("ov_source_datasets")))),
        ]
    if has_osm:
        parts.append("<div class='sec'>OpenStreetMap</div>")
        if has_ov and not _missing(r.get("osm_name")) and r["osm_name"] != r.get("ov_name"):
            parts.append(_row("Adı", _e(r["osm_name"])))
        parts += [
            _row("Tür", _e(osm_type(r.get("osm_tag")))),
            f"<a class='link' href='https://www.openstreetmap.org/{_e(r['osm_id'])}' target='_blank' "
            f"rel='noopener'>OpenStreetMap'te aç ↗</a>",
        ]
    if status == "matched":
        parts.append(f"<div class='foot'>İki konum arasında {_num(float(r['distance_m']))} m · "
                     f"isim benzerliği {_pct(float(r['name_score']))}</div>")
        cm = r.get("category_match")
        if cm is not None and not pd.isna(cm) and not bool(cm):
            parts.append(f"<div class='catwarn'><b>Kategoriler uyuşmuyor</b><br>"
                         f"Overture: {_e(GROUP_TR.get(r.get('cat_group_ov'), '?'))} · "
                         f"OSM: {_e(GROUP_TR.get(r.get('cat_group_osm'), '?'))}</div>")
    parts.append("</div>")
    return "".join(parts)


def _layer(m, rows: pd.DataFrame, name: str, color: str, lat_col: str, lon_col: str,
           show: bool = True, radius: int = 5, lines: bool = False):
    """One GeoJSON layer per status keeps the HTML small (vs. one Leaflet call per marker)."""
    fg = folium.FeatureGroup(name=name, show=show)
    if lines and len(rows):
        folium.GeoJson(
            {"type": "FeatureCollection", "features": [
                {"type": "Feature", "properties": {},
                 "geometry": {"type": "LineString",
                              "coordinates": [[r["ov_lon"], r["ov_lat"]], [r["osm_lon"], r["osm_lat"]]]}}
                for _, r in rows.iterrows()]},
            style_function=lambda _f, c=color: {"color": c, "weight": 2, "opacity": 0.8},
            interactive=False,
        ).add_to(fg)
    feats = []
    for _, r in rows.iterrows():
        label = r.get("ov_name") if not _missing(r.get("ov_name")) else r.get("osm_name")
        feats.append({"type": "Feature",
                      "properties": {"info": _popup(r), "label": "İsimsiz kayıt" if _missing(label) else str(label)},
                      "geometry": {"type": "Point", "coordinates": [r[lon_col], r[lat_col]]}})
    if feats:
        folium.GeoJson(
            {"type": "FeatureCollection", "features": feats},
            marker=folium.CircleMarker(radius=radius, color="#ffffff", weight=1.5, fill=True,
                                       fill_color=color, fill_opacity=0.9),
            popup=folium.GeoJsonPopup(fields=["info"], labels=False, max_width=300, class_name="ovq-popup"),
            tooltip=folium.GeoJsonTooltip(fields=["label"], labels=False, sticky=False),
        ).add_to(fg)
    fg.add_to(m)


def _bars(counts: dict, color: str, stacked: bool = False) -> str:
    """Mini horizontal bars for one distribution (single series, so no legend).

    stacked=True puts long labels on their own line above the bar."""
    total = max(counts.values()) if counts else 0
    out = []
    for k, v in counts.items():
        w = 0 if not total else 100 * v / total
        cls = "bar stacked" if stacked else "bar"
        out.append(f"<div class='{cls}'><span class='bk'>{_e(k)}</span>"
                   f"<span class='bt'><span style='width:{w:.0f}%;background:{color}'></span></span>"
                   f"<span class='bv'>{_int(v)}</span></div>")
    return "".join(out)


PANEL_CSS = """
<style>
.ovq{font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;color:#191919}
#ovq-panel{position:fixed;top:12px;left:56px;z-index:1000;max-height:calc(100vh - 60px);overflow:auto;
 width:320px;background:#fff;padding:16px 16px 12px;border-radius:12px;box-shadow:0 2px 14px rgba(0,0,0,.18)}
#ovq-panel h1{font-size:17px;margin:0 0 2px;font-weight:700}
#ovq-panel .sub{color:#666;font-size:12px;margin-bottom:12px}
#ovq-panel .kpis{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px}
#ovq-panel .kpi{background:#f5f6f7;border-radius:8px;padding:8px 10px}
#ovq-panel .kpi b{display:block;font-size:22px;line-height:1.1;font-weight:700}
#ovq-panel .kpi span{color:#555;font-size:11.5px}
#ovq-panel .kpi.wide{grid-column:1 / span 2}
#ovq-panel .legend div{display:flex;align-items:center;justify-content:space-between;padding:3px 0}
#ovq-panel .legend .l{display:flex;align-items:center}
#ovq-panel .legend .n{color:#444;font-variant-numeric:tabular-nums}
#ovq-panel h2{font-size:13px;margin:14px 0 6px;font-weight:650}
#ovq-panel .note{color:#666;font-size:11.5px;margin:4px 0 0}
#ovq-panel .bar{display:grid;grid-template-columns:120px 1fr 46px;align-items:center;gap:6px;margin:3px 0}
#ovq-panel .bk{color:#444;font-size:12px}
#ovq-panel .bar.stacked{grid-template-columns:1fr 46px;row-gap:2px;margin:6px 0}
#ovq-panel .bar.stacked .bk{grid-column:1 / span 2}
#ovq-panel .bt{background:#eef0f2;border-radius:4px;height:8px;overflow:hidden}
#ovq-panel .bt span{display:block;height:100%;border-radius:4px}
#ovq-panel .bv{text-align:right;color:#444;font-size:12px;font-variant-numeric:tabular-nums}
#ovq-panel details{margin-top:12px;border-top:1px solid #eee;padding-top:8px}
#ovq-panel summary{cursor:pointer;color:#444;font-size:12px}
#ovq-panel table{width:100%;border-collapse:collapse;font-size:12px;margin-top:6px}
#ovq-panel td{padding:2px 0;border-bottom:1px solid #f0f0f0;color:#444}
#ovq-panel td:last-child{text-align:right;font-variant-numeric:tabular-nums}
#ovq-panel .attr{color:#888;font-size:10.5px;margin-top:10px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px;flex:none;
 border:1.5px solid #fff;box-shadow:0 0 0 1px #bbb}
.ovq-popup .leaflet-popup-content-wrapper{border-radius:12px;box-shadow:0 3px 14px rgba(0,0,0,.2)}
.ovq-popup .leaflet-popup-content{margin:14px 16px}
.ovq-popup table,.ovq-popup td,.ovq-popup th{border:0!important;padding:0!important;background:none!important}
.ovq-card{font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;color:#191919;
 min-width:230px}
.ovq-card .badge{display:inline-flex;align-items:center;background:#f2f3f5;border-radius:999px;
 padding:2px 10px 2px 7px;font-size:11.5px;color:#333}
.ovq-card .badge .dot{width:8px;height:8px;margin-right:6px}
.ovq-card .title{font-size:16px;font-weight:700;margin:6px 0 2px}
.ovq-card .sec{font-size:11px;letter-spacing:.04em;text-transform:uppercase;color:#777;margin:10px 0 3px}
.ovq-card .row{display:flex;justify-content:space-between;gap:12px;padding:2px 0}
.ovq-card .k{color:#666}
.ovq-card .v{text-align:right}
.ovq-card .muted{color:#777;font-weight:400}
.ovq-card .warn{color:#b3261e;font-weight:600}
.ovq-card .meter{display:inline-block;width:46px;height:6px;background:#e6e8eb;border-radius:3px;
 margin-right:6px;vertical-align:1px;overflow:hidden}
.ovq-card .meter span{display:block;height:100%;background:#555;border-radius:3px}
.ovq-card .link{display:inline-block;margin-top:4px;color:#1a5fb4;text-decoration:none}
.ovq-card .link:hover{text-decoration:underline}
.ovq-card .catwarn{margin-top:8px;background:#fff4e5;border-radius:8px;padding:6px 8px;
 color:#6b3d00;font-size:12px}
.ovq-card .foot{margin-top:10px;padding-top:8px;border-top:1px solid #eee;color:#555;font-size:12px}
</style>"""


def build_map(table: pd.DataFrame, summary: pd.DataFrame, bbox, out_path, title: str) -> None:
    west, south, east, north = bbox
    m = folium.Map(location=[(south + north) / 2, (west + east) / 2], zoom_start=15,
                   tiles=None, control_scale=True)
    # Default basemap: Esri light grey canvas. It needs no API key and, unlike the
    # OSM tile servers, also loads when map.html is opened straight from disk
    # (file://, which sends no Referer header).
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        name="Altlık: Esri açık gri", max_native_zoom=16, max_zoom=19,
        attr="Altlık &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors | " + ATTRIBUTION,
    ).add_to(m)
    # Alternative: standard OSM tiles. Blocked from file:// pages; works when the page
    # is served over http (e.g. python -m http.server). Light use only:
    # https://operations.osmfoundation.org/policies/tiles/
    folium.TileLayer("OpenStreetMap", name="Altlık: OpenStreetMap (yerel sunucu gerekir)",
                     attr="Altlık &copy; OpenStreetMap contributors | " + ATTRIBUTION, show=False).add_to(m)
    folium.Rectangle([(south, west), (north, east)], color="#666666", weight=1,
                     fill=False, dash_array="4 4", tooltip="Sorgu alanı", interactive=False).add_to(m)

    t = table
    cmp_ = t["ov_comparable"] == True  # noqa: E712
    ov_other = t[(t.status == "overture_only") & ~cmp_]
    ov_only = t[(t.status == "overture_only") & cmp_]
    osm_only = t[t.status == "osm_only"]
    matched = t[t.status == "matched"]
    _layer(m, ov_other, "Diğer Overture kayıtları (gri)", COLORS["context"], "ov_lat", "ov_lon",
           show=False, radius=3)
    _layer(m, ov_only, "Sadece Overture'da", COLORS["overture_only"], "ov_lat", "ov_lon")
    _layer(m, osm_only, "Sadece OSM'de", COLORS["osm_only"], "osm_lat", "osm_lon")
    _layer(m, matched, "İki kaynakta da var", COLORS["matched"], "ov_lat", "ov_lon", lines=True)
    folium.LayerControl(collapsed=False).add_to(m)
    m.fit_bounds([(south, west), (north, east)], padding_top_left=(360, 10))

    s = summary.set_index(["section", "metric"])["value"]

    def get(section, metric, default=None):
        return s.get((section, metric), default)

    def sec(name):
        return s.loc[name].to_dict() if name in s.index.get_level_values(0) else {}

    def f(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return float("nan")

    osm_found = f(get("match_rate_pct", "osm_found_in_overture (matched / OSM with name)"))
    ov_found = f(get("match_rate_pct", "overture_comparable_found_in_osm"))
    med_dist = f(get("match_quality", "median_distance_m"))
    conf_m = f(get("confidence_comparable_matched", "mean"))
    conf_o = f(get("confidence_comparable_overture_only", "mean"))

    legend = "".join(
        f"<div><span class='l'><span class='dot' style='background:{c}'></span>{lbl}</span>"
        f"<span class='n'>{_int(n)}</span></div>"
        for lbl, c, n in [("İki kaynakta da var", COLORS["matched"], len(matched)),
                          ("Sadece Overture'da", COLORS["overture_only"], len(ov_only)),
                          ("Sadece OSM'de", COLORS["osm_only"], len(osm_only)),
                          ("Diğer Overture kayıtları (gizli)", COLORS["context"], len(ov_other))])

    conf_all = {k: int(v) for k, v in sec("confidence_all_overture").items() if k not in ("mean", "median")}
    op_all = {OPERATING_LABEL.get(k, "Bilinmiyor"): int(v)
              for k, v in sec("operating_status_all_overture").items()}
    op_all = dict(sorted(op_all.items(), key=lambda kv: -kv[1]))

    def raw_table(name):
        rows = "".join(f"<tr><td>{_e(k)}</td><td>{_e(v)}</td></tr>" for k, v in sec(name).items())
        return f"<tr><td colspan='2' style='font-weight:600;color:#191919;padding-top:6px'>{_e(name)}</td></tr>{rows}"

    cat_bad_pct = f(get("category_check", "inconsistent_pct"))
    cat_bad = f(get("category_check", "inconsistent"))
    cat_known = f(get("category_check", "matched_pairs_with_both_categories"))
    mism = dict(list({k: int(v) for k, v in sec("category_mismatch_groups").items()}.items())[:5])
    if math.isnan(cat_bad_pct):
        cat_html = ""
    else:
        cat_html = f"""
 <h2>Kategori tutarlılığı</h2>
 <div class="kpis"><div class="kpi wide"><b>{_pct(cat_bad_pct)}</b><span>Eşleşen {_int(cat_known)} kaydın
  {_int(cat_bad)} tanesinde iki kaynak farklı tür söylüyor</span></div></div>
 {_bars(mism, "#5b6670", stacked=True) if mism else ""}
 <p class="note">Overture türü → OSM türü, en sık uyuşmazlıklar. Kaba gruplarla karşılaştırılır
  (restoran, kafe, gıda dükkânı, diğer dükkân). Kartında turuncu uyarı olan noktalar bunlar.</p>"""

    release = get("run", "overture_release", "")
    fetched = str(get("run", "osm_fetched_at", ""))[:10]
    if len(fetched) == 10:
        fetched = f"{fetched[8:10]}.{fetched[5:7]}.{fetched[0:4]}"

    panel = f"""{PANEL_CSS}
<div id="ovq-panel" class="ovq">
 <h1>Overture vs OpenStreetMap</h1>
 <div class="sub">Hamburg-Ottensen · Overture {_e(release)} · OSM verisi {_e(fetched)}</div>
 <div class="kpis">
  <div class="kpi"><b>{_pct(osm_found)}</b><span>OSM'deki dükkânların Overture'da bulunan payı</span></div>
  <div class="kpi"><b>{_pct(ov_found)}</b><span>Overture'daki dükkânların OSM'de bulunan payı</span></div>
  <div class="kpi wide"><b>{_num(med_dist)} m</b><span>Eşleşen kayıtlar arasındaki tipik mesafe (medyan)</span></div>
 </div>
 <div class="legend">{legend}</div>
 <p class="note">Dükkân = dükkân, restoran ve kafe. Noktalara tıklayınca ayrıntılar açılır.</p>

 {cat_html}

 <h2>Overture'un güven puanı</h2>
 <p class="note" style="margin:0 0 6px">Ortalama: OSM ile eşleşenlerde <b>{_pct(conf_m * 100)}</b>,
  sadece Overture'da olanlarda <b>{_pct(conf_o * 100)}</b>.</p>
 {_bars(conf_all, "#5b6670")}
 <p class="note">Tüm {_int(sum(conf_all.values()))} Overture kaydı, güven aralığına göre.</p>

 <h2>Overture'a göre işletme durumu</h2>
 {_bars(op_all, "#5b6670")}

 <details><summary>Tüm sayılar (teknik)</summary>
  <table>{raw_table("counts")}{raw_table("match_rate_pct")}{raw_table("match_quality")}</table>
  <table>{raw_table("confidence_comparable_matched")}</table>
  <table>{raw_table("confidence_comparable_overture_only")}</table>
  <table>{raw_table("operating_status_comparable_matched")}</table>
  <table>{raw_table("operating_status_comparable_overture_only")}</table>
  <table>{raw_table("category_check")}{raw_table("category_mismatch_top")}</table>
 </details>
 <div class="attr">{ATTRIBUTION}</div>
</div>"""
    m.get_root().html.add_child(Element(panel))
    m.get_root().header.add_child(Element(f"<title>{html.escape(title)}</title>"))
    m.save(str(out_path))
