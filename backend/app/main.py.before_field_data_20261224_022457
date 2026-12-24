from fastapi import FastAPI

from app.api.agronomy import router as agronomy_router


app = FastAPI(
    title="VOLIKO API",
    description=(
        "API de l'application VOLIKO d'aide à la décision agricole. "
        "Elle fournit notamment des analyses agronomiques et des "
        "recommandations de cultures."
    ),
    version="0.2.0",
)


# Routes principales
@app.get(
    "/",
    tags=["Général"],
    summary="Accueil de l'API",
)
def root():
    return {
        "message": "Bienvenue sur VOLIKO API",
        "status": "operational",
    }


@app.get(
    "/health",
    tags=["Général"],
    summary="Vérification de disponibilité",
)
def health_check():
    return {
        "status": "healthy",
    }


# Routes métier
app.include_router(
    agronomy_router,
    prefix="/api/v1",
)