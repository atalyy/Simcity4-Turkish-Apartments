# Turkish Apartments V0.3.0 · Kök Neden Analizi (`sc4-hata.jpg`) ve Yıldız Pilot Kurulumu

**Oyun içi kabul: Pending In-Game Testing.** Bu görevde SimCity 4 başlatılmadı ve orijinal oyun dosyaları ile mevcut şehir kayıtları (`Regions/`) değiştirilmedi.

## `sc4-hata.jpg` Kök Neden Raporu

1. **Aktif `Plugins` klasöründe hâlâ V0.1 kuruluydu:**
   `C:\Users\Excalibur\OneDrive\Belgeler\SimCity 4\Plugins\KaraProduction\TurkishApartments` içinde tüm 15 apartman (dahil `04-yildiz.SC4Model`, `225.686` bayt, 1 S3D / 1 FSH) V0.1 True3D sürümüydü. `releases/SC4-Turkish-Apartments-v0.3.0-pilot.zip` içindeki `04-yildiz.SC4Model` (`3.523.340` bayt, 20 S3D / 40 FSH) oyun klasörüne kurulmamıştı.
2. **Turkuaz / yeşil renk hatasının temel nedeni (`graphics.py` UV V-flip hatası):**
   - `scripts/graphics.py` DXT1 (`0x60`) kodlaması **doğru RGB sırası** üretmektedir (ör. `RGB(200,60,40)` → DXT1 `c0=0xC9E5` → çözülen `RGB(205,60,41)`). Sorun BGRA/RGBA kanal takası değildir.
   - `scripts/graphics.py` satır 115'te `v = 1 - (y0 + 3 + (t % 3.2) / 3.2 * 10) / ATLAS[1]` ile **V ekseni OpenGL mantığıyla ters çevrilmişti**. DirectX / SimCity 4 S3D koordinat sisteminde `V=0` görselin üst kenarı, `V=1` alt kenarıdır (yerleşik Maxis `0x00720400` S3D'de doğrulandı).
   - Ters V nedeniyle atlas satırları çapraz okundu: `tile` (kiremit çatı `140,48,32`) → turkuaz/camgöbeği `(74,117,132)`, `cream` (krem duvar `225,211,178`) → yeşil `(43,101,71)`, `trim` → mavi-turkuaz `(49,117,156)`, `concrete` → koyu yeşil `(46,81,43)`, `brick` → koyu kahverengi lekeler `(104,36,35)`.
   - `scripts/graphics.py` içindeki ters V hesabı düzeltildi (`v = (y0 + ...) / ATLAS[1]`).
3. **Yapay lot zemin dokuları:**
   V0.1 lotları düz koyu gri ve koyu yeşil prosedürel `Turkish-Apartments-Ground.dat` dokularını kullanıyordu. V0.3.0 `04-yildiz.SC4Lot` yerleşik Maxis R$$ çim dokusunu (`0x251C2000`) ve 6 yerel Maxis prop'unu kullanır.
4. **V0.3.0 `04-yildiz` (`bat_pipeline.py`) denetimi — BAT4Blender & Maxis uyumu:**
   - **FSH `0x7D` BGRA:** `image.tobytes("raw", "BGRA")` doğru little-endian `A8R8G8B8` düzenindedir (Z5S gündüz ort. `RGB=(130.2, 112.7, 108.8)`, gece ort. `RGB=(57.0, 53.3, 73.4)`).
   - **S3D `MATS` ve UV:** `flags=0xAB, alpha=4, depth=3, src=1, dst=0, thresh=0x7FFF, wrap=(3,3), filt=(0,0)` — Maxis `SimCity_1.dat` (`0x00720400`, `0x006F0400`) ile bayt düzeyinde birebir aynı. `minY → V≈0.84`, `maxY → V≈0.28` yönü Maxis ile uyumludur.
   - **Yedekleme ve Kurulum:** Eski V0.1 `Plugins/KaraProduction/TurkishApartments` (53 dosya) `Backups/TurkishApartments-v0.1-20261226-2310` altına yedeklendi. Yalnızca `04-yildiz` (`.SC4Model`, `.SC4Desc`, `.SC4Lot`) V0.3.0 ile güncellendi ve manifest hash'leri yenilendi.
   - **Doğrulama:** `verify.py` (Steam 1.1.641.0 + aktif `Plugins`: NAM, `zzz_SC4-Advanced-Roads`, `TurkishLandmarks`) → **15 model (34 S3D görünümü), 18 growable bina, 18 lot, 152 kaynak; sıfır TGI çakışması.**
   - **Kalan V0.1 binalar:** Diğer 14 apartman (`01-cinar`..`15-nergis`, `04-yildiz` hariç) henüz V0.3.0'a geçirilmediği için kullanıcı `04-yildiz` oyun içi onayı verene kadar eski V0.1 dosyalarını taşımaya devam eder.

---

# Turkish Apartments V0.3.0 · Yıldız Native Maxis Visual Integration pilotu

**Oyun içi kabul: Pending In-Game Testing.** Bu görevde SimCity 4 başlatılmadı ve orijinal oyun dosyaları değiştirilmedi.

## 11 Orijinal Maxis Apartman Ölçümü (Salt Okunur)

Steam SimCity 4 Deluxe 1.1.641.0 (`SimCity_1.dat` ve `SimCity_5.dat`) içinden orta yoğunlukta 11 orijinal Maxis konut apartmanı/sıra ev (`R$$`/`R$$$`, Z5 güney, grup `0x1ABE787D`) analiz edildi:

| Metrik | 11 Maxis Apartman (Ortalama) | Maxis Aralık | Yıldız V0.2.1 | Yıldız V0.3.0 |
| --- | ---: | --- | ---: | ---: |
| Ortalama parlaklık (`lum`) | 120,4 | 91,2 – 174,6 | 112,1 | **116,0** |
| Doygunluk (`sat`) | 0,210 | 0,122 – 0,299 | 0,295 | **0,254** |
| Renk sıcaklığı (`R/B`) | 1,09 | 0,91 – 1,30 | 1,42 | **1,20** |
| Açık ton (`p90`) | 191,9 | 122,8 – 243,9 | 160,6 | **174,5** |
| Dinamik aralık (`p90/p10`) | 3,94 | 2,27 – 5,67 | 2,09 | **2,45** |

Maxis karşılaştırma görselleri public repoya yüklenmedi; yalnızca yerel test klasöründe tutuldu.

## V0.3.0 Değişiklikleri

- **BAT4Blender kalibrasyonu**: `AgX` yerine `Filmic / None / exposure 0.0`, `BAT4Max/BAT4Blender` güneş yönü `(-474, -352, 575)`, daha keskin güneş diski (`1,2°`), serin gök dolgusu (`0.35, 0.49, 0.88`), `BLACKMAN_HARRIS` (`1,25`) filtresi ve `24` örnekleme. (BAT4Blender GPL-3.0 olduğu için kaynak kodu veya `.blend` varlığı kopyalanmadı.)
- **Malzeme ve gece dengesi**: Daha nötr sıva, daha az doygun kiremit çatı, koyu serin cam yansımaları ve mavi-mor `MaxisNite` alacakaranlık ortamı.
- **Lot entegrasyonu**: Avlu zemini, çit, araç, çöp kutusu ve yapay çalılar bina sprite'ından çıkarıldı (`LOD_BOXES` sıkılaştırıldı). Lot üzerinde `0x251C2000` Maxis çimi ile 6 yerleşik Maxis prop (`0x29150000`, `0x2AC20000`, `0x1EE10000`, `0x1EDE0000`, `0x1DFC0000`) kullanıldı.
- **Alfa temizliği**: `defringe_alpha` ile yarı saydam kenarlardaki koyu haleler giderildi.

## Doğrulama

- `verify.py` (salt okunur Steam 1.1.641.0 karşılaştırması): **1 model (20 S3D görünümü, gündüz + MaxisNite FSH), 1 growable bina, 1 lot, 63 kaynak — sıfır TGI çakışması.**
- Tüm eski kimlikler korundu (`0xD25A9404/0x00030000`, `0xD25A9040`, `0xD25A9041`, `0xD25A9042`).
- Diğer 14 apartman kullanıcı oyun içi onayı verilene kadar değiştirilmedi.

---

# Turkish Apartments V0.2.1 · Yıldız pilotu (Arşiv)

**Oyun içi kabul: Pending In-Game Testing.** Karşılaştırma, Steam 1.1.641.0 kurulumundan salt okunur alınan model ve lot referanslarıyla yürütüldü. Tam doğrulama oyun içindeki büyüme, görünüm, gölge, gece geçişi ve eski şehir kaydından yeniden yüklemeyi kapsar.

## V0.1 model incelemesi

15 özgün modelin Blender üreticisi, mesh verileri ve render’ları incelendi. V0.1 sahneleri beş plan şablonundan ve üç çatı tipinden türetiliyor. Oyun dört yön ve beş yakınlaştırma için aynı True3D mesh’i, 256×128 boyutlu tek DXT1 atlasını ve yüze bağlı beş parlaklık basamağını kullanıyordu. Küçük atlas hücreleri, derzsiz geniş yüzeyler, dışarı taşan camlar ve tek renkli çatı şeritleri özellikle yakın zoomda yapay görünüyordu. Galeri ve gece çalışmaları yazılımsal önizlemeydi.

| V0.1 planı | İncelenen binalar |
| --- | --- |
| Tek gövde | Çınar, Fırınlı |
| Cephe çıkması | Güven, Yıldız, Mimoza, Çarşı |
| Yan kanat | Akasya, Doruk, Ihlamur |
| Üst kat geri çekilmesi | Yalçın, Ufuk, Meydan, Nergis |
| Avlu kanatları | Güneş, Bahar |

V0.2.1 pilotunda 17,4 m genişliğindeki ana cephe korunarak çıkmalı pencere aksı, tuğla merdiven kovası ve balkon hattı yeniden modellendi. Kat yüksekliği 2,84 m, ana kiremit mahyası fiziksel olarak 16,31 m ve 1,33 düzeltmesinden sonra yaklaşık 21,7 m. Daralan saçak ve çapraz alınlık V0.2.0’ın tek parça çatı silüetini bölüyor. V0.2.0 ve V0.2.1 aynı güney kamerasında Z4 ve Z5 oyun ölçeklerinde karşılaştırıldı. Lot çalışmasında giriş ve park yolunun çim zemine oturması ayrıca incelendi.

## Yerleşik Maxis referansı

- Houston sıra konutu `01280000` ve New York sıra konutu `011C0000` orta gelir örnekleri. Tanımları sırasıyla yaklaşık 15,9×20,0×20,0 m ve 15,9×20,0×15,9 m. Z5 güneyde UV ve geometri eşlemesinin iki eksendeki yoğunluğu 7,00–7,03 piksel/metre. Yıldız’da 6,98 piksel/metre.
- Referans Z5 dokuları yerel DAT’lardan okunup kendi UV alanlarına kırpıldı. Houston’ın parlak çatı kenarları ve yan duvarlardaki soğuk gölge ile New York örneğinin daha koyu tuğlası ışık ve malzeme karşılaştırmasında kullanıldı. Yıldız’ın krem sıvası bu tuğla örneklerinden açık. Gölgeleri sağ cephede toplanıyor. Çatı kenarı ve ana balkon kütlesi uzaktan okunuyor, yakınlaştırıldığında korkuluk ve pencere bölmeleri ayrışıyor. Sert tuğla kenarları ve ince çatı detayları Houston örneğinde daha yüksek kontrastlı.
- Maxis çim dokusunun beş mip/zoom kaydı ve iki ağaç prop exemplar’ı yerel oyun DAT’larında bulundu. Yerleşik görseller kompozitlere ve yayın paketine eklenmedi. [BAT kılavuzu](https://community.simtropolis.com/forums/topic/74718-bat-getting-started-guide-faq-resources-help/) · [BAT4Blender](https://github.com/memo33/BAT4Blender)

## Paket ve görsel denetim

| Kontrol | Sonuç |
| --- | --- |
| Pilot DBPF | 20 S3D görünümü, 48 FSH dokusu, SC4Desc ve SC4Lot. Toplam 71 kaynak. |
| UV, LOD ve alfa | 20 görünümün çıktı UV’leri tekrar kamera düzlemine çizildi. Gündüz/gece FSH eşleri, saydam silüetler ve 256 piksel sınırı doğrulandı. Gece dokusu çıkarılan test paketi reddedildi. |
| Büyüme ve geçiş | Yıldız’ın eski TGI’leri, aile kimliği, lot yönü ve growable mekanikleri doğrulandı. Tam paketin diğer 49 oyun dosyası V0.1 ile bayt düzeyinde aynı. |
| Tam arşiv | 52 oyun dosyası, 15 model, 18 growable lot ve 160 DBPF kaydı. Yerel oyun ve etkin Plugins kaynaklarıyla TGI çakışması bulunmadı. |
| Kurulum denemesi | Ayrı ve geçici Plugins klasöründe V0.1 kurulumu, V0.2.1 güncellemesi, manifest kontrolü ve kaldırma başarılı oldu. |

## Oyun içi kabul

V0.1 kurulmuş bir şehrin kopyasında Yıldız’ın eski parselleri yüklenmeli. Orta gelir ve orta yoğunlukta yeni 2×2 lot büyümesi, dört yön ve beş yakınlaştırmada sprite hizası, yerleşik çim ve ağaçlar, gün batımı, gece aydınlatması ve yeniden yükleme **Pending In-Game Testing**. Sonraki apartmanların görsel üretimi bu kabulü bekliyor.

## V0.1 arşivlenmiş test raporu

**Oyun içi kabul: Pending In-Game Testing.** Statik testler Steam SimCity 4 Deluxe 1.1.641.0 üzerinde yürütülür. Bu görevde oyun başlatılmaz.

| Kontrol | Sonuç |
|---|---|
| Kurulum algılama | Steam AppID 24780 ve OneDrive'a yönlenen Belgeler / SimCity 4 / Plugins bulundu. |
| Çınar pilotu | Blender 4.3.2 kaynak dosyası, 3.405 geçerli indeksli S3D üçgeni, FSH malzemesi, gerçek SC4Desc ve 1×2 growable SC4Lot. Etkin Plugins'e dört paket dosyası kuruldu. |
| Pilot kaynak doğrulaması | 15 kaynak çözüldü. Lot aile bağı, yapı/görünüm referansı, FSH boyutu, stock cohort’lar ve etkin TGI çakışması denetlendi. Çakışma bulunmadı. |
| V0.1 tam paket | 15 SC4Model, 18 SC4Desc, 18 SC4Lot ve 1 zemin DAT dosyası. 15 konut ve 3 ayrı ticari growable tanımı. Beş lot boyutu. |
| Tam kaynak doğrulaması | 94 kaynak okundu. 15 modelin S3D yüz indeksleri, FSH referansları, bina/lot ailesi, Unicode adlar, yerleşik cohort referansları ve zemin doku yakınlaştırmaları doğrulandı. Oyun ve etkin Plugins kaynaklarıyla TGI çakışması bulunmadı. |
| Tam kurulum | 52 yerel oyun dosyası `Plugins/KaraProduction/TurkishApartments` altına kuruldu ve manifest hash'leri doğrulandı. 429 bölge dosyasının boyutu ve yazma zamanı, Steam EXE ve Roads DAT hash'leri korundu. |
| Kurulum güvenliği | İzole profilde yeniden kurulum, değiştirilmiş moda karşı kaldırma koruması, ilgisiz dosyayı koruma ve yabancı TGI çakışmasını reddetme testleri geçti. Etkin kurulumda kaldırma hedefi `-WhatIf` ile doğrulandı. |
| Büyüme, dört yön, beş yakınlaştırma, gece, sorgu, kayıt ve yeniden yükleme | **Pending In-Game Testing** |
| Ekran görüntüsü ve oyun performansı | **Pending In-Game Testing** |

Proje görselleri özgün üretim önizlemeleridir. Şehir içinde alınmış ekran görüntüsü olarak kullanılmaz.
