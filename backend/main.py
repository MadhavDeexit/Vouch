from fastapi import FastAPI

app = FastAPI(title="Vouch API")


@app.get("/")
def root():
    return {"message": "Vouch API is running"}


@app.get("/health")
def health():
    return {"status": "ok"}