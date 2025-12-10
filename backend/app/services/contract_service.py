"""Contract Service for managing contract lifecycle"""
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from bson import ObjectId

from ..core.database import MongoDBConnection
from ..core.config import settings
from ..models.contract import Contract, ContractStatus, ContractType
from .ai_service import AIService
from .document_service import DocumentService
from .graph_service import GraphService
from .vector_service import VectorService

logger = logging.getLogger(__name__)


class ContractService:
    """Service for managing contracts throughout their lifecycle"""

    def __init__(self):
        """Initialize the contract service"""
        self.ai_service = AIService()
        self.document_service = DocumentService()
        self.graph_service = GraphService()
        self.vector_service = VectorService()
        self._db = None

    @property
    def db(self):
        """Get MongoDB database"""
        if self._db is None:
            self._db = MongoDBConnection.get_database()
        return self._db

    @property
    def collection(self):
        """Get contracts collection"""
        return self.db["contracts"]

    async def create_contract(
        self,
        file_content: bytes,
        original_filename: str
    ) -> Contract:
        """Create a new contract from uploaded file"""
        # Save file
        filename, file_path, file_size = await self.document_service.save_uploaded_file(
            file_content, original_filename
        )

        # Create contract record
        contract = Contract(
            filename=filename,
            original_filename=original_filename,
            file_path=file_path,
            file_type=filename.split(".")[-1].lower(),
            file_size=file_size,
            status=ContractStatus.UPLOADED
        )

        # Save to MongoDB
        contract_dict = contract.model_dump(exclude={"id"})
        result = await self.collection.insert_one(contract_dict)
        contract.id = str(result.inserted_id)

        logger.info(f"Created contract: {contract.id}")
        return contract

    async def process_contract(self, contract_id: str) -> Contract:
        """Process a contract: extract text, metadata, embeddings, and graph"""
        # Get contract
        contract = await self.get_contract(contract_id)
        if not contract:
            raise ValueError(f"Contract not found: {contract_id}")

        try:
            # Update status
            await self._update_status(contract_id, ContractStatus.PROCESSING)

            # Extract text
            text = await self.document_service.extract_text(contract.file_path)

            # Extract metadata using AI
            metadata = await self.ai_service.extract_contract_metadata(text)

            # Extract clauses
            clauses = await self.ai_service.extract_clauses(text)

            # Extract obligations
            obligations = await self.ai_service.extract_obligations(text)

            # Risk assessment
            risk = await self.ai_service.assess_risk(text, clauses)

            # Update contract with extracted data
            update_data = {
                "title": metadata.get("title"),
                "contract_type": metadata.get("contract_type", "other"),
                "summary": metadata.get("summary"),
                "key_points": metadata.get("key_points", []),
                "parties": metadata.get("parties", []),
                "clauses": clauses,
                "obligations": obligations,
                "risk_assessment": risk,
                "status": ContractStatus.EXTRACTED.value,
                "processed_at": datetime.utcnow()
            }

            # Handle dates
            if metadata.get("effective_date"):
                update_data["dates"] = update_data.get("dates", {})
                update_data["dates"]["effective_date"] = metadata["effective_date"]

            if metadata.get("expiration_date"):
                update_data["dates"] = update_data.get("dates", {})
                update_data["dates"]["expiration_date"] = metadata["expiration_date"]

            # Handle financials
            if metadata.get("total_value"):
                update_data["financials"] = {
                    "total_value": metadata["total_value"],
                    "currency": metadata.get("currency", "USD")
                }

            await self.collection.update_one(
                {"_id": ObjectId(contract_id)},
                {"$set": update_data}
            )

            # Generate and store embeddings
            await self._process_embeddings(contract_id, text, metadata, clauses)

            # Extract and store knowledge graph
            await self._process_graph(contract_id, text)

            # Update final status
            await self._update_status(contract_id, ContractStatus.COMPLETED)

            return await self.get_contract(contract_id)

        except Exception as e:
            logger.error(f"Error processing contract {contract_id}: {e}")
            await self._update_status(contract_id, ContractStatus.FAILED)
            raise

    async def _process_embeddings(
        self,
        contract_id: str,
        text: str,
        metadata: Dict[str, Any],
        clauses: List[Dict[str, Any]]
    ):
        """Generate and store embeddings for the contract"""
        try:
            # Generate document-level embedding
            doc_embedding = await self.ai_service.generate_embeddings(text[:8000])

            # Store document embedding
            await self.vector_service.store_contract_embedding(
                contract_id=contract_id,
                embedding=doc_embedding,
                metadata={
                    "title": metadata.get("title", ""),
                    "filename": metadata.get("filename", ""),
                    "contract_type": metadata.get("contract_type", ""),
                    "summary": metadata.get("summary", ""),
                    "full_text": text,
                    "parties": [p.get("name", "") for p in metadata.get("parties", [])],
                    "effective_date": metadata.get("effective_date", ""),
                    "expiration_date": metadata.get("expiration_date", ""),
                }
            )

            # Generate chunk embeddings
            chunks = self.document_service.chunk_text(text)
            chunks_with_embeddings = []

            for chunk in chunks:
                embedding = await self.ai_service.generate_embeddings(chunk["content"])
                chunk["embedding"] = embedding
                chunks_with_embeddings.append(chunk)

            # Also add clause-level embeddings
            for clause in clauses:
                clause_text = f"{clause.get('title', '')}: {clause.get('content', '')}"
                embedding = await self.ai_service.generate_embeddings(clause_text)
                chunks_with_embeddings.append({
                    "content": clause_text,
                    "embedding": embedding,
                    "type": "clause",
                    "clause_title": clause.get("title", "")
                })

            await self.vector_service.store_chunk_embeddings(
                contract_id=contract_id,
                chunks=chunks_with_embeddings
            )

            # Update contract with vector ID
            await self.collection.update_one(
                {"_id": ObjectId(contract_id)},
                {"$set": {"vector_id": contract_id, "status": ContractStatus.INDEXED.value}}
            )

            logger.info(f"Processed embeddings for contract {contract_id}")

        except Exception as e:
            logger.error(f"Error processing embeddings: {e}")
            raise

    async def _process_graph(self, contract_id: str, text: str):
        """Extract and store knowledge graph"""
        try:
            # Extract ontology using AI
            ontology = await self.ai_service.extract_ontology(text, contract_id)

            # Store in Neo4j
            await self.graph_service.store_ontology(ontology)

            # Update contract with graph node ID
            await self.collection.update_one(
                {"_id": ObjectId(contract_id)},
                {"$set": {"graph_node_id": contract_id}}
            )

            logger.info(f"Processed graph for contract {contract_id}")

        except Exception as e:
            logger.error(f"Error processing graph: {e}")
            # Don't raise - graph is optional

    async def _update_status(self, contract_id: str, status: ContractStatus):
        """Update contract status"""
        await self.collection.update_one(
            {"_id": ObjectId(contract_id)},
            {"$set": {"status": status.value}}
        )

    async def get_contract(self, contract_id: str) -> Optional[Contract]:
        """Get a contract by ID"""
        doc = await self.collection.find_one({"_id": ObjectId(contract_id)})
        if not doc:
            return None

        doc["id"] = str(doc.pop("_id"))
        return Contract(**doc)

    async def list_contracts(
        self,
        page: int = 1,
        page_size: int = 20,
        contract_type: Optional[ContractType] = None,
        status: Optional[ContractStatus] = None,
        search: Optional[str] = None
    ) -> Dict[str, Any]:
        """List contracts with pagination and filtering"""
        query = {}

        if contract_type:
            query["contract_type"] = contract_type.value

        if status:
            query["status"] = status.value

        if search:
            query["$or"] = [
                {"title": {"$regex": search, "$options": "i"}},
                {"filename": {"$regex": search, "$options": "i"}},
                {"summary": {"$regex": search, "$options": "i"}}
            ]

        # Get total count
        total = await self.collection.count_documents(query)

        # Get paginated results
        skip = (page - 1) * page_size
        cursor = self.collection.find(query).sort("uploaded_at", -1).skip(skip).limit(page_size)

        contracts = []
        async for doc in cursor:
            doc["id"] = str(doc.pop("_id"))
            contracts.append(doc)

        return {
            "contracts": contracts,
            "total": total,
            "page": page,
            "page_size": page_size
        }

    async def delete_contract(self, contract_id: str):
        """Delete a contract and all associated data"""
        contract = await self.get_contract(contract_id)
        if not contract:
            raise ValueError(f"Contract not found: {contract_id}")

        # Delete file
        await self.document_service.delete_file(contract.file_path)

        # Delete from vector DB
        try:
            await self.vector_service.delete_contract_embeddings(contract_id)
        except Exception as e:
            logger.warning(f"Could not delete vector embeddings: {e}")

        # Delete from graph DB
        try:
            await self.graph_service.delete_contract_graph(contract_id)
        except Exception as e:
            logger.warning(f"Could not delete graph: {e}")

        # Delete from MongoDB
        await self.collection.delete_one({"_id": ObjectId(contract_id)})

        logger.info(f"Deleted contract: {contract_id}")

    async def get_contract_text(self, contract_id: str) -> str:
        """Get the full text of a contract"""
        contract = await self.get_contract(contract_id)
        if not contract:
            raise ValueError(f"Contract not found: {contract_id}")

        return await self.document_service.extract_text(contract.file_path)

    async def get_contract_graph(self, contract_id: str) -> Dict[str, Any]:
        """Get the knowledge graph for a contract"""
        return await self.graph_service.get_contract_graph(contract_id)

    async def search_contracts(
        self,
        query: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search contracts using vector similarity"""
        # Generate query embedding
        query_embedding = await self.ai_service.generate_embeddings(query)

        # Search in vector DB
        results = await self.vector_service.search_similar(
            query_embedding=query_embedding,
            limit=limit
        )

        return results
