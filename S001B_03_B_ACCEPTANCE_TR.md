# Windows / laptop fiziksel kabul — S001B-03-B
INSTALL.bat -> TEST_S001B_03_B.bat -> START_QML.bat.
Eski klasörleri değiştirmeyin. Demo CSV dosyaları önceki paketle aynıdır.

## Regresyon
MODEL_REGRESSION_DEMO.csv -> Ön İşleme -> Power hedef, random, 70/15/15, seed 42. Temperature medyan, Temperature/Irradiance/WindSpeed standard scaling. Ön işleme çalıştırın (112/24/24).
Model Seçimi -> Regression -> Holdout veya 4-fold K-Fold. SVR, Random Forest, Huber, Quantile, Decision Tree, Extra Trees, Gradient Boosting, Histogram Gradient Boosting, AdaBoost modellerini teker teker çalıştırın.
- SVR: C=100, kernel=linear veya rbf, epsilon=0.1; gamma mode custom ile gamma=0.2 deneyin (linear kernel gamma kullanmaz).
- Random Forest: n_estimators=50, max_depth=5; grafiklerde Native Feature Importance ve fit/predict time.
- Quantile: quantile=0.7; Pinball Loss görünmeli. Huber: epsilon=1.35.
- Hatalı değer (ör. n_estimators=201 veya 1.5) çalıştırma düğmesini engellemeli; Varsayılanlar ile geri dönün.
- K-Fold: test kullanılmadı, fold train-only yeniden fit; deney geçmişi ve raporda yapılandırılmış parametreler.

## Sınıflandırma
MODEL_CLASSIFICATION_DEMO.csv -> Ön İşleme -> Class hedef, stratified 70/15/15; Signal/Noise/Frequency standard scaling.
Model Seçimi -> Binary Classification -> Stratified K-Fold, 4 fold. SVM, Random Forest, Extra Trees, Gradient Boosting, Histogram Gradient Boosting, AdaBoost, Gaussian Naive Bayes modellerini çalıştırın.
- SVM: C=2, kernel=rbf. ROC/PR/Confusion Matrix; Log Loss ve Brier N/A, rapor/CSV karar skoru içerir.
- Forest/Extra Trees: özellik önem grafikleri; HistGradientBoosting için native importance yok.
- GaussianNB: var_smoothing 1e-9, olasılık metrikleri geçerli.
- Bağımsız test seçildiğinde açık onay olmadan çalıştırılamamalı.
- Eski 7 model, tema, Aurora, grafik PNG, rapor kopyalama, deney ZIP, yeni veri ile reset, normal kapanış.
- Laptopta pencere boyutunu küçültün; parametre ve grafik alanlarında kaydırma çalışmalı.
