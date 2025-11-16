from typing import Dict, Any
from backend.agents.scanner_agent import ScannerAgent
from backend.agents.comparator_agent import ComparatorAgent
from backend.agents.rewriter_agent import RewriterAgent
from backend.agents.reviewer_agent import ReviewerAgent
import logging

logger = logging.getLogger(__name__)

class AgentOrchestrator:
    """
    Orchestrates multi-agent workflow.
    Scanner → Comparator → Rewriter → Reviewer
    """
    
    def __init__(self):
        self.scanner = ScannerAgent()
        self.comparator = ComparatorAgent()
        self.rewriter = RewriterAgent()
        self.reviewer = ReviewerAgent()
    
    async def run_drift_analysis_pipeline(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main pipeline:
        1. Scan for updates
        2. Compare with docs
        3. Generate rewrites
        4. Review quality
        """
        try:
            logger.info("🚀 Starting drift analysis pipeline...")
            
            # Step 1: Scanner - Extract updates
            scan_result = await self.scanner.execute({
                "source": inputs.get("source", "manual"),
                "raw_content": inputs.get("raw_content", ""),
            })
            
            if scan_result["status"] != "success":
                return {"status": "error", "error": "Scanner failed", "details": scan_result}
            
            updates = scan_result.get("extracted_updates", [])
            logger.info(f"✅ Scanner found {len(updates)} updates")
            
            # Step 2: Comparator - Detect drift
            compare_result = await self.comparator.execute({
                "document_id": inputs.get("document_id"),
                "updates": updates,
                "db": inputs.get("db"),
            })
            
            if compare_result["status"] != "success":
                return {"status": "error", "error": "Comparator failed", "details": compare_result}
            
            drift_score = compare_result.get("drift_score", 0)
            flagged = compare_result.get("flagged_sections", [])
            logger.info(f"✅ Comparator scored drift: {drift_score:.1f}/100 with {len(flagged)} flagged sections")
            
            # Step 3: Rewriter - Generate new content (skip if low drift)
            rewrite_result = None
            if drift_score > 25:  # Only rewrite if meaningful drift
                rewrite_result = await self.rewriter.execute({
                    "document_content": inputs.get("document_content", ""),
                    "flagged_sections": flagged,
                    "updates": updates,
                    "brand_voice": inputs.get("brand_voice", "professional and clear"),
                })
                logger.info(f"✅ Rewriter generated new content")
            
            # Step 4: Reviewer - QA check
            review_result = None
            if rewrite_result and rewrite_result.get("status") == "success":
                review_result = await self.reviewer.execute({
                    "rewritten_content": rewrite_result.get("rewritten_content", ""),
                    "original_content": inputs.get("document_content", ""),
                    "updates": updates,
                    "flagged_sections": flagged,
                })
                logger.info(f"✅ Reviewer approved: {review_result.get('approved', False)}")
            
            # Return comprehensive result
            return {
                "status": "success",
                "pipeline_stages": {
                    "scanner": scan_result,
                    "comparator": compare_result,
                    "rewriter": rewrite_result,
                    "reviewer": review_result,
                },
                "summary": {
                    "drift_score": drift_score,
                    "drift_level": compare_result.get("drift_level"),
                    "needs_rewrite": drift_score > 25,
                    "rewrite_approved": review_result.get("approved", False) if review_result else None,
                    "confidence": compare_result.get("confidence", 0),
                }
            }
        
        except Exception as e:
            logger.error(f"❌ Pipeline failed: {str(e)}")
            return {"status": "error", "error": str(e)}
