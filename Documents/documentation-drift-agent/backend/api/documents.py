from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from backend.database.db import get_db
from backend.database import models, schemas

router = APIRouter(tags=["Documents"])

@router.post("/", response_model=schemas.DocumentResponse)
def create_document(doc: schemas.DocumentCreate, db: Session = Depends(get_db)):
    db_doc = models.Document(**doc.dict())
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)
    return db_doc

@router.get("/", response_model=list[schemas.DocumentResponse])
def list_documents(db: Session = Depends(get_db)):
    return db.query(models.Document).filter_by(is_active=True).all()

@router.get("/{doc_id}", response_model=schemas.DocumentResponse)
def get_document(doc_id: str, db: Session = Depends(get_db)):
    doc = db.query(models.Document).get(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc

@router.delete("/{doc_id}")
def deactivate_document(doc_id: str, db: Session = Depends(get_db)):
    doc = db.query(models.Document).get(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    doc.is_active = False
    db.commit()
    return {"message": "Document deactivated"}
