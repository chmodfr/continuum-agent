"""Continuum Agent - Main Entry Point"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.config import settings
from src.routes import ui, api

app = FastAPI(
    title="Continuum Agent",
    description="Processa EPUBs para o formato Continuum",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/static", StaticFiles(directory="src/static"), name="static")

# Routes
app.include_router(ui.router, tags=["UI"])
app.include_router(api.router, prefix="/api", tags=["API"])

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "continuum-agent"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)
