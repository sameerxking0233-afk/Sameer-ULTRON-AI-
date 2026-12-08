import re

# Allowlist only. Grok output is never executed; this maps the USER's words to known actions.
OPEN_VERBS = ("open", "launch", "start", "खोल", "खोलो", "खोलिए", "चालू", "शुरू", "चला")

# (keywords, action, target, needs_confirmation, label, needs_open_verb)
RULES = [
    (("wifi", "wi-fi", "वाईफाई", "वाई-फाई", "वाई फाई"), "open_settings", "wifi", False, "Wi-Fi settings", True),
    (("bluetooth", "ब्लूटूथ"), "open_settings", "bluetooth", False, "Bluetooth settings", True),
    (("youtube", "यूट्यूब", "यू ट्यूब"), "open_app", "youtube", False, "YouTube", True),
    (("chrome", "क्रोम"), "open_app", "chrome", False, "Chrome", True),
    (("whatsapp", "व्हाट्सएप", "व्हाट्सऐप", "वॉट्सऐप", "वॉट्सएप"), "open_app", "whatsapp", False, "WhatsApp", True),
    (("settings", "सेटिंग"), "open_settings", "main", False, "Settings", True),
    (("battery", "बैटरी"), "read_battery", "", False, "Battery", False),
    (("time", "date", "समय", "टाइम", "तारीख", "तारीख़", "कितने बजे", "दिनांक"), "tell_time", "", False, "Time/Date", False),
    (("alarm", "अलार्म"), "set_alarm", "", True, "Alarm", False),
    (("dialer", "dial", "डायल", "call", "कॉल"), "open_dialer", "", True, "Dialer", False),
    (("sms", "message", "मैसेज", "एसएमएस"), "open_sms", "", True, "SMS", False),
]


def _has(text: str, kw: str) -> bool:
    if kw.isascii():
        return re.search(rf"\b{re.escape(kw)}\b", text) is not None
    return kw in text


class CommandService:
    def parse(self, text: str) -> dict:
        t = text.lower()
        has_verb = any(_has(t, v) for v in OPEN_VERBS)
        for kws, action, target, confirm, label, needs_verb in RULES:
            if any(_has(t, k) for k in kws):
                if needs_verb and not has_verb:
                    continue
                return {"matched": True, "action": action, "target": target,
                        "needs_confirmation": confirm, "label": label}
        return {"matched": False}
