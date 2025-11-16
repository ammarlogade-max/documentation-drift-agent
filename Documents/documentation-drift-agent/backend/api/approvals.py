from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database.db import get_db
from backend.database import models, schemas
from datetime import datetime

router = APIRouter(tags=["Approvals"])

@router.post("/", response_model=schemas.ApprovalResponse)
def create_approval(approval: schemas.ApprovalCreate, db: Session = Depends(get_db)):
    drift = db.query(models.DriftScore).get(approval.drift_score_id)
    if not drift:
        raise HTTPException(status_code=404, detail="Drift score not found")
    db_approval = models.Approval(
        drift_score_id=approval.drift_score_id,
        status=approval.status,
        approved_by=None,
        approval_comment=approval.approval_comment,
        approved_at=None,
        scheduled_for=approval.scheduled_for,
        deployed=False,
    )
    db.add(db_approval)
    db.commit()
    db.refresh(db_approval)
    return db_approval

@router.post("/{approval_id}/action")
def approve_or_reject(approval_id: str, action: schemas.ApprovalUpdate, db: Session = Depends(get_db)):
    appr = db.query(models.Approval).get(approval_id)
    if not appr:
        raise HTTPException(status_code=404, detail="Approval not found")
    appr.status = action.status
    appr.approval_comment = action.approval_comment
    if action.status == "approved":
        appr.approved_at = datetime.utcnow()
        appr.deployed = True
    db.commit()
    return {"message": f"Approval marked as {action.status}"}

@router.get("/", response_model=list[schemas.ApprovalResponse])
def list_approvals(db: Session = Depends(get_db)):
    return db.query(models.Approval).all()
