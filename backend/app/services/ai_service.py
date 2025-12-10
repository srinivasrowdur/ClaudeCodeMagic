"""AI Service using Google Gemini for contract analysis"""
import json
import logging
from typing import Dict, Any, List, Optional
import google.generativeai as genai

from ..core.config import settings
from ..models.contract import (
    Contract, ContractType, ContractParty, ContractClause,
    ContractObligation, ContractFinancials, ContractDates
)
from ..models.ontology import (
    ContractOntology, Entity, Relationship,
    EntityType, RelationshipType, CONTRACT_ONTOLOGY_SCHEMA
)

logger = logging.getLogger(__name__)


class AIService:
    """Service for AI-powered contract analysis using Google Gemini"""

    def __init__(self):
        """Initialize the AI service"""
        genai.configure(api_key=settings.google_api_key)
        self.model = genai.GenerativeModel(settings.gemini_model)
        self.embedding_model = "models/embedding-001"

    async def extract_contract_metadata(self, text: str) -> Dict[str, Any]:
        """Extract basic metadata from contract text"""
        prompt = f"""Analyze this contract and extract the following information in JSON format:
{{
    "title": "Contract title or name",
    "contract_type": "One of: employment, service, nda, lease, purchase, license, partnership, consulting, other",
    "summary": "Brief 2-3 sentence summary of the contract",
    "key_points": ["List of 3-5 key points"],
    "parties": [
        {{
            "name": "Party name",
            "role": "Role in contract (e.g., Buyer, Seller, Licensor)",
            "address": "Address if mentioned",
            "contact_email": "Email if mentioned",
            "representative": "Representative name if mentioned"
        }}
    ],
    "effective_date": "YYYY-MM-DD or null",
    "expiration_date": "YYYY-MM-DD or null",
    "total_value": "Numeric value or null",
    "currency": "Currency code or USD",
    "governing_law": "Jurisdiction/governing law if mentioned"
}}

Contract text:
{text[:15000]}

Return only valid JSON, no additional text."""

        try:
            response = await self.model.generate_content_async(prompt)
            result = response.text.strip()

            # Clean up JSON response
            if result.startswith("```json"):
                result = result[7:]
            if result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]

            return json.loads(result.strip())
        except Exception as e:
            logger.error(f"Error extracting metadata: {e}")
            return {}

    async def extract_clauses(self, text: str) -> List[Dict[str, Any]]:
        """Extract and analyze contract clauses"""
        prompt = f"""Analyze this contract and extract all significant clauses in JSON format:
{{
    "clauses": [
        {{
            "clause_id": "Unique identifier",
            "title": "Clause title or section name",
            "content": "Full clause text",
            "clause_type": "One of: termination, liability, indemnification, confidentiality, payment, warranty, dispute, force_majeure, amendment, assignment, notice, general",
            "risk_level": "One of: low, medium, high",
            "key_terms": ["Important terms in this clause"]
        }}
    ]
}}

Contract text:
{text[:15000]}

Return only valid JSON, no additional text."""

        try:
            response = await self.model.generate_content_async(prompt)
            result = response.text.strip()

            if result.startswith("```json"):
                result = result[7:]
            if result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]

            data = json.loads(result.strip())
            return data.get("clauses", [])
        except Exception as e:
            logger.error(f"Error extracting clauses: {e}")
            return []

    async def extract_obligations(self, text: str) -> List[Dict[str, Any]]:
        """Extract obligations from the contract"""
        prompt = f"""Analyze this contract and extract all obligations in JSON format:
{{
    "obligations": [
        {{
            "obligation_id": "Unique identifier",
            "description": "What needs to be done",
            "responsible_party": "Who is responsible",
            "due_date": "YYYY-MM-DD or null if not specified",
            "frequency": "One of: one-time, daily, weekly, monthly, quarterly, annually, ongoing",
            "type": "One of: payment, delivery, reporting, compliance, notification, other"
        }}
    ]
}}

Contract text:
{text[:15000]}

Return only valid JSON, no additional text."""

        try:
            response = await self.model.generate_content_async(prompt)
            result = response.text.strip()

            if result.startswith("```json"):
                result = result[7:]
            if result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]

            data = json.loads(result.strip())
            return data.get("obligations", [])
        except Exception as e:
            logger.error(f"Error extracting obligations: {e}")
            return []

    async def extract_ontology(self, text: str, contract_id: str) -> ContractOntology:
        """Extract knowledge graph ontology from contract"""
        schema_info = json.dumps(CONTRACT_ONTOLOGY_SCHEMA, indent=2)

        prompt = f"""Extract a knowledge graph from this contract using the following ontology schema:

{schema_info}

Return the result in this JSON format:
{{
    "entities": [
        {{
            "id": "unique_id",
            "type": "Entity type from schema",
            "name": "Entity name",
            "properties": {{"property_name": "value"}},
            "source_text": "Original text this was extracted from",
            "confidence": 0.95
        }}
    ],
    "relationships": [
        {{
            "id": "unique_id",
            "type": "Relationship type from schema",
            "source_id": "source entity id",
            "target_id": "target entity id",
            "properties": {{}},
            "confidence": 0.9
        }}
    ]
}}

Contract text:
{text[:15000]}

Return only valid JSON, no additional text."""

        try:
            response = await self.model.generate_content_async(prompt)
            result = response.text.strip()

            if result.startswith("```json"):
                result = result[7:]
            if result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]

            data = json.loads(result.strip())

            # Convert to ontology objects
            entities = []
            for e in data.get("entities", []):
                try:
                    entity = Entity(
                        id=e.get("id", ""),
                        type=EntityType(e.get("type", "Term")),
                        name=e.get("name", ""),
                        properties=e.get("properties", {}),
                        source_text=e.get("source_text"),
                        confidence=e.get("confidence", 1.0)
                    )
                    entities.append(entity)
                except Exception as entity_error:
                    logger.warning(f"Could not parse entity: {entity_error}")

            relationships = []
            for r in data.get("relationships", []):
                try:
                    rel = Relationship(
                        id=r.get("id", ""),
                        type=RelationshipType(r.get("type", "REFERENCES")),
                        source_id=r.get("source_id", ""),
                        target_id=r.get("target_id", ""),
                        properties=r.get("properties", {}),
                        confidence=r.get("confidence", 1.0)
                    )
                    relationships.append(rel)
                except Exception as rel_error:
                    logger.warning(f"Could not parse relationship: {rel_error}")

            return ContractOntology(
                contract_id=contract_id,
                entities=entities,
                relationships=relationships
            )

        except Exception as e:
            logger.error(f"Error extracting ontology: {e}")
            return ContractOntology(contract_id=contract_id)

    async def assess_risk(self, text: str, clauses: List[Dict]) -> Dict[str, Any]:
        """Perform risk assessment on the contract"""
        clauses_text = json.dumps(clauses[:10], indent=2) if clauses else "No clauses extracted"

        prompt = f"""Perform a comprehensive risk assessment on this contract:

Contract text (excerpt):
{text[:10000]}

Extracted clauses:
{clauses_text}

Return the risk assessment in this JSON format:
{{
    "overall_risk_level": "One of: low, medium, high",
    "risk_score": 0-100,
    "risk_factors": [
        {{
            "category": "Category of risk",
            "description": "Description of the risk",
            "severity": "low/medium/high",
            "mitigation": "Suggested mitigation"
        }}
    ],
    "missing_clauses": ["List of important clauses that are missing"],
    "favorable_terms": ["List of terms favorable to you"],
    "unfavorable_terms": ["List of potentially unfavorable terms"],
    "recommendations": ["List of recommendations"]
}}

Return only valid JSON, no additional text."""

        try:
            response = await self.model.generate_content_async(prompt)
            result = response.text.strip()

            if result.startswith("```json"):
                result = result[7:]
            if result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]

            return json.loads(result.strip())
        except Exception as e:
            logger.error(f"Error assessing risk: {e}")
            return {"overall_risk_level": "unknown", "risk_score": 0}

    async def generate_embeddings(self, text: str) -> List[float]:
        """Generate embeddings for text using Google's embedding model"""
        try:
            # Split text into chunks if too long
            max_chunk_size = 8000
            if len(text) > max_chunk_size:
                text = text[:max_chunk_size]

            result = genai.embed_content(
                model=self.embedding_model,
                content=text,
                task_type="retrieval_document"
            )
            return result['embedding']
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            return []

    async def chat_with_context(
        self,
        query: str,
        context: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """Generate response for chat with contract context"""
        history_text = ""
        if conversation_history:
            for msg in conversation_history[-5:]:  # Last 5 messages
                role = msg.get("role", "user")
                content = msg.get("content", "")
                history_text += f"{role.upper()}: {content}\n"

        prompt = f"""You are a helpful AI assistant specialized in contract analysis.
Use the following contract context to answer the user's question accurately.
If the answer cannot be found in the context, say so clearly.

Contract Context:
{context[:12000]}

{f"Conversation History:{chr(10)}{history_text}" if history_text else ""}

User Question: {query}

Provide a helpful, accurate response based on the contract context."""

        try:
            response = await self.model.generate_content_async(prompt)
            return response.text.strip()
        except Exception as e:
            logger.error(f"Error in chat: {e}")
            return "I apologize, but I encountered an error processing your question. Please try again."

    async def generate_suggested_questions(self, contract_summary: str) -> List[str]:
        """Generate suggested questions based on contract content"""
        prompt = f"""Based on this contract summary, generate 5 helpful questions a user might want to ask:

Contract Summary:
{contract_summary}

Return as a JSON array of strings:
["Question 1", "Question 2", ...]

Return only the JSON array, no additional text."""

        try:
            response = await self.model.generate_content_async(prompt)
            result = response.text.strip()

            if result.startswith("```json"):
                result = result[7:]
            if result.startswith("```"):
                result = result[3:]
            if result.endswith("```"):
                result = result[:-3]

            return json.loads(result.strip())
        except Exception as e:
            logger.error(f"Error generating questions: {e}")
            return [
                "What are the key terms of this contract?",
                "What are my obligations under this contract?",
                "When does this contract expire?",
                "What are the payment terms?",
                "What are the termination conditions?"
            ]
