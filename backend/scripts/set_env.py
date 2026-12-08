import getpass, pathlib, secrets, sys

env = pathlib.Path(__file__).resolve().parents[1] / ".env"
if not env.exists():
    env.write_text((env.parent / ".env.example").read_text())
lines = env.read_text().splitlines()
SECRET = {"XAI_API_KEY", "ELEVENLABS_API_KEY"}


def setv(k, v):
    for i, l in enumerate(lines):
        if l.startswith(k + "="):
            lines[i] = f"{k}={v}"
            return
    lines.append(f"{k}={v}")


for k in sys.argv[1:]:
    if k == "ULTRON_APP_TOKEN":
        v = secrets.token_urlsafe(32)
        print("Generated ULTRON_APP_TOKEN (save it for the Android app):", v)
    elif k in SECRET:
        v = getpass.getpass(f"{k} (hidden): ").strip()
    else:
        v = input(f"{k}: ").strip()
    if v:
        setv(k, v)
env.write_text("\n".join(lines) + "\n")
print("Saved to", env)
