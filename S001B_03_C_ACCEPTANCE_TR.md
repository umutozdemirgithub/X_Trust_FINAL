# S001B-03-C fiziksel kabul — Windows

Python 3.11 x64 gereklidir. ZIP'i yeni bir klasöre açın. INSTALL.bat, TEST_S001B_03_C.bat, START_QML.bat sırasıyla çalıştırın. 133 test ve dokuz QML smoke kontrolünün başarılı olmasını bekleyin. Önceki klasörü silmeyin. Kurulum için internet gerekir (ek Windows wheel toplamı yaklaşık 208 MiB).

1. Uygulama sorunsuz açılıyor.
2. AURORA Ultra HD görünümü korunuyor, açık/koyu tema ve Aurora ON/OFF çalışıyor.
3. Regresyon demo CSV yükleniyor; ön işleme hedef Power, median ve standardizasyon, 70/15/15 ayrımı çalışıyor.
4. Model Seçimi > Regresyon 16 algoritma gösteriyor.
5. XGBoost, LightGBM ve CatBoost regresyon modellerini ayrı ayrı seçip K-Fold (3 veya 4) ile çalıştırın. Her biri için gerçek tahmin, RMSE, MAE ve R² kontrol edin.
6. Sınıflandırma demo CSV yükleyin; hedef Class (CSV'nin son sütunu), stratified split seçin, üç tahmin edici standardizasyonu uygulayın.
7. İkili sınıflandırmada 13 algoritma listeleniyor.
8. XGBoost, LightGBM ve CatBoost sınıflandırıcılarını ayrı ayrı Stratified K-Fold ile çalıştırın. Accuracy/F1, ROC, PR, Log Loss, Brier Score, sınıf etiketleri ve Confusion Matrix kontrol edin.
9. Dinamik hiperparametre alanları, ağaç sayısı 12, öğrenme hızı, derinlik ve model bazlı ayarlar çalışıyor.
10. LightGBM için max_depth=2, num_leaves=15 geçersiz; eğitim butonu engellenir. Varsayılanları geri yükleyin.
11. Grafikler sekmesinde boosting eğitim kaybı (RMSE veya Log Loss, yalnızca eğitim verisi, ortak iterasyonlar) ve native özellik önemi, süre grafikleri çalışıyor.
12. Eğitim kaybı grafiği büyütme, PNG dışa aktarma çalışıyor.
13. Bilimsel rapor, deney ZIP, sürüm bilgileri ve per-fold eğitim kaybı manifestte mevcut.
14. Bağımsız test değerlendirmesi açık onay gerektiriyor; normal CV test kullanmıyor.
15. Laptop pencere boyutlandırma, TR/EN çalışıyor.
16. Qt native style customization uyarısı çıkmıyor (PowerShell).
17. Pytest otomatik geçici klasör yönetimi çalışıyor; varsayılan Temp izin hatası yok.
18. S001B-03-B özelliklerinde regresyon yok; orijinal CSV değişmiyor; normal kapanış.
Koyu tema: /10
Açık tema: /10
Bilimsel grafikler: /10
Notlar:
