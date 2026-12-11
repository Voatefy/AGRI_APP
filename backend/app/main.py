from fastapi import FastAPI

app = FastAPI(
    title="Agri App API",
    description="API de l'application d'aide à la décision agricole",
    version="0.1.0",
)


@app.get("/")
def root():
    return {
        "message": "Bienvenue sur Agri App API",
        "status": "operational",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
