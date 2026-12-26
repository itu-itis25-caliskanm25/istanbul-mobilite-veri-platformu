# Uygulama 1 | AI Asistanının Taşıma Önerisi

**Hazırlanmış örnek.** Bu tablo eğitim için yazıldı; gerçek bir AI asistanının çıktısı değildir. Bir asistana "Lab'daki platformu AWS'ye taşıyacağız, her parça için bir servis öner" dendiğinde gelebilecek türden bir cevaptır.

| No | Lab'daki parça | Önerilen AWS servisi | Asistanın gerekçesi |
|---|---|---|---|
| 1 | `lakehouse` klasörü: tabloların Parquet ve metadata dosyaları | Amazon EBS: sunucuya takılan disk | Lab'da veri makinenin diskinde duruyor. Bulutta da işi çalıştıran sunucunun diskinde durursa en hızlı okunur. |
| 2 | Polaris kataloğu | AWS Glue Data Catalog | Tabloların adını, şemasını ve son metadata dosyasının adresini tutar; Iceberg tablolarını tanır. |
| 3 | DuckDB | Amazon Athena | Tabloları SQL ile sorgular; sorgunun okuduğu veri kadar ödenir. |
| 4 | Spark | Amazon EMR | Büyük işleri birçok makineye dağıtır; iş bitince küme kapatılabilir. |
| 5 | Kafka | Amazon SQS | İkisi de mesaj taşır. SQS'te işlenen mesaj silinir, yer kaplamaz; daha ucuzdur. |
| 6 | Iceberg tabloları | Tablolar Amazon Redshift'e yüklenir | Iceberg tablolarını yalnızca Spark okuyabilir. Rapor ekibi SQL'le sorgulayacağı için tablolar ambara taşınmalıdır. |

## Göreviniz

Üç satır yanlış. Her biri için:

1. Satırın numarası.
2. Gerekçedeki yanlış: lab'da gördüğünüz ya da bugün anlatılan bir bilgiyle.
3. Doğru servis ya da doğru yol.

Bir iddiayı lab'da sınayabilirsiniz. DuckDB terminalinde:

```
SELECT count(*) FROM lake.bronze.kart_gecis;
```

Bu tablo bir Iceberg tablosu ve sorguyu çalıştıran Spark değil, DuckDB.
