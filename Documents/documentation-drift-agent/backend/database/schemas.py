from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# ===== Document Schemas =====
class DocumentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    category: str = Field(..., min_length=1, max_length=100)
    content: str = Field(..., min_length=10)
    file_type: str = Field(default="markdown", pattern="^(markdown|pdf|txt)$")
    created_by: str = Field(default="system", max_length=100)


class DocumentUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    category: Optional[str] = Field(None, max_length=100)
    content: Optional[str] = Field(None, min_length=10)


class DocumentResponse(BaseModel):
    id: str
    title: str
    category: str
    content: str
    file_type: str
    created_at: datetime
    updated_at: datetime
    created_by: str
    is_active: bool
    
    class Config:
        from_attributes = True


# ===== Update Schemas =====
class UpdateCreate(BaseModel):
    source: str = Field(..., pattern="^(slack|github|release_notes|manual)$")
    source_id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=10)
    feature_area: Optional[str] = Field(None, max_length=100)
    impact_level: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    extra_data: Optional[Dict[str, Any]] = {}


class UpdateResponse(BaseModel):
    id: str
    source: str
    title: str
    feature_area: Optional[str]
    impact_level: str
    scanned_at: datetime
    processed: bool
    
    class Config:
        from_attributes = True


# ===== Drift Score Schemas =====
class FlaggedSection(BaseModel):
    section: str
    reason: str
    suggested_fix: str


class DriftScoreResponse(BaseModel):
    id: str
    document_id: str
    overall_drift_score: float  # 0-100
    drift_level: str  # low, medium, high, critical
    confidence: float  # 0-1
    flagged_sections: List[FlaggedSection] = []
    suggested_rewrite: Optional[str] = None
    rewrite_status: str
    analyzed_at: datetime
    
    class Config:
        from_attributes = True


class DriftScoreCreate(BaseModel):
    document_id: str
    update_id: str


# ===== Approval Schemas =====
class ApprovalCreate(BaseModel):
    drift_score_id: str
    status: str = Field(default="pending", pattern="^(pending|approved|rejected)$")
    approval_comment: Optional[str] = None
    scheduled_for: Optional[datetime] = None


class ApprovalUpdate(BaseModel):
    status: str = Field(pattern="^(pending|approved|rejected)$")
    approval_comment: Optional[str] = None


class ApprovalResponse(BaseModel):
    id: str
    drift_score_id: str
    status: str
    approved_by: Optional[str]
    approval_comment: Optional[str]
    approved_at: Optional[datetime]
    deployed: bool
    
    class Config:
        from_attributes = True


# ===== Dashboard Schemas =====
class DashboardStats(BaseModel):
    total_documents: int
    total_updates_scanned: int
    documents_with_drift: int
    critical_drift_count: int
    pending_approvals: int
    approval_rate: float  # percentage


class DocumentDriftSummary(BaseModel):
    document_id: str
    title: str
    category: str
    drift_score: float
    drift_level: str
    last_updated: datetime
    needs_attention: bool


class BulkDriftReport(BaseModel):
    timestamp: datetime
    total_analyzed: int
    high_drift_documents: List[DocumentDriftSummary]
    stats: DashboardStats
