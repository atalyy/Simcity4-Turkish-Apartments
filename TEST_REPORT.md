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
