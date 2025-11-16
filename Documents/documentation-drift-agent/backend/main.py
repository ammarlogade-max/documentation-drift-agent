from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.database.db import init_db, get_db
from backend.database import models, schemas

# Import individual routers
from backend.api import documents, analysis, approvals, webhooks

app = FastAPI(
    title="Documentation Drift Agent API",
    description="Multi-agent backend for Doc Drift Detection",
    version="1.0.0"
)

# CORS (allow dashboard frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    init_db()

# Mount routers
app.include_router(documents.router, prefix="/api/docs", tags=["Documents"])
app.include_router(analysis.router, prefix="/api/drift", tags=["Analysis"])
app.include_router(approvals.router, prefix="/api/approvals", tags=["Approvals"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["Webhooks"])

@app.get("/")
def root():
    return {"message": "Documentation Drift Agent API is live 🚀"}

@app.get("/health")
def health():
    return {"status": "ok"}
