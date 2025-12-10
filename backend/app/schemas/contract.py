"""Contract API schemas"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

from ..models.contract import ContractStatus, ContractType, ContractParty


class ContractUploadResponse(BaseModel):
    """Response after uploading a contract"""
    id: str
    filename: str
    status: ContractStatus
    message: str


class ContractSummary(BaseModel):
    """Brief contract summary for list views"""
    id: str
    title: Optional[str]
    filename: str
    contract_type: ContractType
    status: ContractStatus
    parties: List[str] = []
    effective_date: Optional[datetime]
    expiration_date: Optional[datetime]
    total_value: Optional[float]
    uploaded_at: datetime


class ContractResponse(BaseModel):
    """Full contract response"""
    id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    title: Optional[str]
    contract_type: ContractType
    status: ContractStatus
    parties: List[ContractParty]
    summary: Optional[str]
    key_points: List[str]
    risk_assessment: Optional[Dict[str, Any]]
    effective_date: Optional[datetime]
    expiration_date: Optional[datetime]
    total_value: Optional[float]
    currency: Optional[str]
    uploaded_at: datetime
    processed_at: Optional[datetime]


class ContractListResponse(BaseModel):
    """Response for listing contracts"""
    contracts: List[ContractSummary]
    total: int
    page: int
    page_size: int


class ContractAnalysisResponse(BaseModel):
    """Response for contract analysis"""
    contract_id: str
    entities_extracted: int
    relationships_extracted: int
    clauses_identified: int
    obligations_found: int
    risk_level: str
    key_insights: List[str]
    recommendations: List[str]


class ContractSearchResult(BaseModel):
    """Search result for a contract"""
    contract_id: str
    title: Optional[str]
    filename: str
    relevance_score: float
    matched_content: str
    highlights: List[str]


class ContractSearchResponse(BaseModel):
    """Response for contract search"""
    query: str
    results: List[ContractSearchResult]
    total_results: int
