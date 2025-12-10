"""Dashboard API schemas"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class ContractTypeStats(BaseModel):
    """Statistics by contract type"""
    type: str
    count: int
    total_value: float
    percentage: float


class ContractStatusStats(BaseModel):
    """Statistics by contract status"""
    status: str
    count: int
    percentage: float


class RiskDistribution(BaseModel):
    """Risk level distribution"""
    low: int
    medium: int
    high: int
    unassessed: int


class TimelineItem(BaseModel):
    """Timeline item for contract events"""
    contract_id: str
    contract_title: str
    event_type: str  # "expiring", "renewal", "milestone"
    event_date: datetime
    days_until: int
    description: str


class TopParty(BaseModel):
    """Top party by contract count or value"""
    name: str
    contract_count: int
    total_value: float


class MonthlyTrend(BaseModel):
    """Monthly contract statistics"""
    month: str
    year: int
    contracts_added: int
    contracts_expired: int
    total_value: float


class ObligationSummary(BaseModel):
    """Summary of obligations"""
    total: int
    pending: int
    completed: int
    overdue: int
    upcoming_7_days: int


class DashboardStats(BaseModel):
    """Main dashboard statistics"""
    total_contracts: int
    active_contracts: int
    total_value: float
    currency: str = "USD"

    contracts_by_type: List[ContractTypeStats]
    contracts_by_status: List[ContractStatusStats]
    risk_distribution: RiskDistribution

    expiring_soon: int  # Within 30 days
    recently_added: int  # Last 7 days

    obligation_summary: ObligationSummary

    avg_contract_value: float
    total_parties: int


class DashboardResponse(BaseModel):
    """Full dashboard response"""
    stats: DashboardStats
    upcoming_events: List[TimelineItem]
    top_parties: List[TopParty]
    monthly_trends: List[MonthlyTrend]
    recent_contracts: List[Dict[str, Any]]
    alerts: List[Dict[str, Any]]
    last_updated: datetime


class AlertItem(BaseModel):
    """Alert or notification item"""
    id: str
    type: str  # "expiring", "overdue", "risk", "renewal"
    severity: str  # "info", "warning", "critical"
    title: str
    message: str
    contract_id: Optional[str]
    action_url: Optional[str]
    created_at: datetime
