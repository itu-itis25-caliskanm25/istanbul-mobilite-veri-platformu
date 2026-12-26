"""Bir SQL dosyasını AI ajanının kimliğiyle çalıştırır. ajan.sh çalıştırır; tek başına çalıştırılmaz.

Ajanın kimliği hazırlıkta açılır ve yalnızca gold katmanını okuyabilir. Dosyadaki her sorgu ayrı çalışır: bir sorgu
okuma izni olmayan bir tabloya dokunursa katalog isteği reddeder, betik ERİŞİM YOK yazar ve sonraki sorguya geçer.
Her sorgunun başlığı, dosyada sorgudan hemen önce gelen yorum satırıdır.
"""
import re
import sys
from pathlib import Path

import duckdb

KOK = Path(__file__).resolve().parents[2]
BAGLANTI = KOK / ".lab" / "ajan_baglan.sql"


def sorgular(metin):
    """(başlık, sorgu, satır no) üçlüleri. Sorgu, ; ile biten satırda biter."""
    sonuc, parca, baslik, bas = [], [], "", 0
    for no, satir in enumerate(metin.splitlines(), 1):
        sade = satir.strip()
        if not parca and sade.startswith("--"):
            baslik = sade.lstrip("- ").strip()
            continue
        if not parca and not sade:
            continue
        if not parca:
            bas = no
        parca.append(satir)
        if sade.split("--")[0].rstrip().endswith(";"):
            sonuc.append((baslik, "\n".join(parca), bas))
            parca, baslik = [], ""
    return sonuc


def main():
    if len(sys.argv) != 2:
        print("Kullanım: bash oturumlar/08/ajan.sh bulut/u8_4_ajan.sql")
        sys.exit(2)
    dosya = KOK / sys.argv[1]
    if not dosya.exists():
        print(f"EKSİK: {sys.argv[1]} bulunamadı. Komut depo kökünde çalışır.")
        sys.exit(1)
    if not BAGLANTI.exists():
        print("EKSİK: ajanın bağlantısı yok. Önce komut terminalinde: bash oturumlar/08/hazirlik.sh")
        sys.exit(1)
    metin = dosya.read_text(encoding="utf-8")
    for no, satir in enumerate(metin.splitlines(), 1):
        if "___" in satir.split("--")[0]:
            print(f"EKSİK: {sys.argv[1]} dosyasının {no}. satırında doldurulmamış boşluk (___) var. "
                  f"Boşluğu doldurun, dosyayı kaydedin (Ctrl+S) ve komutu yeniden çalıştırın.")
            sys.exit(1)

    b = duckdb.connect()
    b.execute(BAGLANTI.read_text(encoding="utf-8"))
    print("AI ajanının kimliğiyle çalışıyor: yalnızca gold katmanı okunabilir.\n")
    for baslik, sorgu, bas in sorgular(metin):
        print(baslik or f"{bas}. satırdaki sorgu")
        try:
            b.sql(sorgu).show()
        except Exception as e:
            mesaj = str(e)
            if "Forbidden" in mesaj or "not authorized" in mesaj:
                tablolar = sorted(set(re.findall(r"lake\.\w+\.\w+", sorgu)))
                print(f"ERİŞİM YOK: ajanın kimliği {', '.join(tablolar)} tablosunu okuyamaz. "
                      f"Katalog isteği reddetti (403 Forbidden).")
            else:
                ilk = next((s.strip() for s in mesaj.splitlines() if s.strip()), type(e).__name__)
                print(f"HATA ({sys.argv[1]}, {bas}. satır): {ilk[:300]}")
        print()


if __name__ == "__main__":
    main()
