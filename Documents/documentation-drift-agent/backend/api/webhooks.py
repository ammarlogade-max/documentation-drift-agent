from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Webhooks"])

# Import Slack service
try:
    from backend.services.slack_service import SlackService
    slack_service = SlackService()
except Exception as e:
    logger.warning(f"Slack service not initialized: {e}")
    slack_service = None

# ===== Request Models =====
class FlaggedSection(BaseModel):
    section: str
    reason: str
    suggested_fix: str


class DriftAlertRequest(BaseModel):
    id: str
    document_id: str
    overall_drift_score: float
    drift_level: str
    flagged_sections: List[FlaggedSection] = []


class ApprovalAlertRequest(BaseModel):
    drift_id: str
    rewritten_content: str


class DailySummaryRequest(BaseModel):
    total_documents: int
    total_updates_scanned: int
    critical_drift_count: int
    documents_with_drift: int
    pending_approvals: int
    approval_rate: Optional[float] = 0.0


# ===== Slack Webhooks =====
@router.post("/alert/drift")
async def send_drift_alert(payload: DriftAlertRequest):
    """Send drift alert to Slack"""
    try:
        logger.info(f"📢 Drift alert received: {payload.id}")
        
        if slack_service:
            success = await slack_service.send_drift_alert({
                "id": payload.id,
                "document_id": payload.document_id,
                "overall_drift_score": payload.overall_drift_score,
                "drift_level": payload.drift_level,
                "flagged_sections": [f.dict() for f in payload.flagged_sections]
            })
            
            if success:
                logger.info(f"✅ Slack alert sent: {payload.id}")
                return {"status": "success", "message": "Drift alert sent to Slack"}
            else:
                logger.warning(f"⚠️ Slack alert failed: {payload.id}")
                return {"status": "warning", "message": "Alert created but Slack send failed"}
        else:
            logger.warning("Slack service not available, but alert processed")
            return {"status": "success", "message": "Alert processed (Slack not configured)"}
    
    except Exception as e:
        logger.error(f"❌ Error sending drift alert: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alert/approval")
async def send_approval_alert(payload: ApprovalAlertRequest):
    """Send approval request to Slack"""
    try:
        logger.info(f"📋 Approval request received: {payload.drift_id}")
        
        if slack_service:
            success = await slack_service.send_approval_request(
                payload.drift_id,
                payload.rewritten_content
            )
            
            if success:
                logger.info(f"✅ Approval request sent: {payload.drift_id}")
                return {"status": "success", "message": "Approval request sent to Slack"}
            else:
                return {"status": "warning", "message": "Approval request processed but Slack send failed"}
        else:
            return {"status": "success", "message": "Approval request processed (Slack not configured)"}
    
    except Exception as e:
        logger.error(f"❌ Error sending approval request: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alert/summary")
async def send_daily_summary(payload: DailySummaryRequest):
    """Send daily summary to Slack"""
    try:
        logger.info("📊 Daily summary requested")
        
        if slack_service:
            success = await slack_service.send_daily_summary({
                "total_documents": payload.total_documents,
                "total_updates_scanned": payload.total_updates_scanned,
                "critical_drift_count": payload.critical_drift_count,
                "documents_with_drift": payload.documents_with_drift,
                "pending_approvals": payload.pending_approvals,
                "approval_rate": payload.approval_rate
            })
            
            if success:
                logger.info("✅ Daily summary sent to Slack")
                return {"status": "success", "message": "Daily summary sent to Slack"}
            else:
                return {"status": "warning", "message": "Summary processed but Slack send failed"}
        else:
            return {"status": "success", "message": "Summary processed (Slack not configured)"}
    
    except Exception as e:
        logger.error(f"❌ Error sending daily summary: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ===== GitHub Webhooks =====
@router.post("/github")
async def github_webhook(request: Request):
    """Handle GitHub events (PR descriptions, releases)"""
    try:
        payload = await request.json()
        
        event_type = request.headers.get("X-GitHub-Event", "")
        
        if event_type == "pull_request":
            pr = payload.get("pull_request", {})
            logger.info(f"📘 GitHub PR: {pr.get('title')}")
            return {"status": "success", "message": "PR processed"}
        
        elif event_type == "release":
            release = payload.get("release", {})
            logger.info(f"📗 GitHub Release: {release.get('tag_name')}")
            return {"status": "success", "message": "Release processed"}
        
        return {"status": "success", "message": "GitHub event processed"}
    
    except Exception as e:
        logger.error(f"❌ GitHub webhook error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ===== Slack Event Webhooks =====
@router.post("/slack")
async def slack_webhook(request: Request):
    """Handle Slack events"""
    try:
        payload = await request.json()
        
        # Slack URL verification
        if payload.get("type") == "url_verification":
            logger.info("✅ Slack URL verification successful")
            return {"challenge": payload.get("challenge")}
        
        # Slack events
        if payload.get("type") == "event_callback":
            event = payload.get("event", {})
            
            if event.get("type") == "app_mention":
                logger.info(f"📢 App mentioned in Slack: {event.get('text')}")
                return {"status": "success", "message": "Event processed"}
        
        return {"status": "success", "message": "Slack event processed"}
    
    except Exception as e:
        logger.error(f"❌ Slack webhook error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/slack/interactive")
async def slack_interactive_webhook(request: Request):
    """Handle Slack interactive events (button clicks)"""
    try:
        form_data = await request.form()
        payload_str = form_data.get("payload")
        
        if payload_str:
            import json
            payload = json.loads(payload_str)
            
            if slack_service:
                result = await slack_service.handle_interactive_event(payload)
                logger.info(f"✅ Slack interactive event: {result['status']}")
            
            return {"status": "success", "message": "Interactive event processed"}
        
        return {"status": "success", "message": "Event processed"}
    
    except Exception as e:
        logger.error(f"❌ Slack interactive error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
