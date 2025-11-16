import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

class SlackService:
    """Slack bot service for sending alerts and handling approvals"""

    def __init__(self):
        self.client = WebClient(token=os.getenv("SLACK_BOT_TOKEN"))
        self.channel_id = os.getenv("SLACK_CHANNEL_ID")

    async def send_drift_alert(self, drift_data: Dict[str, Any]) -> bool:
        """Send drift detection alert to Slack"""
        try:
            drift_score = drift_data.get("overall_drift_score", 0)
            drift_level = drift_data.get("drift_level", "unknown")
            doc_id = drift_data.get("document_id", "")
            flagged = drift_data.get("flagged_sections", [])
            
            blocks = [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "🚨 Documentation Drift Alert",
                        "emoji": True
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Document ID:*\n`{doc_id[:20]}...`"},
                        {"type": "mrkdwn", "text": f"*Drift Score:*\n{drift_score:.1f}/100"},
                        {"type": "mrkdwn", "text": f"*Level:*\n{drift_level.upper()}"},
                        {"type": "mrkdwn", "text": f"*Flagged Sections:*\n{len(flagged)}"}
                    ]
                },
                {"type": "divider"}
            ]
            
            if flagged:
                sections_text = "\n".join([
                    f"• *{f.get('section')}*: {f.get('reason', 'No reason')}" for f in flagged[:3]
                ])
                blocks.append({
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f"*Flagged Sections:*\n{sections_text}"}
                })
            
            blocks.append({
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "✅ Review in Dashboard", "emoji": True},
                        "value": f"review_{drift_data.get('id')}",
                        "url": "http://localhost:8501",
                        "style": "primary"
                    },
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "📋 View Details", "emoji": True},
                        "value": f"details_{drift_data.get('id')}",
                        "url": "http://localhost:8000/docs"
                    }
                ]
            })

            response = self.client.chat_postMessage(
                channel=self.channel_id,
                blocks=blocks,
                text=f"Documentation drift detected: {drift_level} severity"
            )
            
            logger.info(f"✅ Slack alert sent: {response['ts']}")
            return True
        
        except SlackApiError as e:
            logger.error(f"❌ Slack API error: {e.response['error']}")
            return False
        except Exception as e:
            logger.error(f"❌ Error sending Slack alert: {str(e)}")
            return False

    async def send_approval_request(self, drift_id: str, rewritten_content: str) -> bool:
        """Send approval request with suggested rewrite"""
        try:
            content_preview = rewritten_content[:500] if rewritten_content else "No content"
            
            blocks = [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "✍️ Documentation Rewrite Approval",
                        "emoji": True
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Suggested Rewrite Preview:*\n``````"
                    }
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "✅ Approve", "emoji": True},
                            "value": f"approve_{drift_id}",
                            "style": "primary",
                            "action_id": f"approve_action_{drift_id}"
                        },
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "❌ Reject", "emoji": True},
                            "value": f"reject_{drift_id}",
                            "style": "danger",
                            "action_id": f"reject_action_{drift_id}"
                        },
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "📋 Review", "emoji": True},
                            "value": f"review_{drift_id}",
                            "url": "http://localhost:8501"
                        }
                    ]
                }
            ]
            
            response = self.client.chat_postMessage(
                channel=self.channel_id,
                blocks=blocks,
                text=f"Documentation rewrite approval needed for {drift_id}"
            )
            
            logger.info(f"✅ Approval request sent: {response['ts']}")
            return True
        
        except Exception as e:
            logger.error(f"❌ Error sending approval request: {str(e)}")
            return False

    async def send_daily_summary(self, stats: Dict[str, Any]) -> bool:
        """Send daily drift summary"""
        try:
            blocks = [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "📊 Daily Documentation Drift Summary",
                        "emoji": True
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Total Documents:*\n{stats.get('total_documents', 0)}"},
                        {"type": "mrkdwn", "text": f"*Documents Scanned:*\n{stats.get('total_updates_scanned', 0)}"},
                        {"type": "mrkdwn", "text": f"*Critical Issues:*\n{stats.get('critical_drift_count', 0)}"},
                        {"type": "mrkdwn", "text": f"*Pending Approvals:*\n{stats.get('pending_approvals', 0)}"}
                    ]
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Action Items:*\n-  Review {stats.get('critical_drift_count', 0)} critical issues\n-  Approve {stats.get('pending_approvals', 0)} pending changes\n-  Update {stats.get('documents_with_drift', 0)} outdated docs"
                    }
                }
            ]
            
            response = self.client.chat_postMessage(
                channel=self.channel_id,
                blocks=blocks,
                text="Daily documentation drift summary"
            )
            
            logger.info(f"✅ Daily summary sent: {response['ts']}")
            return True
        
        except Exception as e:
            logger.error(f"❌ Error sending daily summary: {str(e)}")
            return False

    async def handle_interactive_event(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle button clicks and interactions from Slack"""
        try:
            actions = payload.get("actions", [])
            if not actions:
                return {"status": "no_actions"}
            
            action_id = actions[0].get("action_id", "")
            user_id = payload.get("user", {}).get("id", "")
            
            if "approve" in action_id:
                logger.info(f"✅ Approval action from {user_id}")
                return {"status": "approved", "user_id": user_id}
            elif "reject" in action_id:
                logger.info(f"❌ Rejection action from {user_id}")
                return {"status": "rejected", "user_id": user_id}
            return {"status": "unknown"}
        
        except Exception as e:
            logger.error(f"❌ Error handling interactive event: {str(e)}")
            return {"status": "error", "error": str(e)}
