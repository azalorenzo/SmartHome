
"""Aplicación principal de SmartHome."""

from fastapi import FastAPI

from backend.api.routes import router

app = FastAPI(
    title="SmartHome API",
    description="API para administrar dispositivos inteligentes.",
    version="1.0.0",
)

# Registrar las rutas de la API.
app.include_router(router)


@app.get("/api/health", tags=["Sistema"])
def health():
    return {"status": "ok"}

