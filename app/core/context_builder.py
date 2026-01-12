"""
Context Pack Builder - Token-Budget + Typed Chunks
"""

from typing import List, Dict
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class ContextPackBuilder:
    """
    Context Pack Builder erstellt strukturierten Kontext für LLM
    
    Features:
    - Token Budget Management (max 2-4k Tokens)
    - TYPE-Labels für jeden Chunk
    - Deduplizierung
    - Priorisierung nach Score
    """
    
    def __init__(self, token_budget: int = None):
        self.token_budget = token_budget or settings.CONTEXT_TOKEN_BUDGET
    
    def build(
        self,
        chunks: List[Dict],
        intent: str,
        include_troubleshooting: bool = False
    ) -> str:
        """
        Baut Context Pack aus Retrieved Chunks
        
        Args:
            chunks: Retrieved Chunks mit Scores
            intent: Intent für Section-Auswahl
            include_troubleshooting: Troubleshooting Section?
            
        Returns:
            Formatierter Context String
        """
        
        # Deduplizierung
        unique_chunks = self._deduplicate(chunks)
        
        # Nach Score sortieren
        sorted_chunks = sorted(
            unique_chunks,
            key=lambda x: x.get("final_score", 0),
            reverse=True
        )
        
        # Context Sections
        sections = []
        
        # 1. Rules/Guardrails
        sections.append(self._build_rules_section())
        
        # 2. Relevant Patterns
        pattern_chunks = [
            c for c in sorted_chunks
            if c.get("artifact_type") in [
                "SERVICE_PATTERN",
                "MASHUP_SEED"
            ]
        ]
        if pattern_chunks:
            sections.append(
                self._build_patterns_section(pattern_chunks[:3])
            )
        
        # 3. API/Parameter Snippets
        api_chunks = [
            c for c in sorted_chunks
            if c.get("artifact_type") == "REST_API_SNIPPET"
        ]
        if api_chunks:
            sections.append(
                self._build_api_section(api_chunks[:2])
            )
        
        # 4. Examples
        example_chunks = [
            c for c in sorted_chunks
            if c.get("artifact_type") == "EXAMPLE_SPEC"
        ]
        if example_chunks:
            sections.append(
                self._build_examples_section(example_chunks[:2])
            )
        
        # 5. Troubleshooting (optional)
        if include_troubleshooting:
            error_chunks = [
                c for c in sorted_chunks
                if c.get("artifact_type") == "ERROR_GUIDE"
            ]
            if error_chunks:
                sections.append(
                    self._build_troubleshooting_section(error_chunks[:2])
                )
        
        # 6. Definitions
        def_chunks = [
            c for c in sorted_chunks
            if c.get("artifact_type") in [
                "THING_DEFINITION",
                "SERVICE_DEFINITION",
                "PROPERTY_DEFINITION"
            ]
        ]
        if def_chunks:
            sections.append(
                self._build_definitions_section(def_chunks[:5])
            )
        
        # Zusammenbauen
        context = "-- CONTEXT START --\n\n"
        context += "\n\n".join(sections)
        context += "\n\n-- CONTEXT END --"
        
        # Token Budget prüfen (grobe Schätzung: 1 Token ≈ 4 Zeichen)
        estimated_tokens = len(context) // 4
        
        if estimated_tokens > self.token_budget:
            logger.warning(
                f"Context exceeds token budget: "
                f"{estimated_tokens} > {self.token_budget}"
            )
            # Kürzen (einfache Strategie: letzte Sections entfernen)
            context = self._truncate_context(context, self.token_budget)
        
        logger.info(
            f"Context Pack: {len(sections)} sections, "
            f"~{estimated_tokens} tokens"
        )
        
        return context
    
    def _deduplicate(self, chunks: List[Dict]) -> List[Dict]:
        """Deduplizierung basierend auf Chunk ID"""
        seen = set()
        unique = []
        
        for chunk in chunks:
            chunk_id = chunk.get("chunk_id")
            if chunk_id and chunk_id not in seen:
                seen.add(chunk_id)
                unique.append(chunk)
        
        return unique
    
    def _build_rules_section(self) -> str:
        """Rules/Guardrails Section"""
        return """[SECTION: RULES]

**Guardrails:**
- Nur Create/Update Operationen (KEIN Delete)
- Keine Permission-Escalation
- Naming Standards einhalten (CamelCase für Things, lowercase_underscore für Properties)
- Bei Unsicherheit: Rückfragen stellen statt raten
- Immer Spec-Validator nutzen vor Execution"""
    
    def _build_patterns_section(self, chunks: List[Dict]) -> str:
        """Patterns Section"""
        section = "[SECTION: PATTERNS]\n\n"
        
        for chunk in chunks:
            section += f"[CHUNK id={chunk.get('chunk_id')} score={chunk.get('final_score', 0):.3f}]\n"
            section += f"[TYPE: {chunk.get('artifact_type')}]\n"
            section += f"Entity: {chunk.get('entity_name', 'N/A')}\n"
            section += f"{chunk.get('content', '')}\n\n"
        
        return section.strip()
    
    def _build_api_section(self, chunks: List[Dict]) -> str:
        """API Snippets Section"""
        section = "[SECTION: API_SNIPPETS]\n\n"
        
        for chunk in chunks:
            section += f"[CHUNK id={chunk.get('chunk_id')} score={chunk.get('final_score', 0):.3f}]\n"
            section += f"[TYPE: REST_API_SNIPPET]\n"
            section += f"{chunk.get('content', '')}\n\n"
        
        return section.strip()
    
    def _build_examples_section(self, chunks: List[Dict]) -> str:
        """Examples Section"""
        section = "[SECTION: EXAMPLES]\n\n"
        
        for chunk in chunks:
            section += f"[CHUNK id={chunk.get('chunk_id')} score={chunk.get('final_score', 0):.3f}]\n"
            section += f"[TYPE: EXAMPLE_SPEC]\n"
            section += f"{chunk.get('content', '')}\n\n"
        
        return section.strip()
    
    def _build_troubleshooting_section(self, chunks: List[Dict]) -> str:
        """Troubleshooting Section"""
        section = "[SECTION: TROUBLESHOOTING]\n\n"
        
        for chunk in chunks:
            section += f"[CHUNK id={chunk.get('chunk_id')} score={chunk.get('final_score', 0):.3f}]\n"
            section += f"[TYPE: ERROR_GUIDE]\n"
            section += f"{chunk.get('content', '')}\n\n"
        
        return section.strip()
    
    def _build_definitions_section(self, chunks: List[Dict]) -> str:
        """Definitions Section"""
        section = "[SECTION: DEFINITIONS]\n\n"
        
        for chunk in chunks:
            section += f"[CHUNK id={chunk.get('chunk_id')} score={chunk.get('final_score', 0):.3f}]\n"
            section += f"[TYPE: {chunk.get('artifact_type')}]\n"
            section += f"Entity: {chunk.get('entity_name', 'N/A')}\n"
            section += f"{chunk.get('content', '')}\n\n"
        
        return section.strip()
    
    def _truncate_context(self, context: str, max_tokens: int) -> str:
        """Kürzt Context auf Token Budget"""
        max_chars = max_tokens * 4
        
        if len(context) <= max_chars:
            return context
        
        # Kürze und füge Hinweis hinzu
        truncated = context[:max_chars]
        truncated += "\n\n... [CONTEXT TRUNCATED DUE TO TOKEN BUDGET] ..."
        
        return truncated
