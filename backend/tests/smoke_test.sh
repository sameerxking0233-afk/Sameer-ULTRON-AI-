#!/data/data/com.termux/files/usr/bin/bash
cd "$(dirname "$0")/.."
TOKEN=$(grep '^ULTRON_APP_TOKEN=' .env | cut -d= -f2-)
B=http://127.0.0.1:8000
H="X-ULTRON-Token: $TOKEN"
J="Content-Type: application/json"

echo "== 1. health (no auth)";            curl -s $B/api/health; echo
echo "== 2. no token (expect 401)";       curl -s -o /dev/null -w "%{http_code}\n" $B/api/memory
echo "== 3. status (Grok + ElevenLabs)";  curl -s -H "$H" $B/api/status; echo
echo "== 4. intent";                      curl -s -H "$H" -H "$J" -d '{"text":"YouTube खोलो"}' $B/api/intent; echo
echo "== 5. chat (needs GROK_MODEL)";     curl -s -H "$H" -H "$J" -d '{"text":"हेलो ULTRON, कैसे हो?","session_id":"test"}' $B/api/chat; echo
echo "== 6. tts -> mp3";                  curl -s -H "$H" -H "$J" -d '{"text":"नमस्ते सर, मैं ULTRON हूँ।"}' -o /data/data/com.termux/files/home/ultron_test.mp3 -w "HTTP %{http_code}, %{size_download} bytes\n" $B/api/tts
echo "== 7. memory";                      curl -s -H "$H" "$B/api/memory?session_id=test"; echo
