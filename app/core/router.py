"""
Intent Router - Entscheidet Intent, RAG-Bedarf und Filter
"""

from typing import Dict, List, Optional
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class Intent(str, Enum):
    """Intent Types"""
    BUILD_THING = "build_thing"
    ADD_PROPERTY = "add_property"
    BUILD_SERVICE = "build_service"
    BUILD_MASHUP = "build_mashup"
    BUILD_INTEGRATION = "build_integration"
    TROUBLESHOOTING = "troubleshooting"
    GENERAL = "general"


class RouterOutput:
    """Router Output Model"""
    
    def __init__(
        self,
        intent: Intent,
        rag_needed: bool,
        retrieval_filters: Dict,
        question_mode: bool,
        confidence: float = 0.0
    ):
        self.intent = intent
        self.rag_needed = rag_needed
        self.retrieval_filters = retrieval_filters
        self.question_mode = question_mode
        self.confidence = confidence


class IntentRouter:
    """
    Intent Router mit heuristischer Klassifikation
    Entscheidet: Intent, RAG-Bedarf, Filter, Rückfragen
    """
    
    def __init__(self):
        self.intent_keywords = {
            Intent.BUILD_THING: [
                "baue thing", "erstelle thing", "create thing",
                "neues thing", "thing anlegen"
            ],
            Intent.ADD_PROPERTY: [
                "property", "eigenschaften", "add property",
                "füge property hinzu", "neue property"
            ],
            Intent.BUILD_SERVICE: [
                "service", "funktion", "methode",
                "baue service", "erstelle service"
            ],
            Intent.BUILD_MASHUP: [
                "mashup", "dashboard", "ui", "interface",
                "monitoring", "control panel", "liste", "table"
            ],
            Intent.BUILD_INTEGRATION: [
                "integration", "rest api", "mqtt", "polling",
                "externe api", "webhook"
            ],
            Intent.TROUBLESHOOTING: [
                "fehler", "error", "problem", "bug",
                "funktioniert nicht", "403", "404", "401"
            ]
        }
        
        self.rag_triggers = [
            "wie", "beispiel", "pattern", "best practice",
            "code", "snippet", "template", "seed"
        ]
    
    def route(self, message: str, tenant_id: Optional[str] = None) -> RouterOutput:
        """
        Hauptrouting-Logik
        
        Args:
            message: User Message
            tenant_id: Tenant ID für Filter
            
        Returns:
            RouterOutput mit Intent, RAG-Bedarf, Filter
        """
        message_lower = message.lower()
        
        # Intent Detection
        intent = self._detect_intent(message_lower)
        
        # RAG Needed?
        rag_needed = self._check_rag_needed(message_lower, intent)
        
        # Retrieval Filter
        retrieval_filters = self._build_filters(intent, tenant_id)
        
        # Question Mode?
        question_mode = self._check_question_mode(message_lower)
        
        # Confidence (heuristisch)
        confidence = self._calculate_confidence(message_lower, intent)
        
        logger.info(
            f"Router: intent={intent.value}, rag_needed={rag_needed}, "
            f"confidence={confidence:.2f}"
        )
        
        return RouterOutput(
            intent=intent,
            rag_needed=rag_needed,
            retrieval_filters=retrieval_filters,
            question_mode=question_mode,
            confidence=confidence
        )
    
    def _detect_intent(self, message: str) -> Intent:
        """Intent Detection via Keywords"""
        scores = {}
        
        for intent, keywords in self.intent_keywords.items():
            score = sum(1 for kw in keywords if kw in message)
            if score > 0:
                scores[intent] = score
        
        if not scores:
            return Intent.GENERAL
        
        # Höchster Score gewinnt
        return max(scores.items(), key=lambda x: x[1])[0]
    
    def _check_rag_needed(self, message: str, intent: Intent) -> bool:
        """Prüft ob RAG benötigt wird"""
        
        # Troubleshooting braucht immer RAG
        if intent == Intent.TROUBLESHOOTING:
            return True
        
        # Wenn RAG-Trigger-Keywords vorhanden
        if any(trigger in message for trigger in self.rag_triggers):
            return True
        
        # Build-Intents brauchen meistens RAG
        if intent in [
            Intent.BUILD_SERVICE,
            Intent.BUILD_MASHUP,
            Intent.BUILD_INTEGRATION
        ]:
            return True
        
        # General braucht kein RAG
        if intent == Intent.GENERAL:
            return False
        
        return True
    
    def _build_filters(
        self,
        intent: Intent,
        tenant_id: Optional[str]
    ) -> Dict:
        """Baut Retrieval-Filter basierend auf Intent"""
        
        filters = {
            "tenant_id": tenant_id,
            "visibility": ["public"]
        }
        
        if tenant_id:
            filters["visibility"].append("tenant-private")
        
        # Intent-spezifische Artifact Types
        artifact_types = {
            Intent.BUILD_THING: [
                "THING_DEFINITION",
                "EXAMPLE_SPEC"
            ],
            Intent.ADD_PROPERTY: [
                "PROPERTY_DEFINITION",
                "THING_DEFINITION"
            ],
            Intent.BUILD_SERVICE: [
                "SERVICE_DEFINITION",
                "SERVICE_PATTERN",
                "REST_API_SNIPPET"
            ],
            Intent.BUILD_MASHUP: [
                "MASHUP_SEED",
                "EXAMPLE_SPEC"
            ],
            Intent.BUILD_INTEGRATION: [
                "REST_API_SNIPPET",
                "SERVICE_PATTERN"
            ],
            Intent.TROUBLESHOOTING: [
                "ERROR_GUIDE",
                "SERVICE_PATTERN"
            ]
        }
        
        if intent in artifact_types:
            filters["artifact_type"] = artifact_types[intent]
        
        return filters
    
    def _check_question_mode(self, message: str) -> bool:
        """Prüft ob Rückfragen nötig sind"""
        
        # Wenn sehr kurz oder vage
        if len(message.split()) < 5:
            return True
        
        # Wenn wichtige Slots fehlen
        required_slots = [
            "thing", "service", "property", "mashup",
            "machine", "operator", "admin"
        ]
        
        if not any(slot in message for slot in required_slots):
            return True
        
        return False
    
    def _calculate_confidence(self, message: str, intent: Intent) -> float:
        """Berechnet Confidence Score"""
        
        if intent == Intent.GENERAL:
            return 0.5
        
        # Zähle Keyword-Matches
        keywords = self.intent_keywords.get(intent, [])
        matches = sum(1 for kw in keywords if kw in message)
        
        if matches == 0:
            return 0.3
        elif matches == 1:
            return 0.6
        elif matches == 2:
            return 0.8
        else:
            return 0.95
