# HF11-C2 fiziksel kabul — Windows

1. ZIP SHA-256 doğrula; yeni klasöre aç; INSTALL.bat çalıştır.
2. TEST_HF11_C2.bat ile hedefli testleri ve gerçek QML smoke çalıştır.
3. START_QML.bat; DATA_HUB_DEMO.csv yükle (6 satır, 5 sütun, 1 eksik hücre, 1 tekrar).
4. Sol menü Data Analysis / Veri Analizi veya Data Hub'daki Statistics / İstatistik ile aç.
5. A=Temperature, B=Power seç, Calculate/Hesapla. Sonuç etiketi Temperature / Power olmalı. 5 sonlu gözlem, eksik 1; Pearson yaklaşık 0.944796, Spearman 1.
6. Sekmeleri sırayla aç, aşağı kaydırarak grafikleri kontrol et.
7. Smart Advisor: eksik hücre ve tekrar önerilerini gör. Report/Rapor: rapor metni ve Copy düğmesi; Not Defteri'ne yapıştırarak doğrula.
8. Light/Dark, TR/EN ve Aurora ON/OFF; Data Hub'a geri dön, önceki filtre/sıralama/kopyalama/dışa aktarma fonksiyonlarını doğrula.
9. DATA_HUB_LARGE_DEMO.csv yükle, yeni analiz yap, sonuçların önceki dosyadan gelmediğini doğrula. CSV kaynak dosyaları değişmemeli.
10. Normal kapat. Sonuçları aşağıdaki biçimde bildir.

- PASS/FAIL: Uygulama açılıyor.
- PASS/FAIL: Dashboard içinde 8 sekme, popup yok.
- PASS/FAIL: Değişken seçimi ve Hesapla.
- PASS/FAIL: Genel bakış / betimsel KPI ve grafikler.
- PASS/FAIL: Histogram, KDE, ECDF, Q-Q.
- PASS/FAIL: Pearson/Spearman, saçılım, ısı haritası.
- PASS/FAIL: IQR, z-skoru ve aykırı grafik.
- PASS/FAIL: Veri kalite grafikleri.
- PASS/FAIL: Smart Advisor önerileri görünür.
- PASS/FAIL: Rapor metni görünür ve Not Defteri'ne kopyalanır.
- PASS/FAIL: TR/EN, açık/koyu ve Aurora ON/OFF.
- PASS/FAIL: HF11-B Data Hub işlevleri korunmuş.
- PASS/FAIL: Yeni CSV analizinde eski sonuç yok.
- PASS/FAIL: Uygulama normal kapanıyor.
- Tasarım koyu: /10; açık: /10; Notlar:
