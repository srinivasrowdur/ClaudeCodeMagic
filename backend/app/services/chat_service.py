"""Chat Service for conversational AI with contracts"""
import logging
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional

from ..core.database import MongoDBConnection
from ..schemas.chat import (
    ChatRequest, ChatResponse, ChatMessage, MessageRole,
    SourceReference, ConversationHistory
)
from .ai_service import AIService
from .vector_service import VectorService
from .contract_service import ContractService

logger = logging.getLogger(__name__)


class ChatService:
    """Service for managing chat conversations with contracts"""

    def __init__(self):
        """Initialize the chat service"""
        self.ai_service = AIService()
        self.vector_service = VectorService()
        self.contract_service = ContractService()
        self._db = None

    @property
    def db(self):
        """Get MongoDB database"""
        if self._db is None:
            self._db = MongoDBConnection.get_database()
        return self._db

    @property
    def conversations(self):
        """Get conversations collection"""
        return self.db["conversations"]

    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Process a chat message and return response"""
        # Get or create conversation
        conversation_id = request.conversation_id or str(uuid.uuid4())

        # Get conversation history
        history = await self._get_conversation_history(conversation_id)

        # Generate query embedding
        query_embedding = await self.ai_service.generate_embeddings(request.message)

        # Get relevant context from contracts
        context = await self.vector_service.get_contract_context(
            query_embedding=query_embedding,
            contract_ids=request.contract_ids
        )

        # Search for relevant chunks for source references
        relevant_chunks = await self.vector_service.search_chunks(
            query_embedding=query_embedding,
            limit=5,
            contract_ids=request.contract_ids
        )

        # Build conversation history for AI
        ai_history = [
            {"role": msg.role.value, "content": msg.content}
            for msg in history
        ]

        # Generate response
        response_text = await self.ai_service.chat_with_context(
            query=request.message,
            context=context,
            conversation_history=ai_history
        )

        # Create response message
        response_message = ChatMessage(
            role=MessageRole.ASSISTANT,
            content=response_text,
            timestamp=datetime.utcnow()
        )

        # Build source references
        sources = []
        if request.include_sources:
            for chunk in relevant_chunks:
                # Get contract details
                contract = await self.contract_service.get_contract(chunk["contract_id"])
                if contract:
                    sources.append(SourceReference(
                        contract_id=chunk["contract_id"],
                        contract_title=contract.title,
                        filename=contract.filename,
                        content_snippet=chunk["content"][:200] + "..." if len(chunk["content"]) > 200 else chunk["content"],
                        relevance_score=chunk.get("relevance_score", 0),
                        clause_reference=chunk.get("clause_title")
                    ))

        # Get related contracts
        related_contracts = list(set([s.contract_id for s in sources]))

        # Generate suggested questions
        suggested_questions = await self.ai_service.generate_suggested_questions(
            context[:2000] if context else ""
        )

        # Save conversation
        await self._save_message(
            conversation_id=conversation_id,
            message=ChatMessage(
                role=MessageRole.USER,
                content=request.message,
                timestamp=datetime.utcnow()
            ),
            contract_ids=request.contract_ids or []
        )
        await self._save_message(
            conversation_id=conversation_id,
            message=response_message,
            contract_ids=request.contract_ids or []
        )

        return ChatResponse(
            conversation_id=conversation_id,
            message=response_message,
            sources=sources,
            related_contracts=related_contracts,
            suggested_questions=suggested_questions[:5]
        )

    async def _get_conversation_history(
        self,
        conversation_id: str
    ) -> List[ChatMessage]:
        """Get conversation history"""
        doc = await self.conversations.find_one({"_id": conversation_id})
        if not doc:
            return []

        messages = []
        for msg in doc.get("messages", []):
            messages.append(ChatMessage(
                role=MessageRole(msg["role"]),
                content=msg["content"],
                timestamp=msg.get("timestamp", datetime.utcnow())
            ))

        return messages

    async def _save_message(
        self,
        conversation_id: str,
        message: ChatMessage,
        contract_ids: List[str]
    ):
        """Save a message to conversation history"""
        message_doc = {
            "role": message.role.value,
            "content": message.content,
            "timestamp": message.timestamp
        }

        await self.conversations.update_one(
            {"_id": conversation_id},
            {
                "$push": {"messages": message_doc},
                "$set": {
                    "contract_ids": contract_ids,
                    "updated_at": datetime.utcnow()
                },
                "$setOnInsert": {
                    "created_at": datetime.utcnow()
                }
            },
            upsert=True
        )

    async def get_conversation(self, conversation_id: str) -> Optional[ConversationHistory]:
        """Get full conversation history"""
        doc = await self.conversations.find_one({"_id": conversation_id})
        if not doc:
            return None

        messages = [
            ChatMessage(
                role=MessageRole(msg["role"]),
                content=msg["content"],
                timestamp=msg.get("timestamp", datetime.utcnow())
            )
            for msg in doc.get("messages", [])
        ]

        return ConversationHistory(
            conversation_id=conversation_id,
            contract_ids=doc.get("contract_ids", []),
            messages=messages,
            created_at=doc.get("created_at", datetime.utcnow()),
            updated_at=doc.get("updated_at", datetime.utcnow())
        )

    async def list_conversations(
        self,
        limit: int = 20,
        skip: int = 0
    ) -> List[Dict[str, Any]]:
        """List recent conversations"""
        cursor = self.conversations.find().sort("updated_at", -1).skip(skip).limit(limit)

        conversations = []
        async for doc in cursor:
            messages = doc.get("messages", [])
            conversations.append({
                "conversation_id": doc["_id"],
                "contract_ids": doc.get("contract_ids", []),
                "message_count": len(messages),
                "last_message": messages[-1]["content"][:100] if messages else "",
                "created_at": doc.get("created_at"),
                "updated_at": doc.get("updated_at")
            })

        return conversations

    async def delete_conversation(self, conversation_id: str):
        """Delete a conversation"""
        await self.conversations.delete_one({"_id": conversation_id})
        logger.info(f"Deleted conversation: {conversation_id}")

    async def clear_conversation(self, conversation_id: str):
        """Clear messages from a conversation but keep it"""
        await self.conversations.update_one(
            {"_id": conversation_id},
            {
                "$set": {
                    "messages": [],
                    "updated_at": datetime.utcnow()
                }
            }
        )
        logger.info(f"Cleared conversation: {conversation_id}")
