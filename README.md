# Overture Maps "places" kalite testi — Hamburg-Ottensen

Overture Maps'in **places** verisini aynı alandaki OpenStreetMap dükkân / restoran / kafe
noktalarıyla karşılaştırır: kayıt sayıları, eşleşme oranı, sadece bir kaynakta olan kayıtlar
ve Overture'ın `confidence` / `operating_status` alanlarının dağılımı.

## Kurulum ve çalıştırma

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Seçenekler:

| Parametre | Varsayılan | Açıklama |
|---|---|---|
| `--release` | en güncel | Overture release adı, ör. `2026-11-18.0` |
| `--bbox W S E N` | Ottensen | Sorgu alanı (WGS84) |
| `--max-dist` | `50` | Eşleşme için en fazla mesafe (m) |
| `--min-score` | `80` | En düşük isim benzerliği (0–100) |
| `--overpass-url` | overpass-api.de | İlk denenecek Overpass sunucusu. Sunucu meşgulse (429/502/503/504) ya da hata sayfası dönerse 3 kez yeniden denenir, sonra sırayla yedek sunuculara geçilir (`ovq/osm.py` → `FALLBACK_OVERPASS_URLS`) |
| `--osm-cache` | – | Önceki çalıştırmanın `data/osm_overpass.json` yanıtını yeniden kullan |
| `--out` | `output/` | Çıktı klasörü |

Testler: `python -m pytest -q`

## Nasıl çalışır

1. **Overture (DuckDB + S3).** En güncel release, `overturemaps-us-west-2` bucket'ının
   herkese açık listesinden bulunur. DuckDB, `release/<sürüm>/theme=places/type=place/*`
   GeoParquet dosyalarını doğrudan S3'ten okur. `bbox.xmin/ymin` filtresi Parquet row-group
   istatistikleriyle karşılaştırıldığı için **yalnızca Ottensen'i kapsayan bloklar** okunur;
   release'in tamamı indirilmez, sorgu birkaç saniye sürer. Erişim anonimdir.
   Places noktasal olduğundan koordinat olarak `bbox.xmin/ymin` kullanılır (spatial
   eklentisi gerekmez).
2. **OSM (Overpass API).** Aynı bbox içinde `shop=*`, `amenity=restaurant` ve
   `amenity=cafe` etiketli node/way/relation'lar (`out center`). Ham yanıt
   `data/osm_overpass.json` olarak saklanır.
3. **Eşleştirme.** İsimler normalize edilir (küçük harf, ä→ae, ß→ss, aksanlar, noktalama ve
   GmbH/UG/KG gibi şirket ekleri atılır) ve `rapidfuzz.token_set_ratio` ile puanlanır.
   Aday çift: mesafe ≤ 50 m **ve** isim puanı ≥ 80. Çiftler (puan ↓, mesafe ↑) sırasıyla
   birebir (greedy) atanır; her kayıt en fazla bir kez eşleşir.
4. **Rapor:** CSV'ler + HTML harita (aşağıda).

### Karşılaştırılabilirlik notu

Overture sorgusu alandaki **tüm** places kayıtlarını içerir (doktor, ofis, kuaför vb.),
OSM sorgusu ise yalnızca dükkân/restoran/kafeyi. Bu yüzden oranlar iki yönde verilir:

- `osm_found_in_overture`: OSM noktalarının yüzde kaçı Overture'da bulundu (eşleştirme tüm
  Overture kayıtlarına karşı yapılır).
- `overture_comparable_found_in_osm`: Overture'ın **karşılaştırılabilir** kategorilerdeki
  kayıtlarının (taksonomi kökü `shopping`, `food_and_drink > restaurant …` ve
  cafe / coffee_shop / tea_room / bistro / bakery / delicatessen / candy_store) yüzde kaçı
  OSM'de bulundu. Tanım: `ovq/overture.py` → `is_comparable`.

İsimsiz OSM noktaları isimle eşleşemez; ayrıca sayılırlar (`osm_records_with_name`).
`confidence` ve `operating_status` dağılımı hem tüm Overture kayıtları için hem de
karşılaştırılabilir kayıtlarda "eşleşen" / "sadece Overture" ayrımıyla verilir. Bu
ayrım, düşük confidence'ın ya da `permanently_closed` durumunun OSM'de karşılığı
olmamakla ilişkili olup olmadığını görmeyi sağlar.

### Kategori tutarlılığı

İsim ve konumla eşleşen bir çiftte iki kaynak yerin türü konusunda anlaşmayabilir
(ör. Overture `burger_restaurant`, OSM `amenity=cafe`). İki sözlük birebir örtüşmediği
için her iki taraf kaba gruplara indirgenir: restoran, kafe, gıda dükkânı (fırın, market,
şarküteri, büfe…), diğer dükkân, hizmet (kuaför, güzellik, tamir…). OSM kuaför ve
dövmeci gibi hizmetleri `shop=*` altında, Overture ise hizmet kategorilerinde tutar; bu yüzden
hizmetler ayrı bir grup olarak karşılaştırılır. Gruplar farklıysa çift "uyuşmuyor" sayılır.
Tanım: `ovq/category.py`. Raporda `category_check` (oranlar), `category_mismatch_groups`
(grup bazında) ve `category_mismatch_top` (en sık Overture kategorisi → OSM etiketi) bölümleri,
CSV'de `cat_group_ov`, `cat_group_osm` ve `category_match` sütunları vardır. Haritada
uyuşmayan eşleşmelerin kartında turuncu bir uyarı çıkar.

Not: Almanya'da fırınlar çoğu zaman kafe olarak da çalışır; "gıda dükkânı → kafe" gibi
uyuşmazlıkların bir kısmı hata değil, iki geçerli bakış açısıdır.

## Çıktılar (`output/`)

| Dosya | İçerik |
|---|---|
| `places_comparison.csv` | Her eşleşen çift, her sadece-Overture ve her sadece-OSM kayıt için bir satır: `status`, id'ler, isimler, mesafe, isim puanı, kategori/etiket, `confidence`, `operating_status`, koordinatlar, kaynak veri setleri ve lisansları |
| `summary.csv` | Tüm metrikler (`section, metric, value`) |
| `map.html` | Tek dosyalık Leaflet haritası: eşleşen (yeşil, OSM konumuna çizgiyle), sadece Overture (mavi), sadece OSM (turuncu), diğer kategorilerdeki Overture kayıtları (gri, varsayılan kapalı katman); solda özet paneli, noktaya tıklayınca ayrıntılar |

`map.html` Leaflet'i ve altlık haritayı CDN'den yükler; açmak için internet bağlantısı gerekir.

## WG odası kira tahmini (`kira_hesapla.py`)

Hamburg'da bir WG odası için tavsiye niteliğinde bir kira aralığı verir. Dayanağı
resmi **Hamburger Mietenspiegel 2025** tablosudur (Stichtag 01.04.2025, Behörde für
Stadtentwicklung und Wohnen); değerler tablodan birebir aktarılmıştır (`kira/mietenspiegel.py`).

```bash
python kira_hesapla.py
```

Program soruları tek tek sorar: adres (isteğe bağlı), dairenin ve odanın büyüklüğü,
WG'deki kişi sayısı, binanın yapım yılı, konum sınıfı (normal / gut / bilmiyorum),
isteğe bağlı olarak yatak odalarının toplamı ve dairenin aylık yan giderleri.
Hepsi parametre olarak da verilebilir (`python kira_hesapla.py --help`).

**Hesap:**
1. Dairenin Mietenspiegel hücresi bulunur (yapım yılı × büyüklük × konum sınıfı):
   medyan €/m² ve tablodaki aralık.
2. Odanın payı = oda + ortak alanın (daire − tüm yatak odaları) kişi başına düşen kısmı.
   Yatak odalarının toplamı girilmezse diğer odaların aynı büyüklükte olduğu varsayılır.
3. Odanın soğuk kirası = pay × €/m² (medyan ve aralık).
4. Yan giderler girildiyse aynı payla bölünüp eklenir. Girilmezse sonuç sadece soğuk kiradır;
   doğrulanmış bir Hamburg ortalaması bulamadığım için varsayılan bir değer kullanılmaz.
5. Karşılaştırma için piyasa ortalaması gösterilir: WG-Gesucht'a göre Hamburg'da bir WG odası
   2025/26 kış döneminde ortalama ~620 € (sıcak kira).

Konum sınıfı bilinmiyorsa iki sonuç da gösterilir. Resmi sınıflandırma Wohnlagenverzeichnis
2025'tedir (hamburg.de); araç bunu henüz kendisi bulmuyor.

**Konum bilgisi:** Adres girilirse Nominatim ile koordinat bulunur, OpenStreetMap'ten
(Overpass) en yakın U/S-Bahn istasyonları, süpermarket, park, 500 m içindeki kafe/restoran
sayısı ve merkeze (Rathaus) uzaklık gösterilir. Bunlar **açıklama içindir, fiyatı değiştirmez**:
konuma göre gözlenmiş kira verisi olmadan bu özelliklerin fiyat etkisi ölçülemez.

**Sınırlar:** Mietenspiegel mevcut kiraları (ortsübliche Vergleichsmiete) yansıtır ve
yeni ilanların altında kalır. Tablo "mit Bad und Sammelheizung" daireler içindir; donanım,
mobilya ve sözleşme koşulları kirayı değiştirir. Resmi tablo, broşürdeki açıklamalarla
birlikte uygulanmalıdır. Sonuç bir tahmindir, hukuki değerlendirme değildir.

## Veri lisansları

**Overture Maps (places teması):** [CDLA Permissive 2.0](https://cdla.dev/permissive-2-0/).
Her kaydın `sources[].license` alanı kaynağın lisansını verir. Ottensen'deki (release
2026-11-18.0) kayıtlarda görülenler: CDLA-Permissive-2.0 (Meta, Microsoft, BrightQuery,
Uberall, PinMeTo …), Apache-2.0 (Foursquare) ve CC0-1.0 (AllThePlaces). CSV'deki
`ov_source_licenses` sütunu bunu kayıt bazında gösterir.
Overture'ın OSM'den türeyen temaları (ör. base, transportation, buildings'in bir kısmı)
[ODbL](https://opendatacommons.org/licenses/odbl/1-0/) lisanslıdır; bu proje yalnızca
places temasını kullanır. Atıf: "© Overture Maps Foundation".
Ayrıntılar: <https://docs.overturemaps.org/attribution/>

**OpenStreetMap:** [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Atıf: "© OpenStreetMap contributors". <https://www.openstreetmap.org/copyright>

**Çıktılar:** `places_comparison.csv` ve `map.html` OSM verisi içerir. ODbL açısından bunlar
türetilmiş veritabanıdır; herkese açık paylaşırsanız ODbL'in atıf ve "share-alike" koşulları
geçerlidir.

**Altlık harita:** Varsayılan altlık Esri World Light Gray Canvas'tır (© Esri, HERE, Garmin,
© OpenStreetMap contributors; [Esri kullanım koşulları](https://www.esri.com/en-us/legal/terms/full-master-agreement)).
API anahtarı gerektirmez ve `map.html` dosyası doğrudan açıldığında da yüklenir.
Katman menüsündeki OpenStreetMap altlığı ise dosya doğrudan açıldığında OSM sunucularınca
engellenir; onu kullanmak için sayfayı yerel bir sunucuyla açın
(`cd output && python -m http.server 8000`, sonra `http://localhost:8000/map.html`).
OSM karolarının [kullanım politikası](https://operations.osmfoundation.org/policies/tiles/)
yoğun kullanıma izin vermez.

Overpass API'nin [kullanım kurallarına](https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances)
uyun; aynı sorguyu tekrarlamak yerine `--osm-cache` kullanın.

## Proje yapısı

```
run.py              CLI: çek → eşleştir → CSV + HTML
ovq/__init__.py     Ottensen bbox'ı
ovq/overture.py     Release bulma, DuckDB S3 sorgusu, karşılaştırılabilir kategori filtresi
ovq/osm.py          Overpass sorgusu ve ayrıştırma
ovq/match.py        İsim normalizasyonu, haversine, birebir eşleştirme
ovq/category.py     Kategori grupları ve tutarlılık kontrolü
ovq/report.py       Birleşik tablo ve özet metrikler
ovq/mapview.py      folium haritası + özet paneli
kira_hesapla.py     WG odası kira tahmini (CLI, Türkçe)
kira/mietenspiegel.py  Mietenspiegel 2025 tablosu ve arama
kira/hesap.py       Oda payı ve kira hesabı
kira/konum.py       Adres → koordinat, yakındaki istasyon/market/park
tests/              Eşleştirme birim testleri
```

### DuckDB eklenti sunucusu engelliyse

`INSTALL httpfs` komutu `extensions.duckdb.org`'a ulaşamazsa kod, PyPI'deki
`duckdb-extension-httpfs` paketine geri düşer. Bu paketin sürümü `duckdb` ile aynı olmalı:

```bash
pip install "duckdb==2.0.0" duckdb-extensions "duckdb-extension-httpfs==2.0.0"
```
