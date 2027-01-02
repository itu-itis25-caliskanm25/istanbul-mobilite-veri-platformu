# Runbook: Platform Durunca Ne Yapılır

Runbook, uyarı geldiğinde platformu ilk kez gören birinin bile izleyebileceği adımları yazar. Uyarı mesajının son satırı hangi satıra bakılacağını söyler.

| No | Uyarıda yazan | Ne oldu | Yapılacak iş | Yapılmayacak iş |
|---|---|---|---|---|
| 1 | `503 Service Unavailable` ya da `504 Gateway Timeout` | Veri kaynağı cevap vermedi. Platform üç kez denedi ve durdu. Raporlar eksik veriyle kurulmadı. | Airflow'da o çalıştırma açılır, Temizle ve "Sadece başarısız görevleri temizle" seçilir. Yalnızca inmeyen parça yeniden iner, zincir kaldığı yerden devam eder. | Zincir baştan çalıştırılmaz: inen parçalar boşuna yeniden iner. |
| 2 | `Eksik veriyle devam edilmez` | Bronze'daki satır sayısı kaynağın bildirdiği toplamı tutmuyor. | `kalite` görevinin günlüğünde iki sayı okunur. Eksik olan parça bulunur, o parçanın indirme görevi temizlenir. | `kalite` görevi başarılı diye işaretlenmez: rapor eksik kurulur. |
| 3 | `409` ya da `CommitFailed` | İki görev aynı anda aynı tabloya yazdı. | Görev temizlenir; ikinci denemede yazar. | Tablo silinmez. |
| 4 | `Denetim geçmedi` ya da `dbt testi geçmedi` | Kod, tablo ya da panel denetimden geçmedi. Yayındaki panel eski haliyle duruyor. | Komut terminalinde `bash panel/denetle.sh` çalıştırılır. HATA satırının altı dosyayı ve nedeni yazar. | Denetim kapatılmaz. |
| 5 | Diğer | Bu listede olmayan bir hata. | Görevin Günlükler sekmesindeki son satırlar okunur. Çözüm bulununca bu tabloya yeni bir satır yazılır. | Aynı görev nedeni okunmadan tekrar tekrar temizlenmez. |
