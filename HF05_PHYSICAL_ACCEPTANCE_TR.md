# S001B-03-E02-HF05 — Windows fiziksel kabul
Bu liste otomatik testlerden bağımsızdır. Her satırı PASS / FAIL / NOT RUN olarak
işaretleyin. Otomatik aşamalar PASS olmadan fiziksel kabul final sayılmaz.

## A. Açılış ve tasarım
- EXE manuel QML/DLL kopyalamadan açılıyor.
- Başlık ve alt köşede HF05-CANDIDATE aşaması görünüyor.
- AURORA, ikonlar, Dark/Light ve Türkçe/İngilizce korunmuş.
- 1440×900 ve daha küçük pencere boyutunda sidebar kaydırma ve menüler kullanılabilir.

## B. Veri ve model iş akışı
- Data Hub CSV yükleme ve Scientific Analysis çalışıyor.
- Target, Feature, Timestamp, Group ve Identifier ayrı Target & Feature Selection bölümünde.
- Preprocessing yalnız ön işleme ve veri ayrımını içeriyor; veri rollerini tekrar seçtirmiyor.
- Rol değişiklikleri diğer bölümlerde doğru görülüyor.
- Model Selection: tekli/çoklu model seçimi, metrikler, hiperparametreler.
- Training: eğitim, doğrulama, seed ve performans sonuçları.
- Model/Arena/DNN/CNN açılır menüleri ve geçişleri çalışıyor.

## C. Bilimsel motor ve rapor
- Klasik ML regresyon ve sınıflandırma tamamlanıyor (MODEL_*_DEMO.csv).
- DNN regresyon/sınıflandırma; katman ayarları ve eğitim grafikleri çalışıyor.
- CNN regresyon/sınıflandırma (CNN_*_DEMO.csv, Target hedef, Timestamp zaman damgası, Sensor_A/Sensor_B girdiler).
- CNN bağımsız test onayı olmadan çalışmıyor.
- Model Arena ve Sequence Arena karşılaştırması çalışıyor.
- Veri rolü/seed/parametre değişiminde eski sonuç STALE; eski rapor aktarılamıyor.
- Scientific Analysis değişken değiştiğinde eski grafik/rapor aktarımı engelleniyor; yeniden hesaplama sonrası çalışıyor.
- Güncel bilimsel grafik PNG, model ZIP, karşılaştırma JSON/CSV/XLSX, CNN JSON/Arena CSV aktarılabiliyor.
- Uygulama normal kapanıyor.

## D. Kanıt
Otomatik kabulün ürettiği X_TRUST_E02_HF05_*_EVIDENCE.zip dosyasını ve yukarıdaki
PASS/FAIL/NOT RUN listesini gönderin. Ekran hatası varsa ekran görüntüsü ekleyin.
EXE klasöründeki _internal dizinini silmeyin, EXE'yi tek başına taşımayın.
