"""Database connection management for Neo4j, MongoDB, and Weaviate"""
from neo4j import GraphDatabase, Driver
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
import weaviate
from typing import Optional
import logging

from .config import settings

logger = logging.getLogger(__name__)


class Neo4jConnection:
    """Neo4j database connection manager"""

    _driver: Optional[Driver] = None

    @classmethod
    def get_driver(cls) -> Driver:
        """Get or create Neo4j driver"""
        if cls._driver is None:
            cls._driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_user, settings.neo4j_password)
            )
            logger.info("Neo4j connection established")
        return cls._driver

    @classmethod
    def close(cls):
        """Close Neo4j connection"""
        if cls._driver:
            cls._driver.close()
            cls._driver = None
            logger.info("Neo4j connection closed")


class MongoDBConnection:
    """MongoDB connection manager"""

    _client: Optional[AsyncIOMotorClient] = None
    _sync_client: Optional[MongoClient] = None

    @classmethod
    def get_client(cls) -> AsyncIOMotorClient:
        """Get or create async MongoDB client"""
        if cls._client is None:
            cls._client = AsyncIOMotorClient(settings.mongodb_uri)
            logger.info("MongoDB async connection established")
        return cls._client

    @classmethod
    def get_sync_client(cls) -> MongoClient:
        """Get or create sync MongoDB client"""
        if cls._sync_client is None:
            cls._sync_client = MongoClient(settings.mongodb_uri)
            logger.info("MongoDB sync connection established")
        return cls._sync_client

    @classmethod
    def get_database(cls):
        """Get the contract management database"""
        return cls.get_client()[settings.mongodb_database]

    @classmethod
    def close(cls):
        """Close MongoDB connections"""
        if cls._client:
            cls._client.close()
            cls._client = None
        if cls._sync_client:
            cls._sync_client.close()
            cls._sync_client = None
        logger.info("MongoDB connections closed")


class WeaviateConnection:
    """Weaviate vector database connection manager"""

    _client: Optional[weaviate.WeaviateClient] = None

    @classmethod
    def get_client(cls) -> weaviate.WeaviateClient:
        """Get or create Weaviate client"""
        if cls._client is None:
            if settings.weaviate_api_key:
                cls._client = weaviate.connect_to_custom(
                    http_host=settings.weaviate_url.replace("http://", "").replace("https://", "").split(":")[0],
                    http_port=int(settings.weaviate_url.split(":")[-1]) if ":" in settings.weaviate_url.split("//")[-1] else 8080,
                    http_secure=settings.weaviate_url.startswith("https"),
                    auth_credentials=weaviate.auth.AuthApiKey(settings.weaviate_api_key)
                )
            else:
                cls._client = weaviate.connect_to_local(
                    host=settings.weaviate_url.replace("http://", "").replace("https://", "").split(":")[0],
                    port=int(settings.weaviate_url.split(":")[-1]) if ":" in settings.weaviate_url.split("//")[-1] else 8080
                )
            logger.info("Weaviate connection established")
        return cls._client

    @classmethod
    def close(cls):
        """Close Weaviate connection"""
        if cls._client:
            cls._client.close()
            cls._client = None
            logger.info("Weaviate connection closed")


# Convenience instances
neo4j_driver = Neo4jConnection
mongodb_client = MongoDBConnection
weaviate_client = WeaviateConnection


async def init_databases():
    """Initialize all database connections"""
    try:
        Neo4jConnection.get_driver()
    except Exception as e:
        logger.warning(f"Could not connect to Neo4j: {e}")

    try:
        MongoDBConnection.get_client()
    except Exception as e:
        logger.warning(f"Could not connect to MongoDB: {e}")

    try:
        WeaviateConnection.get_client()
    except Exception as e:
        logger.warning(f"Could not connect to Weaviate: {e}")


async def close_databases():
    """Close all database connections"""
    Neo4jConnection.close()
    MongoDBConnection.close()
    WeaviateConnection.close()
