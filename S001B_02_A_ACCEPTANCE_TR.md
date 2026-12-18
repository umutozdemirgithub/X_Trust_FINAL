# S001B-02-A fiziksel kabul
1. Yeni klasöre aç; INSTALL.bat, TEST_S001B_02_A.bat ve START_QML.bat çalıştır.
2. SCIENTIFIC_VISUAL_DEMO.csv yükle (362 satır, 8 sütun). Ön İşleme / Preprocessing aç.
3. Veri ayrımı: hedef Power, grup None/Yok, grouped random, %70/%15/%15, seed 42; tam tekrarları kaldır seçili.
4. İşlem akışı sekmesinde sırayla Temperature → Median imputation; Temperature → Standard scaling; Season → One-hot encoding ekle. Sıralama ve kaldırma işlevlerini dene; çalıştırmadan önce yukarıdaki sırayı geri getir.
5. Akışı çalıştır. Önizleme: Training 252, Validation 54, Test 54, kaldırılan tekrar 2. Sonuç 13 sütun (Power değişmeden kalır, Season altı göstergeye dönüşür).
6. Before/After seçimi, bölüm ve sayfa geçişleri, aynı kaynak kayıt numaraları, Temperature karşılaştırma grafikleri (mevcut sayfa).
7. Denetim: fit_scope train_only, cross_partition_raw_groups 0; Temperature medyan 18.7295; standard center 18.561742063492062, scale 7.4496900020020345; kalan boş özellik hücreleri 3/2/0. Manifesti kopyala.
8. ZIP aktar, yeni bir dosya adı seç. İçeriğinde train.csv, validation.csv, test.csv, row_provenance.csv ve pipeline_manifest.json bulunmalı. Orijinal CSV değişmemeli.
9. Bir adım ekleyip sil; çalıştırmadan önce eski sonuç dışa aktarılamamalı. Yeniden çalıştırınca aynı yapılandırmada aynı sonuç.
10. Grup Site ve ordered mod ile çalıştırmayı dene: bölümler arası grup çakışması nedeniyle hata göstermeli. Hata halinde eski sonuç aktarılamamalı.
11. DATA_HUB_DEMO.csv yükle: önceki ön işleme planı ve sonucu temizlenmeli; Data Hub ve bilimsel analiz regresyonu kontrol et.
12. TR/EN, açık/koyu, Aurora ON/OFF, grafik büyütme/PNG, normal kapanış.
