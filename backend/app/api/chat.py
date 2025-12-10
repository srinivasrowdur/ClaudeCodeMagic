"""Chat API endpoints"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List

from ..schemas.chat import ChatRequest, ChatResponse, ConversationHistory
from ..services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])
chat_service = ChatService()


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message and get AI response about contracts"""
    try:
        response = await chat_service.chat(request)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


@router.get("/conversations")
async def list_conversations(
    limit: int = Query(20, ge=1, le=100),
    skip: int = Query(0, ge=0)
):
    """List all conversations"""
    conversations = await chat_service.list_conversations(limit=limit, skip=skip)
    return {"conversations": conversations}


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """Get a specific conversation"""
    conversation = await chat_service.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation"""
    await chat_service.delete_conversation(conversation_id)
    return {"message": "Conversation deleted", "conversation_id": conversation_id}


@router.post("/conversations/{conversation_id}/clear")
async def clear_conversation(conversation_id: str):
    """Clear messages from a conversation"""
    await chat_service.clear_conversation(conversation_id)
    return {"message": "Conversation cleared", "conversation_id": conversation_id}


@router.post("/ask")
async def quick_ask(
    question: str = Query(..., min_length=2),
    contract_ids: Optional[List[str]] = Query(None)
):
    """Quick question endpoint without conversation tracking"""
    request = ChatRequest(
        message=question,
        contract_ids=contract_ids,
        include_sources=True
    )

    try:
        response = await chat_service.chat(request)
        return {
            "question": question,
            "answer": response.message.content,
            "sources": [s.model_dump() for s in response.sources],
            "suggested_questions": response.suggested_questions
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
