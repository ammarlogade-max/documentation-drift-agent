from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()

class Document(Base):
    """Stores documentation files"""
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255), nullable=False, index=True)
    category = Column(String(100), nullable=False)  # e.g., "API", "User Guide", "FAQ"
    content = Column(Text, nullable=False)
    file_type = Column(String(10), default="markdown")  # markdown, pdf, txt
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(String(100), default="system")
    is_active = Column(Boolean, default=True)
    
    # Relationships
    versions = relationship("DocumentVersion", back_populates="document", cascade="all, delete-orphan")
    drift_scores = relationship("DriftScore", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Document(id={self.id}, title={self.title})>"


class DocumentVersion(Base):
    """Tracks document version history"""
    __tablename__ = "doc_versions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    previous_content = Column(Text, nullable=False)
    change_summary = Column(String(500))
    changed_by = Column(String(100))  # User who approved change
    approved_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    document = relationship("Document", back_populates="versions")
    
    def __repr__(self):
        return f"<DocumentVersion(doc_id={self.document_id}, v{self.version_number})>"


class Update(Base):
    """Stores scanned product updates"""
    __tablename__ = "updates"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    source = Column(String(50), nullable=False, index=True)  # "slack", "github", "release_notes", "manual"
    source_id = Column(String(255))  # e.g., Slack message ID, GitHub PR ID
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    feature_area = Column(String(100))  # e.g., "API", "Auth", "UI"
    impact_level = Column(String(20), default="medium")  # low, medium, high, critical
    scanned_at = Column(DateTime, default=datetime.utcnow, index=True)
    processed = Column(Boolean, default=False)
    extra_data = Column(JSON)  # CHANGED: was 'metadata', now 'extra_data'
    
    # Relationships
    drift_scores = relationship("DriftScore", back_populates="update")
    
    def __repr__(self):
        return f"<Update(id={self.id}, source={self.source})>"


class DriftScore(Base):
    """Stores drift analysis results"""
    __tablename__ = "drift_scores"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id"), nullable=False, index=True)
    update_id = Column(String, ForeignKey("updates.id"), nullable=False, index=True)
    
    # Drift scoring (0-100, higher = more drift)
    semantic_similarity = Column(Float, default=0.0)  # 0-1, from embeddings
    keyword_match_score = Column(Float, default=0.0)  # 0-1, keyword matching
    recency_score = Column(Float, default=0.0)  # 0-1, how recent is the doc
    overall_drift_score = Column(Float, nullable=False, index=True)  # 0-100, final score
    
    # Classification
    drift_level = Column(String(20), nullable=False, index=True)  # "low", "medium", "high", "critical"
    confidence = Column(Float, default=0.0)  # 0-1, AI model's confidence
    
    # Flagged sections (JSON array of {section, reason, suggested_fix})
    flagged_sections = Column(JSON, default=list)
    
    # Rewrite candidate (if generated)
    suggested_rewrite = Column(Text, nullable=True)
    rewrite_status = Column(String(20), default="pending")  # pending, approved, rejected
    
    # Audit
    analyzed_at = Column(DateTime, default=datetime.utcnow, index=True)
    analyzed_by = Column(String(100), default="ai_agent")
    
    # Relationships
    document = relationship("Document", back_populates="drift_scores")
    update = relationship("Update", back_populates="drift_scores")
    approval = relationship("Approval", back_populates="drift_score", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<DriftScore(doc={self.document_id}, score={self.overall_drift_score})>"


class Approval(Base):
    """Tracks approval workflow for doc updates"""
    __tablename__ = "approvals"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    drift_score_id = Column(String, ForeignKey("drift_scores.id"), nullable=False, index=True, unique=True)
    
    status = Column(String(20), default="pending", index=True)  # pending, approved, rejected
    approved_by = Column(String(100), nullable=True)
    approval_comment = Column(Text, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    
    # Scheduled deployment
    scheduled_for = Column(DateTime, nullable=True)
    deployed = Column(Boolean, default=False)
    
    # Relationships
    drift_score = relationship("DriftScore", back_populates="approval")
    
    def __repr__(self):
        return f"<Approval(status={self.status}, drift_score={self.drift_score_id})>"


class VectorEmbedding(Base):
    """Stores vector embeddings for semantic search (Chroma integration)"""
    __tablename__ = "vector_embeddings"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id"), nullable=False, index=True)
    
    # Text chunk for embedding
    chunk_text = Column(Text, nullable=False)
    chunk_index = Column(Integer)  # Position in document
    
    # Embedding metadata
    embedding_model = Column(String(50), default="chroma_default")
    chroma_id = Column(String(255), nullable=True, unique=True)  # Chroma collection ID
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<VectorEmbedding(doc={self.document_id}, chunk={self.chunk_index})>"
