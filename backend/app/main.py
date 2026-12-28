from fastapi import FastAPI

from .db import Base, engine
from .routes import router

Base.metadata.create_all(engine)

app = FastAPI(title="VendorFlow AI")
app.include_router(router)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "vendorflow-api"}
