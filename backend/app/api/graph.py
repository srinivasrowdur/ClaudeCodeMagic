"""Graph API endpoints for Neo4j knowledge graph"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from ..services.graph_service import GraphService

router = APIRouter(prefix="/graph", tags=["graph"])
graph_service = GraphService()


@router.get("/contract/{contract_id}")
async def get_contract_graph(contract_id: str):
    """Get the knowledge graph for a specific contract"""
    try:
        graph = await graph_service.get_contract_graph(contract_id)
        return graph
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Graph error: {str(e)}")


@router.get("/search")
async def search_graph(
    query: str = Query(..., min_length=2),
    limit: int = Query(10, ge=1, le=50)
):
    """Search the knowledge graph"""
    try:
        results = await graph_service.search_graph(query=query, limit=limit)
        return {"query": query, "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


@router.get("/entity/{entity_id}")
async def get_related_entities(
    entity_id: str,
    depth: int = Query(2, ge=1, le=5)
):
    """Get entities related to a given entity"""
    try:
        result = await graph_service.get_related_entities(
            entity_id=entity_id,
            depth=depth
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Entity error: {str(e)}")


@router.get("/parties")
async def get_parties_network(
    party_name: Optional[str] = None
):
    """Get network of parties and their contract relationships"""
    try:
        result = await graph_service.get_parties_network(party_name=party_name)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Parties network error: {str(e)}")


@router.get("/statistics")
async def get_graph_statistics():
    """Get statistics about the knowledge graph"""
    try:
        stats = await graph_service.get_statistics()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Statistics error: {str(e)}")


@router.delete("/contract/{contract_id}")
async def delete_contract_graph(contract_id: str):
    """Delete the graph for a specific contract"""
    try:
        await graph_service.delete_contract_graph(contract_id)
        return {"message": "Graph deleted", "contract_id": contract_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Delete error: {str(e)}")
