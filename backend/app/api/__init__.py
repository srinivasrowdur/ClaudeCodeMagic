"""API routes"""
from .contracts import router as contracts_router
from .chat import router as chat_router
from .dashboard import router as dashboard_router
from .graph import router as graph_router

__all__ = [
    "contracts_router",
    "chat_router",
    "dashboard_router",
    "graph_router"
]
