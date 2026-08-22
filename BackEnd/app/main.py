from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.responses import Response

from app.core.config import settings
from app.routers import (
    account_requests,
    assets,
    auth,
    chatbot,
    dashboard,
    reports,
    requests as requests_router,
    users,
)

app = FastAPI(
    title="Telventory Systems API",
    description="Backend FastAPI untuk sistem inventory IT Telventory Systems.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://telventory-frontend.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.options("/{rest_of_path:path}")
async def preflight_handler(rest_of_path: str):
    return Response(status_code=200)

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Fallback terakhir supaya error tak terduga tetap balas JSON rapi
    # (mirip catch-all try/except di server/index.js versi Node).
    return JSONResponse(status_code=500, content={"message": "Internal server error."})


@app.get("/api/health", tags=["health"])
async def health():
    return {"ok": True}


app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(account_requests.router, prefix="/api")
app.include_router(assets.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(chatbot.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(requests_router.router, prefix="/api")
