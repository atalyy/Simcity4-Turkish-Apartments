# SC4 Turkish Apartments · Türkçe manuel test

## V0.2 Yıldız pilotu

**Pending In-Game Testing.** Testleri ayrı bir şehir kopyasında yapın.

1. V0.1 kurulu ve Yıldız’ın büyüdüğü eski bir şehir kaydının kopyasını V0.2 tam paketiyle açın. Aynı parselde Yıldız’ın Türkçe adını, gelir ve nüfus değerini doğrulayın.
2. Orta yoğunluklu 2×2 konut alanında orta gelir talebi ve 4. aşama büyüme koşulları sağlayın. Yeni bir Yıldız lotu büyüdüğünde girişin yol tarafına baktığını, çimin ve iki yerleşik ağacın göründüğünü kontrol edin.
3. Dört yönde beş yakınlaştırmada çatı, saçak, avlu, bitişik bina gölgeleri ve kenar alfasını gözden geçirin. Gündüzde Maxis komşularıyla renk ve ölçek, gece geçişinde sıcak pencere ışıkları ve kapalı daireler karşılaştırılmalı.
4. Şehri kaydedip yeniden yükleyin ve sorgu, görüntü ve lot yönünü tekrar kontrol edin.

## V0.1 koleksiyon testi

Oyunu yalnızca kendiniz test etmek istediğinizde açın. Ayrı bir test bölgesi ve yeni bir şehir kullanın. Önce kesinlikle ayırmak istediğiniz şehirleri yedekleyin. Çalışan eklentileri değiştirmeden **KaraProduction/TurkishApartments** altında dosyaları kontrol edin.

1. Yeni test şehrinde düz 1×2 ve 2×2, daha sonra 2×3, 3×2 ve 3×3 bloklar hazırlayın. En az bir lot kenarına yol bağlayın. Elektrik ve su hizmeti ile yeterli iş alanı sağlayın. Orta yoğunlukta düşük/orta gelir için talep oluşmasını bekleyin.
2. İlk denemede Çınar Apartmanı’nın 1×2 alanda büyüdüğünü kayıt altına alın. Sorgu aracında Türkçe bina adı, gelir sınıfı, nüfus ve iş güzergâhını inceleyin. Talep azsa bölgesel gelişimi sürdürün. Yüksek aşamalı binaları yeterli nüfus ve yüksek yoğunluk olmadan değerlendirmeyin.
3. Her dönemi ve her lot boyutunu en az bir örnekle doğrulayın. Ardından üç dükkânlı modeli konut zonunda ve ayrıca ticari hizmet zonunda deneyin. İş kapasitesini yalnızca ticari sürümde bekleyin.
4. Dört kamera dönüşünde ve oyunun beş yakınlaştırmasında balkonları, çatıları, bina–lot sınırlarını ve dokunun görünümünü kontrol edin. Gece görünümünü ayrıca kaydedin. Depodaki gece önizlemeleri tasarım çalışmasıdır.
5. Şehri kaydedin, bölgeye dönün ve aynı şehri yeniden açın. Bina, lot, kapasite, görsel ve sorgu durumunu yeniden karşılaştırın. Kayıt sonrası gerçek oyun ekran görüntülerini ekleyin.
6. Kaldırmayı yalnızca ayrı test kopyasında sınayın. Pakete ait binalar yıkıldıktan sonra oyunu kapatın. Kaynaktan kurduysanız önce `.\uninstall.ps1 -WhatIf`, ZIP’ten kurduysanız yalnızca modun klasörünü kontrol edin.

[TEST_REPORT.md](TEST_REPORT.md) içindeki **Pending In-Game Testing** maddelerini gözlem tamamlandığında güncelleyin.
