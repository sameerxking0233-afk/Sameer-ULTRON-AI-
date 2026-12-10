from fastapi.staticfiles import StaticFiles
from app.main import app

app.mount("/ui", StaticFiles(directory="ui", html=True), name="ui")
