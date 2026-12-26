# Turkish Apartments V0.1 · test raporu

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
