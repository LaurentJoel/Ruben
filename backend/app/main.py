from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.routers import auth, diagnostic, etablissements, admin, webhook

app = FastAPI(title="RUBEN API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(diagnostic.router)
app.include_router(etablissements.router)
app.include_router(admin.router)
app.include_router(webhook.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "INTERNAL_ERROR", "message": "Une erreur interne s'est produite.", "details": {}},
    )


@app.get("/health")
async def health():
    return {"status": "ok"}
