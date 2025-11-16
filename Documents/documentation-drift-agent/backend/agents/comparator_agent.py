from typing import Dict, Any, List
import json
from backend.agents.base_agent import BaseAgent
from backend.database import models
from sqlalchemy.orm import Session

class ComparatorAgent(BaseAgent):
    """
    Loads current documentation and compares with updates.
    Detects sections with drift using semantic similarity.
    """
    
    def __init__(self):
        super().__init__(name="ComparatorAgent", model="gpt-4o-mini")
    
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Input: {
            'document_id': str,
            'updates': List[Dict],
            'db': Session
        }
        Output: {
            'drift_score': float (0-100),
            'drift_level': str,
            'flagged_sections': List[Dict],
            'confidence': float
        }
        """
        try:
            doc_id = inputs.get("document_id")
            updates = inputs.get("updates", [])
            db = inputs.get("db")
            
            self.log("info", f"Comparing doc {doc_id} with {len(updates)} updates...")
            
            # Get document from DB
            doc = db.query(models.Document).get(doc_id)
            if not doc:
                raise ValueError(f"Document {doc_id} not found")
            
            # Score semantic similarity
            semantic_sim = self._semantic_similarity(doc.content, updates)
            
            # Detect outdated sections
            flagged = self._detect_flagged_sections(doc.content, updates)
            
            # Calculate drift score
            drift_score = self._calculate_drift_score(semantic_sim, flagged, doc)
            drift_level = self._classify_drift(drift_score)
            confidence = min(0.95, 0.8 + len(flagged) * 0.05)  # Confidence increases with evidence
            
            self.log("info", f"Drift Score: {drift_score:.1f}/100 ({drift_level}). Flagged: {len(flagged)} sections")
            
            return {
                "status": "success",
                "drift_score": drift_score,
                "drift_level": drift_level,
                "flagged_sections": flagged,
                "confidence": confidence,
                "semantic_similarity": semantic_sim,
            }
        except Exception as e:
            self.log("error", f"Comparison failed: {str(e)}")
            return {"status": "error", "error": str(e)}
    
    def _semantic_similarity(self, doc_content: str, updates: List[Dict]) -> float:
        """Calculate semantic similarity (0-1)"""
        # Simplified: count keyword overlap
        doc_words = set(doc_content.lower().split())
        update_words = set()
        for update in updates:
            update_words.update(update.get("title", "").lower().split())
        
        if not update_words:
            return 0.0
        
        overlap = len(doc_words & update_words)
        return min(1.0, overlap / len(update_words))
    
    def _detect_flagged_sections(self, doc_content: str, updates: List[Dict]) -> List[Dict]:
        """Detect sections that likely need updates"""
        flagged = []
        
        for update in updates:
            title = update.get("title", "")
            area = update.get("area", "")
            
            # Check if section is mentioned in doc
            if area.lower() not in doc_content.lower():
                flagged.append({
                    "section": area,
                    "reason": f"Update mentions '{area}' but not found in docs",
                    "suggested_fix": f"Add documentation for {area}",
                    "severity": "high"
                })
            elif title.lower() not in doc_content.lower():
                flagged.append({
                    "section": area,
                    "reason": f"Specific update '{title[:50]}...' not documented",
                    "suggested_fix": f"Update {area} section with: {title[:50]}",
                    "severity": "medium"
                })
        
        return flagged
    
    def _calculate_drift_score(self, semantic_sim: float, flagged: List[Dict], doc: models.Document) -> float:
        """Calculate overall drift score (0-100)"""
        # Weighted components:
        # Semantic similarity: 40% weight
        # Number of flagged sections: 40% weight
        # Document age: 20% weight
        
        from datetime import datetime, timedelta
        
        sim_score = semantic_sim * 100 * 0.4  # 0-40
        
        flagged_score = min(40, len(flagged) * 5)  # 0-40
        
        # Age score: docs older than 30 days get higher drift
        age_days = (datetime.utcnow() - doc.updated_at).days
        age_score = min(20, (age_days / 30) * 20)  # 0-20
        
        total_drift = 100 - (sim_score + flagged_score + age_score)
        
        return max(0, min(100, total_drift))
    
    def _classify_drift(self, score: float) -> str:
        """Classify drift level"""
        if score >= 75:
            return "critical"
        elif score >= 50:
            return "high"
        elif score >= 25:
            return "medium"
        return "low"
