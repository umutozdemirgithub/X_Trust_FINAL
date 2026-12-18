# S001B-02-C Windows fiziksel kabul
1. Ayrı klasöre aç, INSTALL.bat, TEST_S001B_02_C.bat, START_QML.bat.
2. SCIENTIFIC_PIPELINE_DEMO.csv yükle: 80 satır, 7 sütun. Ön İşleme > Veri ayrımı: hedef Class, grup Yok, Doğrulanmış kronolojik, Timestamp, %70/15/15, seed 42, tekrar kaldırma kapalı.
3. İşlem akışına sırayla X -> KNN, yardımcı Y, ikinci Z, k=5; X -> Standard; Category -> One-Hot. Çalıştır. 56/12/12; KNN 48 donör, X center 15.096714285714286, scale 5.128317858832903; çıktı 10 sütun, Class korunur.
4. Doğrulama lab. > Eğitilmiş JSON kaydet. Yeni dosya adı seç; KNN eğitim donörleri özel kabul edilir.
5. K-Fold 4 ve Stratified K-Fold 4 üret; her fold 42 eğitim/14 doğrulama. Walk-forward 4, Gap 1, Timestamp seç: sırasıyla 11/22/33/44 eğitim ve her fold 11 doğrulama; 56 dış eğitim kaydıyla sınırlı. Son fold planını JSON aktar; fold listesi, kaynak kayıt numaraları ve outer_config kontrolü. Fold'lar yalnız plan; model fit/metric henüz yok.
6. Veri Merkezi'nde SCIENTIFIC_PIPELINE_NEW_DATA.csv yükle (6 satır, 6 sütun, Class yok). Ön İşleme > Doğrulama lab. > JSON uygula → yeni CSV, kayıtlı fitted JSON'u seç, yeni çıktı adı seç. Çıktı 6 satır, 9 sütun; Category__unknown ilk kayıtta 1; yeniden fit yok. Kaynak dosya değişmemeli. Aynı çıktı adına ikinci yazma reddedilmeli. Taslak JSON'u fitted olarak seçmek reddedilmeli.
7. GROUP_VALIDATION_DEMO.csv aç, hedef Class, grup Group, gruplu rastgele, seed 42, %70/15/15; akışı çalıştır, Group K-Fold 4 üret ve planı aktar. Gruplar bir fold'da train/validation arasında bölünmemeli.
8. Denetim risk işaretleri, önce/sonra grafikler ve Smart Advisor; TR/EN, açık/koyu, Aurora; B regresyonu, normal kapanış.
