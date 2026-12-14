import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .api.routes import router, memory
from .core.logging_setup import setup_logging

setup_logging()
log = logging.getLogger("ultron")

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    memory.close()


app = FastAPI(
    title="ULTRON AI Backend",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(router)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.error("Unhandled error on %s: %s", request.url.path, type(exc).__name__)
    return JSONResponse({"detail": "Internal server error"}, status_code=500)
