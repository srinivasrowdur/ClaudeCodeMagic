"""Dashboard API endpoints"""
from fastapi import APIRouter, HTTPException, Query

from ..schemas.dashboard import DashboardResponse
from ..services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
dashboard_service = DashboardService()


@router.get("/", response_model=DashboardResponse)
async def get_dashboard(
    refresh: bool = Query(False, description="Force refresh cached data")
):
    """Get dashboard statistics and insights"""
    try:
        if refresh:
            return await dashboard_service.refresh_dashboard()
        return await dashboard_service.get_dashboard()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Dashboard error: {str(e)}")


@router.get("/stats")
async def get_stats():
    """Get basic statistics only"""
    try:
        dashboard = await dashboard_service.get_dashboard()
        return dashboard.stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stats error: {str(e)}")


@router.get("/alerts")
async def get_alerts():
    """Get current alerts"""
    try:
        dashboard = await dashboard_service.get_dashboard()
        return {"alerts": dashboard.alerts}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Alerts error: {str(e)}")


@router.get("/timeline")
async def get_timeline():
    """Get upcoming events timeline"""
    try:
        dashboard = await dashboard_service.get_dashboard()
        return {"events": [e.model_dump() for e in dashboard.upcoming_events]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Timeline error: {str(e)}")


@router.get("/trends")
async def get_trends():
    """Get monthly trends"""
    try:
        dashboard = await dashboard_service.get_dashboard()
        return {"trends": [t.model_dump() for t in dashboard.monthly_trends]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Trends error: {str(e)}")


@router.get("/parties")
async def get_top_parties():
    """Get top parties by contract count"""
    try:
        dashboard = await dashboard_service.get_dashboard()
        return {"parties": [p.model_dump() for p in dashboard.top_parties]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Parties error: {str(e)}")


@router.post("/refresh")
async def refresh_dashboard():
    """Force refresh all dashboard data"""
    try:
        dashboard = await dashboard_service.refresh_dashboard()
        return {"message": "Dashboard refreshed", "last_updated": dashboard.last_updated}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Refresh error: {str(e)}")
