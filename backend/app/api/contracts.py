"""Contract API endpoints"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, BackgroundTasks
from typing import Optional, List

from ..models.contract import ContractStatus, ContractType
from ..schemas.contract import (
    ContractUploadResponse, ContractResponse, ContractListResponse,
    ContractAnalysisResponse, ContractSearchResponse, ContractSearchResult
)
from ..services.contract_service import ContractService

router = APIRouter(prefix="/contracts", tags=["contracts"])
contract_service = ContractService()


@router.post("/upload", response_model=ContractUploadResponse)
async def upload_contract(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Upload a new contract document"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    # Check file extension
    allowed_extensions = {".pdf", ".docx", ".doc", ".txt"}
    ext = "." + file.filename.split(".")[-1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    try:
        # Read file content
        content = await file.read()

        # Create contract
        contract = await contract_service.create_contract(
            file_content=content,
            original_filename=file.filename
        )

        # Process in background
        background_tasks.add_task(
            contract_service.process_contract,
            contract.id
        )

        return ContractUploadResponse(
            id=contract.id,
            filename=contract.filename,
            status=contract.status,
            message="Contract uploaded successfully. Processing started."
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("/", response_model=ContractListResponse)
async def list_contracts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    contract_type: Optional[ContractType] = None,
    status: Optional[ContractStatus] = None,
    search: Optional[str] = None
):
    """List all contracts with pagination and filtering"""
    result = await contract_service.list_contracts(
        page=page,
        page_size=page_size,
        contract_type=contract_type,
        status=status,
        search=search
    )

    return ContractListResponse(
        contracts=result["contracts"],
        total=result["total"],
        page=result["page"],
        page_size=result["page_size"]
    )


@router.get("/search", response_model=ContractSearchResponse)
async def search_contracts(
    query: str = Query(..., min_length=2),
    limit: int = Query(10, ge=1, le=50)
):
    """Search contracts using semantic search"""
    results = await contract_service.search_contracts(query=query, limit=limit)

    return ContractSearchResponse(
        query=query,
        results=[
            ContractSearchResult(
                contract_id=r["contract_id"],
                title=r.get("title"),
                filename=r.get("filename", ""),
                relevance_score=r.get("relevance_score", 0),
                matched_content=r.get("summary", ""),
                highlights=[]
            )
            for r in results
        ],
        total_results=len(results)
    )


@router.get("/{contract_id}")
async def get_contract(contract_id: str):
    """Get a specific contract by ID"""
    contract = await contract_service.get_contract(contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")

    return contract.model_dump()


@router.get("/{contract_id}/text")
async def get_contract_text(contract_id: str):
    """Get the full text content of a contract"""
    try:
        text = await contract_service.get_contract_text(contract_id)
        return {"contract_id": contract_id, "text": text}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{contract_id}/analysis", response_model=ContractAnalysisResponse)
async def get_contract_analysis(contract_id: str):
    """Get analysis results for a contract"""
    contract = await contract_service.get_contract(contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")

    if contract.status != ContractStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Contract not fully processed. Status: {contract.status}"
        )

    return ContractAnalysisResponse(
        contract_id=contract_id,
        entities_extracted=len(contract.parties) + len(contract.clauses),
        relationships_extracted=0,  # Would come from graph
        clauses_identified=len(contract.clauses),
        obligations_found=len(contract.obligations),
        risk_level=contract.risk_assessment.get("overall_risk_level", "unknown") if contract.risk_assessment else "unknown",
        key_insights=contract.key_points,
        recommendations=contract.risk_assessment.get("recommendations", []) if contract.risk_assessment else []
    )


@router.post("/{contract_id}/reprocess")
async def reprocess_contract(
    contract_id: str,
    background_tasks: BackgroundTasks
):
    """Reprocess a contract"""
    contract = await contract_service.get_contract(contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")

    # Process in background
    background_tasks.add_task(
        contract_service.process_contract,
        contract_id
    )

    return {"message": "Reprocessing started", "contract_id": contract_id}


@router.delete("/{contract_id}")
async def delete_contract(contract_id: str):
    """Delete a contract and all associated data"""
    try:
        await contract_service.delete_contract(contract_id)
        return {"message": "Contract deleted successfully", "contract_id": contract_id}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
