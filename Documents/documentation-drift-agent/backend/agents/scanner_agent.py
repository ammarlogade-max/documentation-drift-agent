from typing import Dict, Any, List
import json
from backend.agents.base_agent import BaseAgent
from backend.database import models
from sqlalchemy.orm import Session

class ScannerAgent(BaseAgent):
    """
    Scans Slack, GitHub, release notes, and manual uploads.
    Extracts feature changes and API updates.
    """
    
    def __init__(self):
        super().__init__(name="ScannerAgent", model="gpt-4o-mini")
    
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Input: {
            'source': 'slack' | 'github' | 'release_notes' | 'manual',
            'raw_content': str,
            'db': Session
        }
        Output: {
            'extracted_updates': List[Dict],
            'feature_areas': List[str],
            'impact_level': str
        }
        """
        try:
            source = inputs.get("source", "manual")
            raw_content = inputs.get("raw_content", "")
            
            self.log("info", f"Scanning {source} updates...")
            
            # Simulate feature extraction from raw content
            extracted_updates = self._parse_updates(source, raw_content)
            
            # Classify impact level
            impact_level = self._classify_impact(extracted_updates)
            
            self.log("info", f"Extracted {len(extracted_updates)} updates. Impact: {impact_level}")
            
            return {
                "status": "success",
                "extracted_updates": extracted_updates,
                "feature_areas": list(set([u.get("area") for u in extracted_updates])),
                "impact_level": impact_level,
            }
        except Exception as e:
            self.log("error", f"Scan failed: {str(e)}")
            return {"status": "error", "error": str(e)}
    
    def _parse_updates(self, source: str, content: str) -> List[Dict]:
        """Extract updates from content based on source"""
        # Simple parsing (in production, use OpenAI to parse)
        updates = []
        
        # Mock: Split by common keywords
        lines = content.split("\n")
        for line in lines:
            if any(kw in line.lower() for kw in ["added", "fixed", "changed", "deprecated", "removed"]):
                updates.append({
                    "title": line.strip(),
                    "area": self._infer_area(line),
                    "type": self._infer_type(line),
                })
        
        return updates if updates else [{"title": content[:100], "area": "general", "type": "update"}]
    
    def _infer_area(self, text: str) -> str:
        """Infer feature area from text"""
        areas = ["API", "Auth", "UI", "Database", "Performance", "Security"]
        for area in areas:
            if area.lower() in text.lower():
                return area
        return "General"
    
    def _infer_type(self, text: str) -> str:
        """Infer update type"""
        if "deprecat" in text.lower():
            return "deprecation"
        elif "breaking" in text.lower():
            return "breaking_change"
        elif "added" in text.lower():
            return "new_feature"
        elif "fixed" in text.lower():
            return "bug_fix"
        return "update"
    
    def _classify_impact(self, updates: List[Dict]) -> str:
        """Classify overall impact level"""
        if not updates:
            return "low"
        
        types = [u.get("type") for u in updates]
        if "breaking_change" in types:
            return "critical"
        elif "deprecation" in types:
            return "high"
        elif "new_feature" in types:
            return "medium"
        return "low"
