from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from backend.database.db import get_db
from backend.database import models, schemas
from backend.agents.orchestrator import AgentOrchestrator
import asyncio

router = APIRouter(tags=["Analysis"])
orchestrator = AgentOrchestrator()

@router.post("/scan", response_model=schemas.UpdateResponse)
def scan_update(update: schemas.UpdateCreate, db: Session = Depends(get_db)):
    db_update = models.Update(**update.dict())
    db.add(db_update)
    db.commit()
    db.refresh(db_update)
    return db_update

@router.post("/run", response_model=schemas.DriftScoreResponse)
async def analyze_drift(drift_input: schemas.DriftScoreCreate, db: Session = Depends(get_db)):
    """Run full agent pipeline"""
    try:
        doc = db.query(models.Document).get(drift_input.document_id)
        upd = db.query(models.Update).get(drift_input.update_id)
        
        if not doc or not upd:
            raise HTTPException(status_code=404, detail="Doc or update not found")
        
        # Run orchestrator
        pipeline_result = await orchestrator.run_drift_analysis_pipeline({
            "document_id": drift_input.document_id,
            "source": upd.source,
            "raw_content": upd.content,
            "document_content": doc.content,
            "db": db,
        })
        
        if pipeline_result["status"] != "success":
            raise HTTPException(status_code=500, detail=pipeline_result.get("error"))
        
        summary = pipeline_result.get("summary", {})
        
        # Store drift score in DB
        drift_score = models.DriftScore(
            document_id=drift_input.document_id,
            update_id=drift_input.update_id,
            semantic_similarity=0.0,
            keyword_match_score=0.0,
            recency_score=0.0,
            overall_drift_score=summary.get("drift_score", 50),
            drift_level=summary.get("drift_level", "medium"),
            confidence=summary.get("confidence", 0.8),
            flagged_sections=pipeline_result["pipeline_stages"]["comparator"].get("flagged_sections", []),
            suggested_rewrite=pipeline_result["pipeline_stages"]["rewriter"].get("rewritten_content") if pipeline_result["pipeline_stages"].get("rewriter") else None,
            rewrite_status="approved" if (pipeline_result["pipeline_stages"].get("reviewer") and pipeline_result["pipeline_stages"]["reviewer"].get("approved")) else "pending",
        )
        db.add(drift_score)
        db.commit()
        db.refresh(drift_score)
        
        return drift_score
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/scores", response_model=list[schemas.DriftScoreResponse])
def list_drift_scores(db: Session = Depends(get_db)):
    return db.query(models.DriftScore).all()
