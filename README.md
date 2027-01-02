# İstanbul Mobilite Veri Platformu

[![Yayın](https://github.com/itu-itis25-caliskanm25/istanbul-mobilite-veri-platformu/actions/workflows/yayin.yml/badge.svg)](https://github.com/itu-itis25-caliskanm25/istanbul-mobilite-veri-platformu/actions/workflows/yayin.yml)

İstanbul'daki toplu ulaşım ve trafik verilerini bir araya getirerek yolculuk yoğunluklarını, ulaşım eğilimlerini ve şehir içi hareketliliği analiz etmeyi sağlar.

**Canlı panel:** https://itu-itis25-caliskanm25.github.io/istanbul-mobilite-veri-platformu/

Hazırlayan: [Metehan Çalışkan](https://www.linkedin.com/in/metehan-%C3%A7al%C4%B1%C5%9Fkan/?lipi=urn%3Ali%3Apage%3Ad_flagship3_profile_view_base_contact_details%3BprdTDnv%2BTgyzZUYrrDg6ZA%3D%3D), Bilgisayar Mühendisliği Öğrencisi

## Neler Var

- Ocak-Mart 2024'ün 644.870.949 yolculuğu ve 2024'ün 19.080.773 trafik ölçümü: hat hat, istasyon istasyon, köprü köprü, saat saat.
- Herkesin kullanabileceği bir panel: hattınızı ya da köprünüzü seçip sakin saatini bulabilir, veri setlerini indirebilirsiniz.
- Gece zinciri: o gecenin verisini alıyor, sınıyor, raporları kuruyor ve paneli yeniden yazıyor. Yedi gecenin kaydıyla çalıştırıldı.
- Panelin tablolarında 17 test. Dosyalardaki yolculuk sayısı ile paneldeki sayı tutmazsa panel yayına çıkmıyor.
- Zincir durunca telefona gelen uyarı ve ne yapılacağını yazan bir [runbook](RUNBOOK.md).

## Mimari

```mermaid
flowchart LR
    A["Aylık dosyalar<br>toplu ulaşım, trafik"] --> B[("Bronze<br>geldiği gibi")]
    G1["Gece gelen veri<br>API ve üç dosya"] --> B
    B --> K{"Kalite<br>sayılar tutuyor mu?"}
    K --> S[("Silver<br>temiz, tekil")]
    S --> G[("Gold<br>sorulara hazır")]
    G --> D{"Denetim<br>testler, GitHub Actions"}
    D --> W["Canlı panel<br>GitHub Pages"]
    K -. "sayı tutmazsa" .-> U["Telegram uyarısı<br>ve runbook"]
```

Tabloların tek tek yolu panelin [Nasıl Yapıldı](https://itu-itis25-caliskanm25.github.io/istanbul-mobilite-veri-platformu/nasil.html#mimari) sayfasında.

| Katman | Araç |
|---|---|
| Depolama | Apache Iceberg tabloları, Apache Polaris kataloğu |
| İşleme | DuckDB, dbt, Apache Spark |
| Olay akışı | Apache Kafka, Spark Structured Streaming |
| Orkestrasyon | Apache Airflow 3 |
| Denetim ve yayın | dbt testleri, GitHub Actions, GitHub Pages |

## Beni En Çok Uğraştıran

En çok uğraştıran sorun, farklı kaynaklardan gelen ulaşım verilerini doğru şekilde birleştirip tutarlı hâle getirmekti. Veri modellerini düzelterek, otomatik testler ekleyerek ve hatalı veri akışlarını kontrol ederek bu sorunu çözdüm.

## Verdiğim Bir Karar

Ulaşım verilerini yalnızca toplam değerlerle sunmak yerine hat, istasyon ve saat bazında incelemeye karar verdim. Böylece yolculuk yoğunluklarının hangi bölgelerde ve zamanlarda arttığını kolay bir biçimde gözlemlemeye yardımcı olmayı amaçladım.

## Nereden Başlanır

| Dosya | İçerik |
|---|---|
| [panel/dbt/models](panel/dbt/models) | Panelin tabloları |
| [panel/dbt/tests](panel/dbt/tests) | Testler: yolculuk kayboldu mu, bir gün iki kez mi yüklendi? |
| [dags/platform.py](dags/platform.py) | Gece zincirinin bütünü |
| [panel/site](panel/site) | Panelin sayfaları |
| [.github/workflows/yayin.yml](.github/workflows/yayin.yml) | Denetim ve yayın hattı |
| [lab/KURULUM.md](lab/KURULUM.md) | Ortamın kurulması |

## Veri Ve Lisans

Kaynak: İstanbul Büyükşehir Belediyesi Açık Veri Portalı (data.ibb.gov.tr), İBB Açık Veri Lisansı. Veri eğitim için yeniden düzenlendi.

Bu platform Tech Istanbul Data Engineering Bootcamp'in bitirme projesi olarak kuruldu.
