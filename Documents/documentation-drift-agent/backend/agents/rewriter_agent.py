from typing import Dict, Any, List
from backend.agents.base_agent import BaseAgent
from backend.config import OPENAI_API_KEY, OPENAI_DRAFT_MODEL
from openai import AsyncOpenAI

client = AsyncOpenAI(api_key=OPENAI_API_KEY)

class RewriterAgent(BaseAgent):
    """
    Takes flagged docs + updates.
    Calls GPT-4o to generate polished rewrites.
    Maintains brand voice/tone.
    """
    
    def __init__(self):
        super().__init__(name="RewriterAgent", model=OPENAI_DRAFT_MODEL)
    
    async def execute(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Input: {
            'document_content': str,
            'flagged_sections': List[Dict],
            'updates': List[Dict],
            'brand_voice': str (optional)
        }
        Output: {
            'rewritten_content': str,
            'changes_made': List[str],
            'quality_score': float
        }
        """
        try:
            doc_content = inputs.get("document_content", "")
            flagged = inputs.get("flagged_sections", [])
            updates = inputs.get("updates", [])
            brand_voice = inputs.get("brand_voice", "professional and clear")
            
            self.log("info", f"Rewriting doc with {len(flagged)} flagged sections...")
            
            # Build prompt for OpenAI
            prompt = self._build_rewrite_prompt(doc_content, flagged, updates, brand_voice)
            
            # Call OpenAI API
            rewritten = await self._call_openai(prompt)
            
            # Extract changes
            changes = self._extract_changes(doc_content, rewritten)
            
            self.log("info", f"Rewrite complete. {len(changes)} changes made")
            
            return {
                "status": "success",
                "rewritten_content": rewritten,
                "changes_made": changes,
                "quality_score": 0.85,  # Mock quality score
            }
        except Exception as e:
            self.log("error", f"Rewrite failed: {str(e)}")
            return {"status": "error", "error": str(e)}
    
    def _build_rewrite_prompt(self, doc: str, flagged: List[Dict], updates: List[Dict], voice: str) -> str:
        """Build GPT prompt for rewriting"""
        flagged_text = "\n".join([f"- {f['section']}: {f['reason']}" for f in flagged[:5]])
        updates_text = "\n".join([f"- {u.get('title', '')}" for u in updates[:5]])
        
        prompt = f"""You are a technical documentation expert. Rewrite the following documentation to incorporate the latest product updates.

CURRENT DOCUMENTATION:
{doc[:1000]}

FLAGGED SECTIONS NEEDING UPDATE:
{flagged_text}

PRODUCT UPDATES TO INCORPORATE:
{updates_text}

BRAND VOICE: Write in a {voice} tone. Be concise and clear.

INSTRUCTIONS:
1. Update all flagged sections based on the product updates
2. Maintain the original document structure
3. Ensure consistency with brand voice
4. Add clear examples where helpful
5. Keep it professional and actionable

REWRITTEN DOCUMENTATION:
"""
        return prompt
    
    async def _call_openai(self, prompt: str) -> str:
        """Call OpenAI API to generate rewrite"""
        try:
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a technical documentation specialist. Provide clear, concise, and accurate documentation updates."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,  # Low temperature for consistency
                max_tokens=2000,
            )
            return response.choices[0].message.content
        except Exception as e:
            self.log("error", f"OpenAI API call failed: {str(e)}")
            return f"[Failed to generate rewrite: {str(e)}]"
    
    def _extract_changes(self, original: str, rewritten: str) -> List[str]:
        """Extract what changed between original and rewritten"""
        # Simple extraction: split by common phrases
        changes = []
        if len(rewritten) > len(original):
            changes.append(f"Added {len(rewritten) - len(original)} characters of content")
        if "deprecated" in rewritten.lower() and "deprecated" not in original.lower():
            changes.append("Added deprecation notices")
        if "example" in rewritten.lower() and "example" not in original.lower():
            changes.append("Added code examples")
        
        return changes if changes else ["Content updated based on latest changes"]
