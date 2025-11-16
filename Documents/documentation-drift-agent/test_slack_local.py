import asyncio
import os
from dotenv import load_dotenv
from backend.services.slack_service import SlackService

load_dotenv()

async def test_slack():
    slack = SlackService()
    
    # Test 1: Send drift alert
    print("📤 Sending drift alert...")
    await slack.send_drift_alert({
        "id": "drift_123",
        "document_id": "doc_api_guide",
        "overall_drift_score": 78,
        "drift_level": "high",
        "flagged_sections": [
            {"section": "API Endpoints", "reason": "New endpoints added"},
            {"section": "Auth", "reason": "OAuth params changed"}
        ]
    })
    
    print("✅ Alert sent!")
    
    # Test 2: Send daily summary
    print("\n📤 Sending daily summary...")
    await slack.send_daily_summary({
        "total_documents": 25,
        "total_updates_scanned": 8,
        "critical_drift_count": 3,
        "documents_with_drift": 8,
        "pending_approvals": 5
    })
    
    print("✅ Summary sent!")

if __name__ == "__main__":
    asyncio.run(test_slack())
