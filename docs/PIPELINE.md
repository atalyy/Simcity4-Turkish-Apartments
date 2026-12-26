# Yıldız Apartmanı BAT üretimi

V0.1 kaynakları Git’te `backup/v0.1-models` etiketinde ve depodaki özgün `.blend` dosyalarında bulunur. Yeni Yıldız sahnesi `assets/models/04-yildiz-bat.blend` dosyasındadır. `scripts/yildiz_scene.py` geometriyi, `scripts/render_bat.py` ışık ve kameraları, `scripts/bat_lod.py` gölge ve sprite taşıyıcılarını, `scripts/bat_pipeline.py` alfa, FSH ve S3D üretimini, `scripts/package_buildings.py` DBPF ve growable exemplar yazımını yönetir.

`scripts/render_lot_study.py` Blender’da 32×32 m çevre çalışmasını çıkarır. Çalışmada kullanılan çim ve ağaç geometrisi görsel önizlemeye aittir. SC4Lot zemini ve ağaçları yerleşik oyun kaynaklarıyla yerleştirir.

## Kamera ve ışık

- Bir Blender birimi bir metre ve bir oyun karesi 16×16 metredir. Yıldız’ın lotu 32×32 m’dir. Beş katın görsel yüksekliği Z ekseninde 1,33 ile çarpılır. Yatay ölçü korunur.
- Dört ortografik yön S/E/N/W, beş kamera eğimi 60°, 55°, 50°, 45°, 45° ve bir 16 m karenin ekrandaki yatay köşegeni 8, 16, 32, 73, 146 pikseldir. Z6 büyütmesi Z5’i kullanır. [BAT başlangıç kılavuzu](https://community.simtropolis.com/forums/topic/74718-bat-getting-started-guide-faq-resources-help/) · [BAT4Blender kamera ve yakınlaştırma hattı](https://github.com/memo33/BAT4Blender)
- Cycles ekran solundaki yönlü ana ışığı, gök dolgusunu ve difüz dolaylı sıçramaları hesaplar. Pencere girintileri ve balkon altları geometri kaynaklı oklüzyon alır. Gece çekiminde seçilmiş pencerelerin sıcaklığı ve şiddeti değişir. [BAT4Max ve BAT4Blender gündüz/gece çalışmaları](https://community.simtropolis.com/forums/topic/763334-bat4blender/?page=4)
- Yüzey ve aşınma renkleri Blender’da prosedürel üretilir. `--condition maintained`, `normal` veya `weathered` ile üç bakım düzeyi seçilebilir. Yayın paketi `normal` kullanır. Blender arka planda Windows BelowNormal işlem önceliğinde, Cycles CPU ve tek render iş parçacığıyla çalışır.

## Oyun kaynakları

- `0x5AD0E817 / 0xD25A9404 / 0x00030000` model taban anahtarı korunur. Exemplar bu anahtarı RKT1 ile kullanır. Yakınlaştırma kayıtları `+0x100`, yönler `+0x10` ve eşlenmiş MaxisNite FSH’leri `+0x8000` ile seçilir. [RKT1 biçimi](https://wiki.sc4evermore.com/resource-key-type) · [Gece FSH eşleme akışı](https://github.com/memo33/BAT4Blender#roadmap)
- LOD dış yüzleri kamera düzlemine yansıtılır. 256 pikseli aşan görünümler parçalara ayrılır. Bina ve alçak avlu hacimleri ayrı yüksekliklerde taşınır. UV’ler FSH’nin yukarıdan aşağıya V düzenine uyar. FSH, 32-bit BGRA ve aynı gündüz/gece alfa kanalını kullanır. [S3D biçimi](https://wiki.sc4evermore.com/s3d)
- Bina ailesi `0xD25A9040`, lot exemplar’ı `0xD25A9041`, ad kaydı `0xD25A9042` olarak kalır. Güncellenen işgalci ölçüsü ve lot kutusu avluyu da kapsar.
- Lot zemini beş zoomu oyunda bulunan `0x251C2000` Maxis çimidir. `0x29150000` kiraz ve `0x2AC20000` küçük sokak ağacı prop olarak kullanılır. Oyun dosyalarına yalnızca yerleşik kaynak kimlikleriyle başvurulur. [Lot nesnesi biçimi](https://wiki.sc4evermore.com/lotconfigpropertylotobject)
