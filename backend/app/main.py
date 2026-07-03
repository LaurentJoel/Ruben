import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.database import AsyncSessionLocal
from app.services.cloud_clients import embedding_client
from app.repositories.knowledge_repo import KnowledgeRepository
from app.routers import session, discussions, chat, auth, webhook, ets, admin

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("ruben")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        async with AsyncSessionLocal() as db:
            await KnowledgeRepository(db, embedding_client).ensure_seed()
    except Exception as exc:  # noqa: BLE001
        log.warning("Amorçage base de connaissance ignoré : %s", exc)
    yield


app = FastAPI(title="RUBEN Cloud API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

for r in (session, discussions, chat, auth, webhook, ets, admin):
    app.include_router(r.router)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.error("Erreur non gérée : %s", exc)
    return JSONResponse(status_code=500,
                        content={"error": "INTERNAL_ERROR",
                                 "message": "Une erreur interne s'est produite."})


@app.get("/health")
async def health():
    return {"status": "ok"}
