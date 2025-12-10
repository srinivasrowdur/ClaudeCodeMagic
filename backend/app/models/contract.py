"""Contract data models"""
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ContractStatus(str, Enum):
    """Contract processing status"""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    EXTRACTED = "extracted"
    INDEXED = "indexed"
    COMPLETED = "completed"
    FAILED = "failed"


class ContractType(str, Enum):
    """Types of contracts"""
    EMPLOYMENT = "employment"
    SERVICE = "service"
    NDA = "nda"
    LEASE = "lease"
    PURCHASE = "purchase"
    LICENSE = "license"
    PARTNERSHIP = "partnership"
    CONSULTING = "consulting"
    OTHER = "other"


class ContractParty(BaseModel):
    """Party involved in a contract"""
    name: str
    role: str  # e.g., "Buyer", "Seller", "Licensor", "Licensee"
    address: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    representative: Optional[str] = None


class ContractClause(BaseModel):
    """Individual clause within a contract"""
    clause_id: str
    title: str
    content: str
    clause_type: str  # e.g., "termination", "liability", "payment"
    risk_level: Optional[str] = None  # "low", "medium", "high"
    key_terms: List[str] = []


class ContractObligation(BaseModel):
    """Obligation defined in the contract"""
    obligation_id: str
    description: str
    responsible_party: str
    due_date: Optional[datetime] = None
    frequency: Optional[str] = None  # "one-time", "recurring"
    status: str = "pending"


class ContractFinancials(BaseModel):
    """Financial terms of the contract"""
    total_value: Optional[float] = None
    currency: str = "USD"
    payment_terms: Optional[str] = None
    payment_schedule: List[Dict[str, Any]] = []
    penalties: List[Dict[str, Any]] = []


class ContractDates(BaseModel):
    """Important dates in the contract"""
    effective_date: Optional[datetime] = None
    expiration_date: Optional[datetime] = None
    renewal_date: Optional[datetime] = None
    termination_notice_period: Optional[int] = None  # days
    key_milestones: List[Dict[str, Any]] = []


class Contract(BaseModel):
    """Main contract model"""
    id: Optional[str] = None
    filename: str
    original_filename: str
    file_path: str
    file_type: str  # "pdf", "docx"
    file_size: int

    # Metadata
    title: Optional[str] = None
    contract_type: ContractType = ContractType.OTHER
    status: ContractStatus = ContractStatus.UPLOADED

    # Extracted data
    parties: List[ContractParty] = []
    clauses: List[ContractClause] = []
    obligations: List[ContractObligation] = []
    financials: Optional[ContractFinancials] = None
    dates: Optional[ContractDates] = None

    # Summary
    summary: Optional[str] = None
    key_points: List[str] = []
    risk_assessment: Optional[Dict[str, Any]] = None

    # Timestamps
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    processed_at: Optional[datetime] = None

    # Vector embedding reference
    vector_id: Optional[str] = None

    # Neo4j node ID
    graph_node_id: Optional[str] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
