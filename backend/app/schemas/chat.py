"""Chat API schemas"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from enum import Enum


class MessageRole(str, Enum):
    """Role of the message sender"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatMessage(BaseModel):
    """A single chat message"""
    role: MessageRole
    content: str
    timestamp: datetime = None
    metadata: Optional[Dict[str, Any]] = None

    def __init__(self, **data):
        if 'timestamp' not in data or data['timestamp'] is None:
            data['timestamp'] = datetime.utcnow()
        super().__init__(**data)


class ChatRequest(BaseModel):
    """Request to chat with contracts"""
    message: str
    contract_ids: Optional[List[str]] = None  # If None, search all contracts
    conversation_id: Optional[str] = None  # For continuing conversations
    include_sources: bool = True


class SourceReference(BaseModel):
    """Reference to source content"""
    contract_id: str
    contract_title: Optional[str]
    filename: str
    content_snippet: str
    relevance_score: float
    clause_reference: Optional[str] = None


class ChatResponse(BaseModel):
    """Response from chat"""
    conversation_id: str
    message: ChatMessage
    sources: List[SourceReference] = []
    related_contracts: List[str] = []
    suggested_questions: List[str] = []


class ConversationHistory(BaseModel):
    """Full conversation history"""
    conversation_id: str
    contract_ids: List[str]
    messages: List[ChatMessage]
    created_at: datetime
    updated_at: datetime


class ChatSuggestion(BaseModel):
    """Suggested question or action"""
    text: str
    type: str  # "question", "action", "clarification"
    contract_id: Optional[str] = None
