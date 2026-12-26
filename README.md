# SC4 Turkish Apartments

**Kara Production** · **V0.1 Experimental** · SimCity 4 Deluxe (Windows / Steam 1.1.641.0)

Türkiye'nin mahalle apartmanlarından esinlenen 15 özgün Blender modeli. Pakette 15 büyüyebilir konut lotu ve altı dükkânlı üç model için ayrıca 3 büyüyebilir ticari lot var. Konut ve ticaret sürümleri aynı modeli kullanır ve farklı bölgeleme ister. Konut seçkisi düşük ve orta gelir, orta ve seçili yüksek yoğunluk seçenekleri içerir. Lot boyutları 1×2, 2×2, 2×3, 3×2 ve 3×3’tür.

**English.** Fifteen original Turkish apartment buildings, ranging from the 1980s to 2000s, with neighbourhood, garden, and shopfront designs. The pack includes fifteen growable residential lots and three separate commercial-service versions. The experiment builds and installs native SC4 packages. Placement, growth, and lighting in the running game are **Pending In-Game Testing**.

![Original Turkish apartment collection](assets/previews/gallery.png)

[Çınar gündüz ve gece çalışması](assets/previews/01-cinar.png) · [Dört kamera yönü ve beş ölçekte Çınar](assets/previews/01-cinar-camera-grid.png)

## Kurulum / Installation

GitHub Releases ZIP içindeki `Plugins/KaraProduction/TurkishApartments` klasörünü Windows Belgeler içindeki `SimCity 4/Plugins/KaraProduction` altına kopyalayın. İngilizce Windows'ta Documents, OneDrive yönlendirmeli kurulumda Windows'un gösterdiği Belgeler yolunu kullanın. Yayın paketi hazır SC4Model, SC4Desc, SC4Lot ve DAT dosyalarını içerir. Oyun modunun üçüncü taraf bağımlılığı yoktur.

Python 3.12 kuruluysa, ZIP'i çıkardığınız klasörde `.\install.ps1` komutu otomatik kurulum yapar. Paketleri bu şekilde kurduysanız `.\uninstall.ps1` ile kaldırabilirsiniz.

Copy the release archive's `TurkishApartments` folder into `Documents/SimCity 4/Plugins/KaraProduction` while the game is closed. Use medium-density Residential zoning for most homes. The marked L6/high-rise designs use high density. Use medium or high Commercial zoning for service variants. The normal stock demand, tileset, road, power and water requirements apply. Keep all package files together.

## Geliştirici kurulumu / Source build

Windows PowerShell, Blender 4.3+ ve Pillow ile Python 3.12.

```powershell
py -3.12 -m pip install -r requirements.txt
.\build.ps1 -Blender 'C:\Blender\blender.exe'
.\install.ps1 -ScanOnly
.\install.ps1
```

Sadece pilot için `.\build.ps1 -Building 01-cinar -OutputDirectory .\local\pilot`. `install.ps1 -PackageDirectory <paket>` ile farklı derleme seçilebilir. Kaynak kurulumundan kaldırma önizlemesi `.\uninstall.ps1 -WhatIf`. Kurulum otomasyonu kendi manifestindeki dosyaları yönetir. ZIP’ten el ile yüklenen dosyalar aynı klasörden elle kaldırılır. Şehirde kullanılmış binaları paketi kaldırmadan önce yıkın veya o şehrin yedeğini geri yükleyin.

[Export ve oyun kaynakları](docs/PIPELINE.md) · [Türkçe manuel test](TEST_GUIDE.md) · [Statik sonuçlar](TEST_REPORT.md) · [Üçüncü taraf bildirimleri](THIRD_PARTY_NOTICES.md)
