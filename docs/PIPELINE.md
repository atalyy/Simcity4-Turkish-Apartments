# Blender → SimCity 4 native export

Blender Python API, özgün hacimleri, pencere ve balkon bileşenlerini, çatı tiplerini ve cephe detaylarını oluşturur. Her tasarımın düzenlenebilir Blender kaynağı kaydedilir. Blender bağımlılık grafiğinden değerlendirilen yüzler üçgenlenir ve yerel derleme girdisine yazılır.

S3D 1.5 dönüştürücü, ziyaret edilen her materyal için özgün DXT1 atlasındaki renk, açık/koyu yüzey ve doku hücrelerini seçer. Blender Z-up koordinatları SimCity'nin Y-up koordinatlarına dönüşür. Oyun nesnesi yüzleri küçük indeksli gruplarda çizilir. `Resource Key Type 0` her açı ve yakınlaştırmada aynı gerçek geometriyi kullanır. Tek bir nesne için 20 sabit kamera sprite’ı üretilmez. Çınar'ın dört yön ve beş ölçekteki tasarım önizlemesi bu davranışı görsel olarak belgeler. [S3D biçimi](https://wiki.sc4evermore.com/s3d) · [Resource Key Type](https://wiki.sc4evermore.com/exemplar-properties).

- **SC4Model:** 3B S3D geometri ve özgün FSH malzeme atlası, projeye özgü model grubu.
- **SC4Desc:** Binanın anlamını, ailesini, model TGI’sini, Türkçe Unicode adını, yerleşik geliştirici kapasitesini, hizmet tüketimini ve atık değerlerini taşıyan DBPF kaynakları.
- **SC4Lot:** Boyut, zeminin dağılımı, bina ailesi, gelir, bölgeleme ve büyüme kuralı için ikili lot exemplar’ı.
- **Ground DAT:** Oyun paketinde ortak döşeme ve çim için iki özgün FSH doku ailesi. Her aile beş yakınlaştırma düzeyi içerir.
- **Gece çalışmaları:** Blender malzemelerinde seçili pencereler için emisyon ayarı ve gece tasarım görüntüleri mevcuttur. Yayın DAT'larında oyun saatine özel gece sprite’ı veya ışık konisi yoktur.

[Exemplar biçimi](https://wiki.sc4evermore.com/exmp) · [Lot yerleştirme koordinatları](https://wiki.sc4evermore.com/lotconfigpropertylotobject).

## Araç seçimi

Gmax ile klasik Maxis **Building Architect Tool**, BAT görsellerini işleyen eski Blender dışı araç akışıdır. **BAT4Max** aynı BAT üretimine 3ds Max tabanlı modelleme ve render seçenekleri ekler. **BAT4Blender** benzer izometrik sprite yolunu Blender’da araştırır. Bu projede Blender kaynaklarından gerçek 3B geometri üretildi. Böylece ağır kamera render'ları yerine düşük öncelikli tek iş parçacıklı bir model aktarımı kullanılabildi. [BAT4Blender araştırması](https://github.com/GoldenQubicle/BAT4Blender).

**PIM-X**, bina exemplar’ı ve yerleşim düzenleme için ayrı bir araçtır. **Maxis Lot Editor** bina, prop ve zeminleri lot üzerinde düzenlemeye yarar. **iLive Reader** ise yerel DBPF kaynaklarının ve S3D modellerinin ikili incelemesi için kullanılır. Bu araçların rollerini proje betikleri içinde özgün DBPF, S3D/FSH ve exemplar okuma/yazma kapatır. [SC4PIM-X belgeleri](https://wiki.sc4evermore.com/sc4pim) · [iLive Reader için format referansı](https://wiki.sc4evermore.com/exmp).

Doğrulayıcı lot ailesini, yapı exemplar’ını, yerleşik cohort'ları, model referansını, UV sınırlarını, yüz indekslerini, Türkçe LTEXT kaydını, tüm zemini ve beş doku seviyesini kontrol eder. Steam oyun DAT'ları ile etkin Plugins altındaki diğer paketlerin TGI dizinleri salt okunur taranır. Orijinal oyun kaynağı pakete kopyalanmaz.
