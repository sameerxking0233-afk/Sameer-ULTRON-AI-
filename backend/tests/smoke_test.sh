#!/data/data/com.termux/files/usr/bin/bash

cd "$(dirname "$0")/.." || exit 1

set -e
set +x

if [ ! -f .env ]; then
    echo "❌ .env फाइल नहीं मिली"
    exit 1
fi

TOKEN=$(python3 - <<'PY'
from pathlib import Path
for line in Path(".env").read_text().splitlines():
    if line.startswith("ULTRON_APP_TOKEN="):
        print(line.split("=", 1)[1].strip())
        break
PY
)

if [ -z "$TOKEN" ]; then
    echo "❌ ULTRON_APP_TOKEN खाली या मौजूद नहीं है"
    exit 1
fi

B="http://127.0.0.1:8000"
H="X-ULTRON-Token: $TOKEN"
J="Content-Type: application/json"

echo "🔐 Token सुरक्षित रूप से लोड हुआ"

echo "== 1. Health =="
curl -sS "$B/api/health"
echo

echo "== 2. No-token security check =="
curl -sS -o /dev/null -w "HTTP %{http_code}\n" "$B/api/memory"

echo "== 3. Status =="
curl -sS -H "$H" "$B/api/status"
echo

echo "== 4. Intent =="
curl -sS -H "$H" -H "$J" \
-d '{"text":"YouTube खोलो"}' "$B/api/intent"
echo

echo "== 5. Chat =="
curl -sS -H "$H" -H "$J" \
-d '{"text":"हेलो ULTRON, कैसे हो?","session_id":"test"}' "$B/api/chat"
echo

echo "== 6. TTS =="
curl -sS -H "$H" -H "$J" \
-d '{"text":"नमस्ते, मैं ULTRON हूँ।"}' \
-o /data/data/com.termux/files/home/ultron_test.mp3 \
-w "HTTP %{http_code}, %{size_download} bytes\n" "$B/api/tts"

echo "== 7. Memory =="
curl -sS -H "$H" "$B/api/memory?session_id=test"
echo

unset TOKEN H
echo "✅ सभी टेस्ट अनुरोध पूरे हुए"
