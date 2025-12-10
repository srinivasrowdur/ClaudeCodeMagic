"""Vector Service for Weaviate operations"""
import logging
from typing import Dict, Any, List, Optional
import weaviate
from weaviate.classes.config import Configure, Property, DataType
from weaviate.classes.query import MetadataQuery

from ..core.database import WeaviateConnection

logger = logging.getLogger(__name__)

# Collection name for contracts
CONTRACT_COLLECTION = "Contract"
CHUNK_COLLECTION = "ContractChunk"


class VectorService:
    """Service for managing contract embeddings in Weaviate"""

    def __init__(self):
        """Initialize the vector service"""
        self._client = None

    @property
    def client(self):
        """Get Weaviate client lazily"""
        if self._client is None:
            self._client = WeaviateConnection.get_client()
        return self._client

    async def initialize_schema(self):
        """Initialize Weaviate schema for contracts"""
        try:
            # Create Contract collection if it doesn't exist
            if not self.client.collections.exists(CONTRACT_COLLECTION):
                self.client.collections.create(
                    name=CONTRACT_COLLECTION,
                    vectorizer_config=Configure.Vectorizer.none(),
                    properties=[
                        Property(name="contract_id", data_type=DataType.TEXT),
                        Property(name="title", data_type=DataType.TEXT),
                        Property(name="filename", data_type=DataType.TEXT),
                        Property(name="contract_type", data_type=DataType.TEXT),
                        Property(name="summary", data_type=DataType.TEXT),
                        Property(name="full_text", data_type=DataType.TEXT),
                        Property(name="parties", data_type=DataType.TEXT_ARRAY),
                        Property(name="effective_date", data_type=DataType.TEXT),
                        Property(name="expiration_date", data_type=DataType.TEXT),
                    ]
                )
                logger.info(f"Created {CONTRACT_COLLECTION} collection")

            # Create ContractChunk collection for granular search
            if not self.client.collections.exists(CHUNK_COLLECTION):
                self.client.collections.create(
                    name=CHUNK_COLLECTION,
                    vectorizer_config=Configure.Vectorizer.none(),
                    properties=[
                        Property(name="contract_id", data_type=DataType.TEXT),
                        Property(name="chunk_index", data_type=DataType.INT),
                        Property(name="content", data_type=DataType.TEXT),
                        Property(name="chunk_type", data_type=DataType.TEXT),
                        Property(name="clause_title", data_type=DataType.TEXT),
                    ]
                )
                logger.info(f"Created {CHUNK_COLLECTION} collection")

        except Exception as e:
            logger.error(f"Error initializing Weaviate schema: {e}")
            raise

    async def store_contract_embedding(
        self,
        contract_id: str,
        embedding: List[float],
        metadata: Dict[str, Any]
    ) -> str:
        """Store a contract with its embedding"""
        try:
            collection = self.client.collections.get(CONTRACT_COLLECTION)

            # Prepare properties
            properties = {
                "contract_id": contract_id,
                "title": metadata.get("title", ""),
                "filename": metadata.get("filename", ""),
                "contract_type": metadata.get("contract_type", ""),
                "summary": metadata.get("summary", ""),
                "full_text": metadata.get("full_text", "")[:50000],  # Limit text size
                "parties": metadata.get("parties", []),
                "effective_date": metadata.get("effective_date", ""),
                "expiration_date": metadata.get("expiration_date", ""),
            }

            # Insert with embedding
            uuid = collection.data.insert(
                properties=properties,
                vector=embedding
            )

            logger.info(f"Stored contract embedding: {contract_id}")
            return str(uuid)

        except Exception as e:
            logger.error(f"Error storing contract embedding: {e}")
            raise

    async def store_chunk_embeddings(
        self,
        contract_id: str,
        chunks: List[Dict[str, Any]]
    ) -> List[str]:
        """Store multiple chunk embeddings for a contract"""
        try:
            collection = self.client.collections.get(CHUNK_COLLECTION)
            uuids = []

            for i, chunk in enumerate(chunks):
                properties = {
                    "contract_id": contract_id,
                    "chunk_index": i,
                    "content": chunk.get("content", ""),
                    "chunk_type": chunk.get("type", "text"),
                    "clause_title": chunk.get("clause_title", ""),
                }

                uuid = collection.data.insert(
                    properties=properties,
                    vector=chunk.get("embedding", [])
                )
                uuids.append(str(uuid))

            logger.info(f"Stored {len(chunks)} chunk embeddings for contract {contract_id}")
            return uuids

        except Exception as e:
            logger.error(f"Error storing chunk embeddings: {e}")
            raise

    async def search_similar(
        self,
        query_embedding: List[float],
        limit: int = 5,
        contract_ids: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar contracts using vector similarity"""
        try:
            collection = self.client.collections.get(CONTRACT_COLLECTION)

            # Build filter if contract_ids specified
            filters = None
            if contract_ids:
                from weaviate.classes.query import Filter
                filters = Filter.by_property("contract_id").contains_any(contract_ids)

            # Perform vector search
            results = collection.query.near_vector(
                near_vector=query_embedding,
                limit=limit,
                filters=filters,
                return_metadata=MetadataQuery(distance=True)
            )

            return [
                {
                    "contract_id": obj.properties.get("contract_id"),
                    "title": obj.properties.get("title"),
                    "filename": obj.properties.get("filename"),
                    "summary": obj.properties.get("summary"),
                    "distance": obj.metadata.distance if obj.metadata else None,
                    "relevance_score": 1 - (obj.metadata.distance if obj.metadata else 0)
                }
                for obj in results.objects
            ]

        except Exception as e:
            logger.error(f"Error searching similar contracts: {e}")
            return []

    async def search_chunks(
        self,
        query_embedding: List[float],
        limit: int = 10,
        contract_ids: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar chunks for more granular results"""
        try:
            collection = self.client.collections.get(CHUNK_COLLECTION)

            # Build filter if contract_ids specified
            filters = None
            if contract_ids:
                from weaviate.classes.query import Filter
                filters = Filter.by_property("contract_id").contains_any(contract_ids)

            # Perform vector search
            results = collection.query.near_vector(
                near_vector=query_embedding,
                limit=limit,
                filters=filters,
                return_metadata=MetadataQuery(distance=True)
            )

            return [
                {
                    "contract_id": obj.properties.get("contract_id"),
                    "chunk_index": obj.properties.get("chunk_index"),
                    "content": obj.properties.get("content"),
                    "chunk_type": obj.properties.get("chunk_type"),
                    "clause_title": obj.properties.get("clause_title"),
                    "distance": obj.metadata.distance if obj.metadata else None,
                    "relevance_score": 1 - (obj.metadata.distance if obj.metadata else 0)
                }
                for obj in results.objects
            ]

        except Exception as e:
            logger.error(f"Error searching chunks: {e}")
            return []

    async def get_contract_context(
        self,
        query_embedding: List[float],
        contract_ids: List[str] = None,
        max_tokens: int = 8000
    ) -> str:
        """Get relevant context from contracts for chat"""
        # Search for relevant chunks
        chunks = await self.search_chunks(
            query_embedding=query_embedding,
            limit=20,
            contract_ids=contract_ids
        )

        # Build context string
        context_parts = []
        total_length = 0

        for chunk in chunks:
            content = chunk.get("content", "")
            clause_title = chunk.get("clause_title", "")

            if clause_title:
                chunk_text = f"[{clause_title}]\n{content}"
            else:
                chunk_text = content

            if total_length + len(chunk_text) > max_tokens * 4:  # Rough char to token ratio
                break

            context_parts.append(chunk_text)
            total_length += len(chunk_text)

        return "\n\n---\n\n".join(context_parts)

    async def delete_contract_embeddings(self, contract_id: str):
        """Delete all embeddings for a contract"""
        try:
            # Delete from Contract collection
            contract_collection = self.client.collections.get(CONTRACT_COLLECTION)
            contract_collection.data.delete_many(
                where=weaviate.classes.query.Filter.by_property("contract_id").equal(contract_id)
            )

            # Delete from ContractChunk collection
            chunk_collection = self.client.collections.get(CHUNK_COLLECTION)
            chunk_collection.data.delete_many(
                where=weaviate.classes.query.Filter.by_property("contract_id").equal(contract_id)
            )

            logger.info(f"Deleted embeddings for contract {contract_id}")

        except Exception as e:
            logger.error(f"Error deleting contract embeddings: {e}")
            raise

    async def get_statistics(self) -> Dict[str, Any]:
        """Get vector database statistics"""
        try:
            contract_collection = self.client.collections.get(CONTRACT_COLLECTION)
            chunk_collection = self.client.collections.get(CHUNK_COLLECTION)

            contract_count = contract_collection.aggregate.over_all(total_count=True)
            chunk_count = chunk_collection.aggregate.over_all(total_count=True)

            return {
                "total_contracts": contract_count.total_count,
                "total_chunks": chunk_count.total_count
            }
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {"total_contracts": 0, "total_chunks": 0}
