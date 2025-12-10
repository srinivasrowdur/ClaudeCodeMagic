"""Main FastAPI application"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .core.database import init_databases, close_databases
from .api import contracts_router, chat_router, dashboard_router, graph_router

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.debug else logging.WARNING,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting Contract Management AI...")
    await init_databases()
    logger.info("Databases initialized")

    yield

    # Shutdown
    logger.info("Shutting down Contract Management AI...")
    await close_databases()
    logger.info("Databases closed")


# Create FastAPI app
app = FastAPI(
    title="Contract Management AI",
    description="AI-powered contract management system with knowledge graph extraction",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(contracts_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(graph_router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Contract Management AI",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "services": {
            "api": "running"
        }
    }


@app.get("/api")
async def api_info():
    """API information"""
    return {
        "version": "1.0.0",
        "endpoints": {
            "contracts": "/api/contracts",
            "chat": "/api/chat",
            "dashboard": "/api/dashboard",
            "graph": "/api/graph"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    )
