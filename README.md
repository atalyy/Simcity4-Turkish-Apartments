# SC4 Turkish Apartments

**Kara Production · V0.2 Yıldız pilotu · SimCity 4 Deluxe 1.1.641.0**

Yıldız Apartmanı, 1990’lardan esinlenen beş katlı, krem sıvalı ve kiremit çatılı bir konut. V0.2 paketi Yıldız’ın yeni BAT modelini, 14 adet V0.1 apartmanını ve toplam 18 büyüyebilir lotu içerir. Yıldız 2×2 karede, orta gelir ve orta yoğunlukta, 4. aşamada büyür. Oyun içi kabul **Pending In-Game Testing**.

![Yıldız Apartmanı, aynı ölçek ve açıyla V0.1, V0.2 gündüz ve V0.2 gece](assets/previews/04-yildiz-before-after.png)

[Dört yönde beş oyun yakınlaştırması, gündüz](assets/previews/04-yildiz-native-zooms.png) · [Gece](assets/previews/04-yildiz-night-zooms.png) · [Üç bakım düzeyi](assets/previews/04-yildiz-facade-conditions.png) · [V0.1 model arşivi](assets/previews/gallery.png) · [Teknik ve görsel kontrol](TEST_REPORT.md)

## Kurulum

[V0.2 pilot paketini indirin](releases/SC4-Turkish-Apartments-v0.2.0-pilot.zip). Oyun kapalıyken arşivi açın. Python 3.12 ile ZIP içindeki `install.ps1 -PackageDirectory .\Plugins` komutu tam paketi kurar ve varsa V0.1 manifestini günceller. `-ScanOnly` seçeneği paket ve kaynak kontrolünü yapar. El ile kurulumda arşivdeki `Plugins/KaraProduction/TurkishApartments` klasörünü Belgeler altındaki `SimCity 4/Plugins/KaraProduction` konumuna yerleştirin.

## Kaynaktan üretim

Blender 4.3+, Python 3.12 ve Pillow gerekir. Aşağıdaki komut sadece Yıldız’ın üç oyun dosyasını üretir ve salt okunur doğrular. Tam paket üretmek için `-Building` seçimini kaldırın. V0.1 kurulumunu güncellemek için tam ZIP’i kullanın. Manifestli kurucu, kurulum klasörünü verilen paketin tüm dosyalarıyla değiştirir.

```powershell
py -3.12 -m pip install -r requirements.txt
.\build.ps1 -Building 04-yildiz -OutputDirectory .\local\pilot
```

[Düzenlenebilir Blender kaynağı](assets/models/04-yildiz-bat.blend) · [Üretim hattı](docs/PIPELINE.md) · [Yol haritası](ROADMAP.md)

**English.** V0.2 replaces Yıldız with a five-storey 1990s apartment rendered as a classic BAT. The full ZIP includes the other 14 V0.1 buildings and all 18 growable lots. The comparison uses the same camera and pixel scale for V0.1 and V0.2. **Pending In-Game Testing.**
