# S001B-03-A — Windows fiziksel kabul
INSTALL.bat → TEST_S001B_03_A.bat → START_QML.bat.
Aşağıdaki iki demo orijinalinde değişiklik yapmayın.

## Regresyon
1. Veri Merkezi → MODEL_REGRESSION_DEMO.csv (160 satır / 4 sütun).
2. Ön İşleme → Hedef Power; rastgele ayrım; %70 eğitim %15 doğrulama. Grup yok. Pipeline sekmesinde Temperature için Medyan, ardından Temperature, Irradiance ve WindSpeed için Standard scaling ekleyin. Akışı çalıştırın. Beklenen 112 / 24 / 24.
3. Model Seçimi (sol menü) → Yapılandırma; Regresyon / Linear Regression / Holdout / Seed 42. Eğit ve değerlendir. Beklenen 24 doğrulama tahmini, yüksek R² (demo sentetiktir, kesin skor verisi değişirse farklıdır). Metrikler ve Grafikler sekmesi.
4. K-Fold / 4 fold ile yeniden çalıştırın. Doğrulama sekmesinde 4 fold, 112 toplam değerlendirme tahmini, test kullanılmadı. Fold fit hash'leri ve metrikler.
5. Ridge / Lasso / ElasticNet deneyin (alpha 0.01 önerilir). Deneyler sekmesinden eski deneyi açın.
6. Grafikler: Gerçek vs Tahmin, Residual, histogram, Q-Q; hover, büyüt, PNG. Rapor sekmesinde kopyala ve ZIP aktar. ZIP içinde experiment_manifest.json, predictions.csv, scientific_charts.json.
7. Bağımsız test seçeneği için onay yokken başlatılamıyor. Final değerlendirme için açık onay verin; 24 test tahmini, test kullanıldığı belirtilir.

## Sınıflandırma
8. MODEL_CLASSIFICATION_DEMO.csv yükleyin (160 satır / 4 sütun), önceki deneyler sıfırlanır.
9. Ön İşleme: Class hedef, Stratified split, %70/%15; Signal, Noise, Frequency Standard scaling, akışı çalıştır.
10. Model Seçimi: Binary classification / Logistic Regression / Stratified K-Fold / 4 fold, seed 42. Accuracy, balanced accuracy, F1, ROC-AUC, PR-AUC, MCC, Kappa, LogLoss, Brier; pozitif etiket Normal. Grafikler: normalized/raw confusion, ROC, PR. KNN (k=5) ve Decision Tree (depth=5) ayrıca denenebilir.
11. Açık/koyu, Aurora ON/OFF, sekmeleri ve büyütme kontrol edin. Önceki S001B-02-C modüllerini kontrol edin. Uygulamayı normal kapatın.
12. Sonuçlarınızı PASS/FAIL olarak bildirin. Bu kaynak adaydır, Windows kabulü ve nihai ürün onayı değildir.
