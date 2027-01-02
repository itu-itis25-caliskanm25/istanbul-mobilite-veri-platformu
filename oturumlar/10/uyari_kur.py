"""Telegram uyarı kanalını kurar. Çalıştıran: bash oturumlar/10/uyari_kur.sh"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from getpass import getpass
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
DOSYA = KOK / ".lab/uyari.env"
ADRES = os.environ.get("TELEGRAM_ADRES", "https://api.telegram.org")


def bitir(mesaj):
    print(f"EKSİK: {mesaj}")
    sys.exit(1)


def telegram(anahtar, yontem, **veri):
    istek = urllib.request.Request(f"{ADRES}/bot{anahtar}/{yontem}", data=json.dumps(veri).encode(),
                                   headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(istek, timeout=40) as yanit:
            return json.loads(yanit.read())["result"]
    except urllib.error.HTTPError as hata:
        if hata.code in (401, 404):
            bitir("Telegram bu anahtarı tanımadı. BotFather'ın mesajındaki anahtar baştan sona kopyalanır ve komut "
                  "yeniden çalıştırılır.")
        bitir(f"Telegram {hata.code} hatası döndü. Komut bir dakika sonra yeniden çalıştırılır.")
    except (urllib.error.URLError, OSError):
        bitir("Telegram'a ulaşılamadı. İnternet bağlantısı sınanır ve komut yeniden çalıştırılır.")


def yaz(satirlar):
    DOSYA.parent.mkdir(exist_ok=True)
    DOSYA.write_text("# Uyarı kanalının ayarları. Gizli bilgi taşır, depoya girmez.\n" + "\n".join(satirlar) + "\n",
                     encoding="utf-8")
    DOSYA.chmod(0o600)


print("Uyarı kanalı kuruluyor.\n")
print("BotFather'ın verdiği anahtarı yapıştırıp Enter'a basın. Yapıştırdığınız anahtar ekranda görünmez.")
anahtar = getpass("Anahtar: ").strip()
if not anahtar:
    yaz([])
    print("\nHAZIR: Telegram kurulmadı; uyarılar .lab/uyarilar.log dosyasına yazılacak.")
    print("Son uyarıyı okumak için: tail -8 .lab/uyarilar.log")
    sys.exit(0)
if not re.fullmatch(r"\d{8,10}:[A-Za-z0-9_-]{30,50}", anahtar):
    bitir("Bu bir bot anahtarına benzemiyor. Anahtar rakamlarla başlar, ortasında iki nokta üst üste vardır. "
          "Komut yeniden çalıştırılır.")

bot = telegram(anahtar, "getMe")["username"]
print(f"\nBot bulundu: @{bot}")
print(f"Şimdi Telegram'da botunuzu açın ve ona bir mesaj yazın, örneğin merhaba:  https://t.me/{bot}")
print("Mesajınız bekleniyor", end="", flush=True)

sohbet, son = None, time.time() + 180
while sohbet is None and time.time() < son:
    for olay in telegram(anahtar, "getUpdates", timeout=5, allowed_updates=["message"]):
        if olay.get("message", {}).get("chat", {}).get("type") == "private":
            sohbet = olay["message"]["chat"]
    print(".", end="", flush=True)
    time.sleep(1)
print()
if sohbet is None:
    bitir(f"Üç dakikada mesaj gelmedi. Telegram'da @{bot} açılır, Başlat'a basılır, bir mesaj yazılır ve komut "
          "yeniden çalıştırılır.")

satirlar = [f"TELEGRAM_ANAHTAR={anahtar}", f"TELEGRAM_SOHBET={sohbet['id']}"]
if ADRES != "https://api.telegram.org":
    satirlar.append(f"TELEGRAM_ADRES={ADRES}")
yaz(satirlar)
telegram(anahtar, "sendMessage", chat_id=sohbet["id"], text="Uyarı kanalı kuruldu. Platform bir gece durursa haber "
                                                            "bu sohbete gelecek.")
print(f"Mesajınız geldi, {sohbet.get('first_name', '')}. Telefonunuza bir deneme mesajı gönderildi.\n")
print("HAZIR: anahtar .lab/uyari.env dosyasında. Bu dosya depoya gitmez.")
