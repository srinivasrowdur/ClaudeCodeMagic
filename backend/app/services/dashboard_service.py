"""Dashboard Service for analytics and insights"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from collections import defaultdict

from ..core.database import MongoDBConnection
from ..schemas.dashboard import (
    DashboardStats, DashboardResponse, ContractTypeStats,
    ContractStatusStats, RiskDistribution, TimelineItem,
    TopParty, MonthlyTrend, ObligationSummary, AlertItem
)
from ..models.contract import ContractStatus, ContractType

logger = logging.getLogger(__name__)


class DashboardService:
    """Service for generating dashboard analytics and insights"""

    def __init__(self):
        """Initialize the dashboard service"""
        self._db = None

    @property
    def db(self):
        """Get MongoDB database"""
        if self._db is None:
            self._db = MongoDBConnection.get_database()
        return self._db

    @property
    def contracts(self):
        """Get contracts collection"""
        return self.db["contracts"]

    @property
    def dashboard_cache(self):
        """Get dashboard cache collection"""
        return self.db["dashboard_cache"]

    async def get_dashboard(self, use_cache: bool = True) -> DashboardResponse:
        """Get full dashboard data"""
        # Check cache
        if use_cache:
            cached = await self._get_cached_dashboard()
            if cached:
                return cached

        # Generate fresh data
        stats = await self._calculate_stats()
        upcoming_events = await self._get_upcoming_events()
        top_parties = await self._get_top_parties()
        monthly_trends = await self._get_monthly_trends()
        recent_contracts = await self._get_recent_contracts()
        alerts = await self._generate_alerts()

        response = DashboardResponse(
            stats=stats,
            upcoming_events=upcoming_events,
            top_parties=top_parties,
            monthly_trends=monthly_trends,
            recent_contracts=recent_contracts,
            alerts=alerts,
            last_updated=datetime.utcnow()
        )

        # Cache the result
        await self._cache_dashboard(response)

        return response

    async def _calculate_stats(self) -> DashboardStats:
        """Calculate main dashboard statistics"""
        # Total contracts
        total_contracts = await self.contracts.count_documents({})

        # Active contracts (not expired)
        now = datetime.utcnow()
        active_contracts = await self.contracts.count_documents({
            "$or": [
                {"dates.expiration_date": {"$gt": now.isoformat()}},
                {"dates.expiration_date": None}
            ],
            "status": {"$ne": ContractStatus.FAILED.value}
        })

        # Contracts by type
        type_pipeline = [
            {"$group": {
                "_id": "$contract_type",
                "count": {"$sum": 1},
                "total_value": {"$sum": {"$ifNull": ["$financials.total_value", 0]}}
            }}
        ]
        type_results = await self.contracts.aggregate(type_pipeline).to_list(None)

        contracts_by_type = []
        for result in type_results:
            contracts_by_type.append(ContractTypeStats(
                type=result["_id"] or "other",
                count=result["count"],
                total_value=result["total_value"],
                percentage=(result["count"] / total_contracts * 100) if total_contracts > 0 else 0
            ))

        # Contracts by status
        status_pipeline = [
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]
        status_results = await self.contracts.aggregate(status_pipeline).to_list(None)

        contracts_by_status = []
        for result in status_results:
            contracts_by_status.append(ContractStatusStats(
                status=result["_id"] or "unknown",
                count=result["count"],
                percentage=(result["count"] / total_contracts * 100) if total_contracts > 0 else 0
            ))

        # Risk distribution
        risk_pipeline = [
            {"$group": {"_id": "$risk_assessment.overall_risk_level", "count": {"$sum": 1}}}
        ]
        risk_results = await self.contracts.aggregate(risk_pipeline).to_list(None)

        risk_counts = {r["_id"]: r["count"] for r in risk_results}
        risk_distribution = RiskDistribution(
            low=risk_counts.get("low", 0),
            medium=risk_counts.get("medium", 0),
            high=risk_counts.get("high", 0),
            unassessed=risk_counts.get(None, 0) + risk_counts.get("unknown", 0)
        )

        # Total value
        value_pipeline = [
            {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$financials.total_value", 0]}}}}
        ]
        value_result = await self.contracts.aggregate(value_pipeline).to_list(None)
        total_value = value_result[0]["total"] if value_result else 0

        # Expiring soon (30 days)
        expiring_date = (now + timedelta(days=30)).isoformat()
        expiring_soon = await self.contracts.count_documents({
            "dates.expiration_date": {
                "$gte": now.isoformat(),
                "$lte": expiring_date
            }
        })

        # Recently added (7 days)
        recent_date = (now - timedelta(days=7))
        recently_added = await self.contracts.count_documents({
            "uploaded_at": {"$gte": recent_date}
        })

        # Obligation summary
        obligation_summary = await self._calculate_obligation_summary()

        # Total parties
        parties_pipeline = [
            {"$unwind": "$parties"},
            {"$group": {"_id": "$parties.name"}},
            {"$count": "total"}
        ]
        parties_result = await self.contracts.aggregate(parties_pipeline).to_list(None)
        total_parties = parties_result[0]["total"] if parties_result else 0

        # Average contract value
        avg_value = total_value / total_contracts if total_contracts > 0 else 0

        return DashboardStats(
            total_contracts=total_contracts,
            active_contracts=active_contracts,
            total_value=total_value,
            currency="USD",
            contracts_by_type=contracts_by_type,
            contracts_by_status=contracts_by_status,
            risk_distribution=risk_distribution,
            expiring_soon=expiring_soon,
            recently_added=recently_added,
            obligation_summary=obligation_summary,
            avg_contract_value=avg_value,
            total_parties=total_parties
        )

    async def _calculate_obligation_summary(self) -> ObligationSummary:
        """Calculate obligation statistics"""
        now = datetime.utcnow()
        next_week = now + timedelta(days=7)

        # This would need proper obligation tracking
        # For now, return sample data
        return ObligationSummary(
            total=0,
            pending=0,
            completed=0,
            overdue=0,
            upcoming_7_days=0
        )

    async def _get_upcoming_events(self, days: int = 90) -> List[TimelineItem]:
        """Get upcoming contract events"""
        now = datetime.utcnow()
        end_date = now + timedelta(days=days)

        events = []

        # Get expiring contracts
        cursor = self.contracts.find({
            "dates.expiration_date": {
                "$gte": now.isoformat(),
                "$lte": end_date.isoformat()
            }
        }).sort("dates.expiration_date", 1).limit(20)

        async for doc in cursor:
            exp_date = datetime.fromisoformat(doc["dates"]["expiration_date"])
            events.append(TimelineItem(
                contract_id=str(doc["_id"]),
                contract_title=doc.get("title", doc.get("filename", "Unknown")),
                event_type="expiring",
                event_date=exp_date,
                days_until=(exp_date - now).days,
                description=f"Contract expires on {exp_date.strftime('%Y-%m-%d')}"
            ))

        return sorted(events, key=lambda x: x.event_date)[:15]

    async def _get_top_parties(self, limit: int = 10) -> List[TopParty]:
        """Get top parties by contract count and value"""
        pipeline = [
            {"$unwind": "$parties"},
            {"$group": {
                "_id": "$parties.name",
                "contract_count": {"$sum": 1},
                "total_value": {"$sum": {"$ifNull": ["$financials.total_value", 0]}}
            }},
            {"$sort": {"contract_count": -1}},
            {"$limit": limit}
        ]

        results = await self.contracts.aggregate(pipeline).to_list(None)

        return [
            TopParty(
                name=r["_id"],
                contract_count=r["contract_count"],
                total_value=r["total_value"]
            )
            for r in results if r["_id"]
        ]

    async def _get_monthly_trends(self, months: int = 12) -> List[MonthlyTrend]:
        """Get monthly contract trends"""
        now = datetime.utcnow()
        trends = []

        for i in range(months):
            month_start = datetime(now.year, now.month, 1) - timedelta(days=30 * i)
            month_end = datetime(now.year, now.month, 1) - timedelta(days=30 * (i - 1))

            added = await self.contracts.count_documents({
                "uploaded_at": {"$gte": month_start, "$lt": month_end}
            })

            expired = await self.contracts.count_documents({
                "dates.expiration_date": {
                    "$gte": month_start.isoformat(),
                    "$lt": month_end.isoformat()
                }
            })

            value_pipeline = [
                {"$match": {"uploaded_at": {"$gte": month_start, "$lt": month_end}}},
                {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$financials.total_value", 0]}}}}
            ]
            value_result = await self.contracts.aggregate(value_pipeline).to_list(None)
            total_value = value_result[0]["total"] if value_result else 0

            trends.append(MonthlyTrend(
                month=month_start.strftime("%B"),
                year=month_start.year,
                contracts_added=added,
                contracts_expired=expired,
                total_value=total_value
            ))

        return list(reversed(trends))

    async def _get_recent_contracts(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recently added contracts"""
        cursor = self.contracts.find().sort("uploaded_at", -1).limit(limit)

        contracts = []
        async for doc in cursor:
            contracts.append({
                "id": str(doc["_id"]),
                "title": doc.get("title", doc.get("filename", "Unknown")),
                "contract_type": doc.get("contract_type", "other"),
                "status": doc.get("status", "unknown"),
                "uploaded_at": doc.get("uploaded_at")
            })

        return contracts

    async def _generate_alerts(self) -> List[Dict[str, Any]]:
        """Generate system alerts"""
        now = datetime.utcnow()
        alerts = []

        # Expiring contracts (7 days)
        expiring_7_days = await self.contracts.count_documents({
            "dates.expiration_date": {
                "$gte": now.isoformat(),
                "$lte": (now + timedelta(days=7)).isoformat()
            }
        })

        if expiring_7_days > 0:
            alerts.append({
                "id": "exp_7_days",
                "type": "expiring",
                "severity": "warning",
                "title": "Contracts Expiring Soon",
                "message": f"{expiring_7_days} contract(s) expiring in the next 7 days",
                "created_at": now
            })

        # High risk contracts
        high_risk = await self.contracts.count_documents({
            "risk_assessment.overall_risk_level": "high"
        })

        if high_risk > 0:
            alerts.append({
                "id": "high_risk",
                "type": "risk",
                "severity": "critical",
                "title": "High Risk Contracts",
                "message": f"{high_risk} contract(s) identified as high risk",
                "created_at": now
            })

        # Failed processing
        failed = await self.contracts.count_documents({
            "status": ContractStatus.FAILED.value
        })

        if failed > 0:
            alerts.append({
                "id": "failed_processing",
                "type": "processing",
                "severity": "warning",
                "title": "Processing Failures",
                "message": f"{failed} contract(s) failed processing",
                "created_at": now
            })

        return alerts

    async def _get_cached_dashboard(self) -> Optional[DashboardResponse]:
        """Get cached dashboard data if valid"""
        cache = await self.dashboard_cache.find_one({"_id": "dashboard"})

        if cache:
            cached_at = cache.get("cached_at")
            if cached_at and (datetime.utcnow() - cached_at).seconds < 300:  # 5 minute cache
                try:
                    return DashboardResponse(**cache["data"])
                except Exception:
                    pass

        return None

    async def _cache_dashboard(self, response: DashboardResponse):
        """Cache dashboard data"""
        await self.dashboard_cache.update_one(
            {"_id": "dashboard"},
            {
                "$set": {
                    "data": response.model_dump(),
                    "cached_at": datetime.utcnow()
                }
            },
            upsert=True
        )

    async def refresh_dashboard(self) -> DashboardResponse:
        """Force refresh dashboard data"""
        return await self.get_dashboard(use_cache=False)
