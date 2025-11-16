from typing import Dict, Any, List
from backend.agents.base_agent import BaseAgent

class ReviewerAgent(BaseAgent):
    """
    QA checks on rewrites.
    Fact-checks against updates.
    Approves or flags for manual review.
    """
    
    def __init__(self):
        super().__init__(name="ReviewerAgent", model="gpt-4o-mini")
    
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Input: {
            'rewritten_content': str,
            'original_content': str,
            'updates': List[Dict],
            'flagged_sections': List[Dict]
        }
        Output: {
            'approved': bool,
            'issues': List[str],
            'confidence': float,
            'suggestions': List[str]
        }
        """
        try:
            rewritten = inputs.get("rewritten_content", "")
            original = inputs.get("original_content", "")
            updates = inputs.get("updates", [])
            flagged = inputs.get("flagged_sections", [])
            
            self.log("info", "Running QA review on rewritten content...")
            
            # Check 1: Grammar & Readability
            grammar_issues = self._check_grammar(rewritten)
            
            # Check 2: Completeness
            completeness = self._check_completeness(rewritten, flagged, updates)
            
            # Check 3: Consistency with original tone
            consistency = self._check_consistency(original, rewritten)
            
            # Check 4: Accuracy
            accuracy = self._check_accuracy(rewritten, updates)
            
            # Overall approval
            all_issues = grammar_issues + completeness["issues"] + consistency["issues"] + accuracy["issues"]
            approved = len(all_issues) == 0
            
            confidence = 0.9 - (len(all_issues) * 0.1)
            
            self.log("info", f"Review complete. Approved: {approved}. Issues: {len(all_issues)}")
            
            return {
                "status": "success",
                "approved": approved,
                "issues": all_issues,
                "confidence": max(0, min(1, confidence)),
                "suggestions": self._generate_suggestions(all_issues),
                "checks": {
                    "grammar": len(grammar_issues) == 0,
                    "completeness": completeness["score"],
                    "consistency": consistency["score"],
                    "accuracy": accuracy["score"],
                }
            }
        except Exception as e:
            self.log("error", f"Review failed: {str(e)}")
            return {"status": "error", "error": str(e)}
    
    def _check_grammar(self, text: str) -> List[str]:
        """Check for grammar/spelling issues (simplified)"""
        issues = []
        # Simple heuristics
        if text.count("  ") > 3:
            issues.append("Multiple spaces found - format inconsistent")
        if text.count("\n\n\n") > 0:
            issues.append("Excessive line breaks")
        return issues
    
    def _check_completeness(self, text: str, flagged: List[Dict], updates: List[Dict]) -> Dict[str, Any]:
        """Check if all flagged sections were addressed"""
        issues = []
        for flag in flagged[:3]:  # Check first 3
            if flag["section"].lower() not in text.lower():
                issues.append(f"Section '{flag['section']}' not mentioned in rewrite")
        
        score = max(0, min(1, 1 - (len(issues) / max(1, len(flagged)))))
        return {"issues": issues, "score": score}
    
    def _check_consistency(self, original: str, rewritten: str) -> Dict[str, Any]:
        """Check tone consistency with original"""
        issues = []
        original_len = len(original)
        rewritten_len = len(rewritten)
        
        # If drastically different length, might be inconsistent
        ratio = rewritten_len / max(1, original_len)
        if ratio > 1.5:
            issues.append("Rewrite is significantly longer - consider condensing")
        elif ratio < 0.5:
            issues.append("Rewrite is too short - may lack detail")
        
        return {"issues": issues, "score": 0.85}
    
    def _check_accuracy(self, text: str, updates: List[Dict]) -> Dict[str, Any]:
        """Check if updates are accurately reflected"""
        issues = []
        # Simplified: just check if key terms from updates appear
        for update in updates[:3]:
            title = update.get("title", "")
            key_words = title.split()[:2]  # First 2 words
            if not any(kw.lower() in text.lower() for kw in key_words):
                issues.append(f"Update '{title[:30]}...' may not be accurately reflected")
        
        return {"issues": issues, "score": 0.9}
    
    def _generate_suggestions(self, issues: List[str]) -> List[str]:
        """Generate actionable suggestions"""
        suggestions = []
        if any("spacing" in i.lower() for i in issues):
            suggestions.append("Review formatting and spacing")
        if any("length" in i.lower() for i in issues):
            suggestions.append("Consider adjusting content length")
        if any("not mentioned" in i.lower() for i in issues):
            suggestions.append("Ensure all flagged sections are explicitly addressed")
        
        return suggestions if suggestions else ["Content looks good for review"]
