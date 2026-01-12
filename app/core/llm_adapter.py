"""
LLM Adapter für Ollama (lokal)
"""

from typing import Dict, List, Optional
import httpx
import logging
import json

from app.core.config import settings

logger = logging.getLogger(__name__)


class OllamaAdapter:
    """
    Ollama LLM Adapter - Provider-agnostisch
    Nutzt lokale Ollama Installation (kein OpenAI)
    """
    
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.embedding_model = settings.OLLAMA_EMBEDDING_MODEL
        self.client = httpx.AsyncClient(timeout=120.0)
    
    async def health_check(self) -> bool:
        """Prüft Ollama Verbindung"""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> Dict:
        """
        Text Generation mit Ollama
        
        Args:
            prompt: User Prompt
            system_prompt: System Prompt
            temperature: Temperature (0-1)
            max_tokens: Max Output Tokens
            
        Returns:
            Dict mit response, usage, etc.
        """
        
        try:
            # Ollama API Request
            payload = {
                "model": self.model,
                "prompt": prompt,
                "system": system_prompt or "",
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }
            
            response = await self.client.post(
                f"{self.base_url}/api/generate",
                json=payload
            )
            
            if response.status_code != 200:
                logger.error(f"Ollama API error: {response.text}")
                return {
                    "response": "",
                    "error": response.text,
                    "usage": {}
                }
            
            data = response.json()
            
            # Usage Tracking
            usage = {
                "prompt_tokens": data.get("prompt_eval_count", 0),
                "completion_tokens": data.get("eval_count", 0),
                "total_tokens": (
                    data.get("prompt_eval_count", 0) +
                    data.get("eval_count", 0)
                )
            }
            
            logger.info(
                f"LLM Generate: model={self.model}, "
                f"tokens={usage['total_tokens']}"
            )
            
            return {
                "response": data.get("response", ""),
                "usage": usage,
                "model": self.model
            }
            
        except Exception as e:
            logger.error(f"LLM generation error: {e}", exc_info=True)
            return {
                "response": "",
                "error": str(e),
                "usage": {}
            }
    
    async def generate_structured(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        output_schema: Optional[Dict] = None
    ) -> Dict:
        """
        Strukturierte Output Generation (JSON)
        
        Args:
            prompt: User Prompt
            system_prompt: System Prompt
            output_schema: JSON Schema für Output
            
        Returns:
            Parsed JSON Output
        """
        
        # System Prompt erweitern mit JSON Anweisung
        json_instruction = "\n\nYou MUST respond with valid JSON only. No additional text."
        
        if output_schema:
            json_instruction += f"\n\nJSON Schema:\n{json.dumps(output_schema, indent=2)}"
        
        full_system_prompt = (system_prompt or "") + json_instruction
        
        # Generate
        result = await self.generate(
            prompt=prompt,
            system_prompt=full_system_prompt,
            temperature=0.3  # Niedriger für strukturierte Outputs
        )
        
        # Parse JSON
        try:
            response_text = result.get("response", "")
            
            # Extrahiere JSON (falls mit Markdown umgeben)
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                response_text = response_text[start:end].strip()
            elif "```" in response_text:
                start = response_text.find("```") + 3
                end = response_text.find("```", start)
                response_text = response_text[start:end].strip()
            
            parsed = json.loads(response_text)
            
            return {
                "data": parsed,
                "usage": result.get("usage", {}),
                "model": self.model
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}, response: {result.get('response', '')[:200]}")
            return {
                "data": None,
                "error": f"JSON parse error: {e}",
                "usage": result.get("usage", {})
            }
    
    async def embed(self, text: str) -> List[float]:
        """
        Text Embedding mit Ollama
        
        Args:
            text: Text zum Embedden
            
        Returns:
            Embedding Vector
        """
        
        try:
            payload = {
                "model": self.embedding_model,
                "prompt": text
            }
            
            response = await self.client.post(
                f"{self.base_url}/api/embeddings",
                json=payload
            )
            
            if response.status_code != 200:
                logger.error(f"Ollama embedding error: {response.text}")
                return []
            
            data = response.json()
            embedding = data.get("embedding", [])
            
            logger.debug(f"Embedding: dim={len(embedding)}")
            
            return embedding
            
        except Exception as e:
            logger.error(f"Embedding error: {e}")
            return []
    
    async def close(self):
        """Schließt HTTP Client"""
        await self.client.aclose()
