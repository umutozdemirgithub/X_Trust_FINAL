# S001B-02-B — Windows fiziksel kabul
1. ZIP yeni klasöre aç; INSTALL.bat, TEST_S001B_02_B.bat ve START_QML.bat çalıştır.
2. ADVANCED_PREPROCESSING_DEMO.csv yükle: 60 satır, 6 sütun. Ön İşleme bölümünde hedef Class; grup Yok; Gruplu tabakalı; seed 42; %70/%15/%15; tekrar kaldırma kapalı.
3. İşlem akışında sırasıyla: Positive → KNN, yardımcı Predictor, k=5; Positive → Box-Cox; Signed → Yeo-Johnson. Çalıştır.
4. Beklenen gerçekleşen bölümler: 40/10/10; her kümede A/B eşit (20/20, 5/5, 5/5). Tam oran yerine sınıf grupları korunur. Denetim: KNN 35 train donör; Box-Cox lambda 0.9, Yeo-Johnson lambda 1.1; cross_partition_raw_groups=0; target korunur.
5. Önizlemede önce/sonra tablo, eğitim histogramları ve box plot, grafik değerleri ve PNG; denetimde sınıf sayıları, boş hücre grafiği ve Smart Advisor.
6. İşlem akışında taslağı JSON kaydet; temizle; JSON taslak aç; aynı ayarlar/3 adım geri gelmeli. Yeniden çalıştır: aynı sonuç. ZIP dışa aktar, 5 dosya ve manifest kontrolü.
7. Akışı temizle, ayrım modunu mevcut satır sırası olarak değiştir. Gap → Forward fill; çalıştır (bölüm başlangıcında geçmiş değer olmayabilir). Akışı temizle ve Gap → Backward fill; çalıştır, gelecek değer uyarısını denetimde gör. Aynı şekilde Linear interpolation. Sıralı işlemler yalnızca bölüm/grup içinde; geleceği kullanan yöntemler tahmin için uygun değildir.
8. Ayrımı gruplu rastgeleye al; interpolasyonu çalıştır, hata bekle. Önceki sonuç aktarılamamalı.
9. SCIENTIFIC_VISUAL_DEMO.csv aç; eski taslak temizlenmeli; A testi (Power, median/standard/one-hot), bilimsel analiz ve veri merkezi regresyonu, TR/EN, açık/koyu, Aurora, normal kapanış.
