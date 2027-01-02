#!/bin/bash
# Panel | önizleme: panel/site klasörünü yalnızca sizin göreceğiniz bir adreste açar. Depo kökünde: bash panel/onizle.sh
# Sayfa değişince sekmeyi yenilemek (F5) yeterlidir. Önizleme arka planda çalışır; Codespace durunca kapanır.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
PY=/opt/lab/venv/bin/python
[ -x "${PY}" ] || PY=python3
if ! curl -sf -o /dev/null --max-time 2 http://localhost:8000/index.html; then
    setsid nohup "${PY}" - > /dev/null 2>&1 <<'PYTHON' &
import functools
import http.server


class Sayfa(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")    # F5 her zaman son kaydı getirir
        super().end_headers()


http.server.ThreadingHTTPServer(("", 8000), functools.partial(Sayfa, directory="panel/site")).serve_forever()
PYTHON
    for _ in $(seq 1 10); do curl -sf -o /dev/null http://localhost:8000/index.html && break; sleep 0.5; done
fi
curl -sf -o /dev/null http://localhost:8000/index.html || { echo "EKSİK: önizleme açılamadı. Bu satırı sohbete kopyalayın."; exit 1; }
if [ -n "${CODESPACE_NAME:-}" ]; then
    ADRES="https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}/"
else
    ADRES="http://localhost:8000/"
fi
echo "HAZIR: panelin önizlemesi ${ADRES}"
echo "Bağlantı Ctrl tuşu basılıyken tıklanır (Mac'te Cmd). Sayfayı her kaydedişten sonra sekme F5 ile yenilenir."
