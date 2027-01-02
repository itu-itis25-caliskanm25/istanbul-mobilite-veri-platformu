"""Platformun iki vitrinini yazar: deponun ilk sayfası (README.md) ve panelin künyesi (panel/site/kunye.json).
Çalıştıran: bash oturumlar/10/vitrin.sh"""
import json
import re
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
README = KOK / "README.md"
KUNYE = KOK / "panel/site/kunye.json"
CEVAPLAR = KOK / ".lab/vitrin.json"
SORULAR = [    # alan, soru, örnek, en az kaç harf
    ("ad", "Adınız ve soyadınız.", "Panelde ve README'de görünür.", 3),
    ("unvan", "Unvanınız ya da ne üzerine çalıştığınız.", "Örnek: Veri Analisti. Öğrenciyseniz: Bilgisayar Mühendisliği Öğrencisi.", 3),
    ("linkedin", "LinkedIn profilinizin adresi.", "Yoksa boş bırakıp Enter'a basın.", 0),
    ("cumle", "Platformunuz ne işe yarıyor? Tek cümle, araç adı yazmadan.",
     "Örnek: İstanbul'da hangi hattın, hangi köprünün ne zaman yoğun olduğunu herkesin sorabileceği bir panelde gösteriyor.", 20),
    ("hata", "Sizi en çok uğraştıran sorun ve çözümü. Bir iki cümle.",
     "Örnek: Yolculuk tablosu hata vermeden yanlış kolonu topluyordu. Test iki sayının farkını gösterdi, doğru kolonla düzelttim.", 40),
    ("karar", "Bu platformda verdiğiniz bir karar ve nedeni. Bir iki cümle.",
     "Örnek: Köprü raporunu saate değil silver tablosuna bağladım, çünkü gece geç biterse rapor eksik kurulurdu.", 40),
]
MIMARI = """```mermaid
flowchart LR
    A["Aylık dosyalar<br>toplu ulaşım, trafik"] --> B[("Bronze<br>geldiği gibi")]
    G1["Gece gelen veri<br>API ve üç dosya"] --> B
    B --> K{"Kalite<br>sayılar tutuyor mu?"}
    K --> S[("Silver<br>temiz, tekil")]
    S --> G[("Gold<br>sorulara hazır")]
    G --> D{"Denetim<br>testler, GitHub Actions"}
    D --> W["Canlı panel<br>GitHub Pages"]
    K -. "sayı tutmazsa" .-> U["Telegram uyarısı<br>ve runbook"]
```"""


def sayi(n):
    return f"{n:,}".replace(",", ".")


if not (KOK / "panel/site/veri/teknik.json").exists():
    print("EKSİK: panelin verisi yok. Önce bash panel/veri.sh çalışır.")
    sys.exit(1)
adres = subprocess.run(["git", "config", "--get", "remote.origin.url"], cwd=KOK, capture_output=True, text=True).stdout
m = re.search(r"github\.com[:/]([^/]+)/(.+?)(?:\.git)?\s*$", adres)
if not m:
    print("EKSİK: deponun GitHub adresi bulunamadı.")
    sys.exit(1)
kullanici, depo = m.groups()

kunye = json.loads(KUNYE.read_text(encoding="utf-8")) if KUNYE.exists() else {}
onceki = {**{a: d for a, d in kunye.items() if d and d != "Ad Soyad"}, **(json.loads(CEVAPLAR.read_text(encoding="utf-8")) if CEVAPLAR.exists() else {})}
cevaplar = {}
print("Altı kısa soruya kendi cümlelerinizle cevap verin; her cevaptan sonra Enter.\n")
for no, (ad, soru, ornek, enaz) in enumerate(SORULAR, 1):
    print(f"{no}. {soru}")
    print(f"   {'Şu anki cevabınız: ' + onceki[ad] + '  (Enter: aynı kalsın)' if onceki.get(ad) else ornek}")
    while True:
        cevap = input("   > ").strip() or onceki.get(ad, "")
        if ad == "linkedin" and cevap and not re.match(r"https?://", cevap):
            cevap = "https://" + cevap
        if len(cevap) >= enaz:
            break
        print("   Cevap çok kısa; bir cümle yazın." if enaz > 10 else "   Bu alan boş kalamaz.")
    cevaplar[ad] = cevap
    print()
CEVAPLAR.write_text(json.dumps(cevaplar, ensure_ascii=False, indent=2), encoding="utf-8")
KUNYE.write_text(json.dumps({"ad": cevaplar["ad"], "unvan": cevaplar["unvan"], "linkedin": cevaplar["linkedin"], "github": f"https://github.com/{kullanici}/{depo}",
                             "hata": cevaplar["hata"], "karar": cevaplar["karar"]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

t = json.loads((KOK / "panel/site/veri/teknik.json").read_text(encoding="utf-8"))
eski = README.read_text(encoding="utf-8") if README.exists() else ""
if re.search(r"^## Ortamın kurulması", eski, re.I | re.M):    # lab'ın README'si silinmez, lab klasörüne taşınır
    (KOK / "lab/KURULUM.md").write_text(eski, encoding="utf-8")

hat = f"https://github.com/{kullanici}/{depo}/actions/workflows/yayin.yml"
panel = f"https://{kullanici.lower()}.github.io/{depo}/"
akis = "| Olay akışı | Apache Kafka, Spark Structured Streaming |\n" if (KOK / "akis").is_dir() else ""    # akış uygulamaları depodaysa
kisi = f"[{cevaplar['ad']}]({cevaplar['linkedin']})" if cevaplar["linkedin"] else cevaplar["ad"]
README.write_text(f"""# İstanbul Mobilite Veri Platformu

[![Yayın]({hat}/badge.svg)]({hat})

{cevaplar['cumle']}

**Canlı panel:** {panel}

Hazırlayan: {kisi}, {cevaplar['unvan']}

## Neler Var

- Ocak-Mart 2024'ün {sayi(t['toplam']['panelde'])} yolculuğu ve 2024'ün {sayi(t['ham']['trafik'])} trafik ölçümü: hat hat, istasyon istasyon, köprü köprü, saat saat.
- Herkesin kullanabileceği bir panel: hattınızı ya da köprünüzü seçip sakin saatini bulabilir, veri setlerini indirebilirsiniz.
- Gece zinciri: o gecenin verisini alıyor, sınıyor, raporları kuruyor ve paneli yeniden yazıyor. Yedi gecenin kaydıyla çalıştırıldı.
- Panelin tablolarında {len(t['testler'])} test. Dosyalardaki yolculuk sayısı ile paneldeki sayı tutmazsa panel yayına çıkmıyor.
- Zincir durunca telefona gelen uyarı ve ne yapılacağını yazan bir [runbook](RUNBOOK.md).

## Mimari

{MIMARI}

Tabloların tek tek yolu panelin [Nasıl Yapıldı]({panel}nasil.html#mimari) sayfasında.

| Katman | Araç |
|---|---|
| Depolama | Apache Iceberg tabloları, Apache Polaris kataloğu |
| İşleme | DuckDB, dbt, Apache Spark |
{akis}| Orkestrasyon | Apache Airflow 3 |
| Denetim ve yayın | dbt testleri, GitHub Actions, GitHub Pages |

## Beni En Çok Uğraştıran

{cevaplar['hata']}

## Verdiğim Bir Karar

{cevaplar['karar']}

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
""", encoding="utf-8")
print("HAZIR: README.md ve panelin künyesi yazıldı.")
print("Künyeniz panelin ilk ekranında ve Nasıl Yapıldı sayfasında görünür: bash panel/onizle.sh")
print(f"Gönderdikten sonra vitrininiz: https://github.com/{kullanici}/{depo}")
