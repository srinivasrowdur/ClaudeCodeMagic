"""Graph Service for Neo4j operations"""
import logging
from typing import Dict, Any, List, Optional
from neo4j import Session

from ..core.database import Neo4jConnection
from ..models.ontology import ContractOntology, Entity, Relationship, EntityType, RelationshipType

logger = logging.getLogger(__name__)


class GraphService:
    """Service for managing contract knowledge graph in Neo4j"""

    def __init__(self):
        """Initialize the graph service"""
        self._driver = None

    @property
    def driver(self):
        """Get Neo4j driver lazily"""
        if self._driver is None:
            self._driver = Neo4jConnection.get_driver()
        return self._driver

    def _get_session(self) -> Session:
        """Get a Neo4j session"""
        return self.driver.session()

    async def initialize_schema(self):
        """Initialize Neo4j schema with indexes and constraints"""
        with self._get_session() as session:
            # Create indexes for each entity type
            for entity_type in EntityType:
                try:
                    session.run(f"""
                        CREATE INDEX {entity_type.value.lower()}_id_idx IF NOT EXISTS
                        FOR (n:{entity_type.value})
                        ON (n.id)
                    """)
                    session.run(f"""
                        CREATE INDEX {entity_type.value.lower()}_name_idx IF NOT EXISTS
                        FOR (n:{entity_type.value})
                        ON (n.name)
                    """)
                except Exception as e:
                    logger.warning(f"Could not create index for {entity_type.value}: {e}")

            # Create full-text search index
            try:
                session.run("""
                    CREATE FULLTEXT INDEX contract_fulltext IF NOT EXISTS
                    FOR (n:Contract|Clause|Term|Obligation)
                    ON EACH [n.name, n.content, n.description]
                """)
            except Exception as e:
                logger.warning(f"Could not create fulltext index: {e}")

    async def store_ontology(self, ontology: ContractOntology) -> str:
        """Store extracted ontology in Neo4j"""
        with self._get_session() as session:
            # Create entities
            for entity in ontology.entities:
                self._create_entity(session, entity, ontology.contract_id)

            # Create relationships
            for relationship in ontology.relationships:
                self._create_relationship(session, relationship)

            logger.info(
                f"Stored ontology for contract {ontology.contract_id}: "
                f"{len(ontology.entities)} entities, {len(ontology.relationships)} relationships"
            )

            return ontology.contract_id

    def _create_entity(self, session: Session, entity: Entity, contract_id: str):
        """Create an entity node in Neo4j"""
        properties = {
            "id": entity.id,
            "name": entity.name,
            "contract_id": contract_id,
            "confidence": entity.confidence,
            **entity.properties
        }

        if entity.source_text:
            properties["source_text"] = entity.source_text

        props_string = ", ".join([
            f"{k}: ${k}" for k in properties.keys()
        ])

        query = f"""
            MERGE (n:{entity.type.value} {{id: $id}})
            SET n = {{{props_string}}}
            RETURN n
        """

        session.run(query, **properties)

    def _create_relationship(self, session: Session, relationship: Relationship):
        """Create a relationship in Neo4j"""
        properties = {
            "id": relationship.id,
            "confidence": relationship.confidence,
            **relationship.properties
        }

        props_string = ", ".join([
            f"{k}: ${k}" for k in properties.keys()
        ])

        query = f"""
            MATCH (a {{id: $source_id}}), (b {{id: $target_id}})
            MERGE (a)-[r:{relationship.type.value}]->(b)
            SET r = {{{props_string}}}
            RETURN r
        """

        session.run(
            query,
            source_id=relationship.source_id,
            target_id=relationship.target_id,
            **properties
        )

    async def get_contract_graph(self, contract_id: str) -> Dict[str, Any]:
        """Get the full graph for a contract"""
        with self._get_session() as session:
            # Get all nodes
            nodes_result = session.run("""
                MATCH (n)
                WHERE n.contract_id = $contract_id
                RETURN n, labels(n) as labels
            """, contract_id=contract_id)

            nodes = []
            for record in nodes_result:
                node = dict(record["n"])
                node["labels"] = record["labels"]
                nodes.append(node)

            # Get all relationships
            rels_result = session.run("""
                MATCH (a)-[r]->(b)
                WHERE a.contract_id = $contract_id OR b.contract_id = $contract_id
                RETURN a.id as source, type(r) as type, b.id as target, properties(r) as properties
            """, contract_id=contract_id)

            relationships = []
            for record in rels_result:
                relationships.append({
                    "source": record["source"],
                    "type": record["type"],
                    "target": record["target"],
                    "properties": dict(record["properties"])
                })

            return {
                "contract_id": contract_id,
                "nodes": nodes,
                "relationships": relationships
            }

    async def search_graph(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search the knowledge graph using full-text search"""
        with self._get_session() as session:
            try:
                result = session.run("""
                    CALL db.index.fulltext.queryNodes("contract_fulltext", $query)
                    YIELD node, score
                    RETURN node, labels(node) as labels, score
                    ORDER BY score DESC
                    LIMIT $limit
                """, query=query, limit=limit)

                return [
                    {
                        "node": dict(record["node"]),
                        "labels": record["labels"],
                        "score": record["score"]
                    }
                    for record in result
                ]
            except Exception as e:
                logger.warning(f"Fulltext search failed, using basic search: {e}")
                # Fallback to basic search
                result = session.run("""
                    MATCH (n)
                    WHERE n.name CONTAINS $query OR n.content CONTAINS $query
                    RETURN n as node, labels(n) as labels, 1.0 as score
                    LIMIT $limit
                """, query=query, limit=limit)

                return [
                    {
                        "node": dict(record["node"]),
                        "labels": record["labels"],
                        "score": record["score"]
                    }
                    for record in result
                ]

    async def get_related_entities(
        self,
        entity_id: str,
        depth: int = 2
    ) -> Dict[str, Any]:
        """Get entities related to a given entity up to a certain depth"""
        with self._get_session() as session:
            result = session.run("""
                MATCH path = (start {id: $entity_id})-[*1..$depth]-(related)
                RETURN
                    nodes(path) as nodes,
                    relationships(path) as relationships
            """, entity_id=entity_id, depth=depth)

            all_nodes = {}
            all_relationships = []

            for record in result:
                for node in record["nodes"]:
                    node_dict = dict(node)
                    all_nodes[node_dict.get("id")] = node_dict

                for rel in record["relationships"]:
                    all_relationships.append({
                        "type": rel.type,
                        "properties": dict(rel)
                    })

            return {
                "nodes": list(all_nodes.values()),
                "relationships": all_relationships
            }

    async def get_parties_network(self, party_name: str = None) -> Dict[str, Any]:
        """Get the network of parties and their contract relationships"""
        with self._get_session() as session:
            if party_name:
                result = session.run("""
                    MATCH (p:Party {name: $party_name})-[r]-(c:Contract)-[r2]-(p2:Party)
                    RETURN p, c, p2, type(r) as rel_type
                """, party_name=party_name)
            else:
                result = session.run("""
                    MATCH (p:Party)-[r]-(c:Contract)
                    RETURN p, c, type(r) as rel_type
                    LIMIT 100
                """)

            parties = {}
            contracts = {}
            relationships = []

            for record in result:
                party = dict(record["p"])
                contract = dict(record["c"])

                parties[party.get("id")] = party
                contracts[contract.get("id")] = contract
                relationships.append({
                    "party_id": party.get("id"),
                    "contract_id": contract.get("id"),
                    "type": record["rel_type"]
                })

            return {
                "parties": list(parties.values()),
                "contracts": list(contracts.values()),
                "relationships": relationships
            }

    async def delete_contract_graph(self, contract_id: str):
        """Delete all nodes and relationships for a contract"""
        with self._get_session() as session:
            session.run("""
                MATCH (n {contract_id: $contract_id})
                DETACH DELETE n
            """, contract_id=contract_id)
            logger.info(f"Deleted graph for contract {contract_id}")

    async def get_statistics(self) -> Dict[str, Any]:
        """Get graph statistics"""
        with self._get_session() as session:
            # Count nodes by type
            node_counts = {}
            for entity_type in EntityType:
                result = session.run(f"""
                    MATCH (n:{entity_type.value})
                    RETURN count(n) as count
                """)
                node_counts[entity_type.value] = result.single()["count"]

            # Count relationships by type
            rel_result = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) as type, count(r) as count
            """)
            rel_counts = {record["type"]: record["count"] for record in rel_result}

            # Total counts
            total_nodes = sum(node_counts.values())
            total_rels = sum(rel_counts.values())

            return {
                "total_nodes": total_nodes,
                "total_relationships": total_rels,
                "nodes_by_type": node_counts,
                "relationships_by_type": rel_counts
            }
