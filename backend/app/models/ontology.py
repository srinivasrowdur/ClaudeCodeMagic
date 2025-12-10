"""Contract Ontology for Knowledge Graph"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from enum import Enum


class EntityType(str, Enum):
    """Types of entities in the contract ontology"""
    CONTRACT = "Contract"
    PARTY = "Party"
    PERSON = "Person"
    ORGANIZATION = "Organization"
    CLAUSE = "Clause"
    OBLIGATION = "Obligation"
    PAYMENT = "Payment"
    DATE = "Date"
    LOCATION = "Location"
    ASSET = "Asset"
    SERVICE = "Service"
    TERM = "Term"
    CONDITION = "Condition"


class RelationshipType(str, Enum):
    """Types of relationships in the contract ontology"""
    # Party relationships
    PARTY_TO = "PARTY_TO"
    SIGNED_BY = "SIGNED_BY"
    REPRESENTS = "REPRESENTS"
    EMPLOYED_BY = "EMPLOYED_BY"

    # Clause relationships
    CONTAINS_CLAUSE = "CONTAINS_CLAUSE"
    REFERENCES = "REFERENCES"
    MODIFIES = "MODIFIES"
    SUPERSEDES = "SUPERSEDES"

    # Obligation relationships
    HAS_OBLIGATION = "HAS_OBLIGATION"
    OBLIGATED_TO = "OBLIGATED_TO"
    BENEFITS_FROM = "BENEFITS_FROM"

    # Financial relationships
    PAYS = "PAYS"
    RECEIVES_PAYMENT = "RECEIVES_PAYMENT"
    HAS_VALUE = "HAS_VALUE"

    # Temporal relationships
    EFFECTIVE_FROM = "EFFECTIVE_FROM"
    EXPIRES_ON = "EXPIRES_ON"
    DUE_ON = "DUE_ON"

    # Asset/Service relationships
    COVERS_ASSET = "COVERS_ASSET"
    PROVIDES_SERVICE = "PROVIDES_SERVICE"
    RECEIVES_SERVICE = "RECEIVES_SERVICE"

    # Conditional relationships
    DEPENDS_ON = "DEPENDS_ON"
    TRIGGERS = "TRIGGERS"
    TERMINATES_IF = "TERMINATES_IF"


class Entity(BaseModel):
    """Entity in the knowledge graph"""
    id: str
    type: EntityType
    name: str
    properties: Dict[str, Any] = {}
    source_text: Optional[str] = None
    confidence: float = 1.0


class Relationship(BaseModel):
    """Relationship between entities"""
    id: str
    type: RelationshipType
    source_id: str
    target_id: str
    properties: Dict[str, Any] = {}
    confidence: float = 1.0


class ContractOntology(BaseModel):
    """Complete ontology extracted from a contract"""
    contract_id: str
    entities: List[Entity] = []
    relationships: List[Relationship] = []

    def to_cypher_statements(self) -> List[str]:
        """Convert ontology to Neo4j Cypher statements"""
        statements = []

        # Create entity nodes
        for entity in self.entities:
            props = ", ".join([
                f'{k}: "{v}"' if isinstance(v, str) else f'{k}: {v}'
                for k, v in entity.properties.items()
            ])
            props_str = f", {props}" if props else ""
            stmt = f'CREATE (n:{entity.type.value} {{id: "{entity.id}", name: "{entity.name}"{props_str}}})'
            statements.append(stmt)

        # Create relationships
        for rel in self.relationships:
            props = ", ".join([
                f'{k}: "{v}"' if isinstance(v, str) else f'{k}: {v}'
                for k, v in rel.properties.items()
            ])
            props_str = f" {{{props}}}" if props else ""
            stmt = f'''
            MATCH (a {{id: "{rel.source_id}"}}), (b {{id: "{rel.target_id}"}})
            CREATE (a)-[r:{rel.type.value}{props_str}]->(b)
            '''
            statements.append(stmt)

        return statements

    def get_entities_by_type(self, entity_type: EntityType) -> List[Entity]:
        """Get all entities of a specific type"""
        return [e for e in self.entities if e.type == entity_type]

    def get_relationships_for_entity(self, entity_id: str) -> List[Relationship]:
        """Get all relationships involving an entity"""
        return [
            r for r in self.relationships
            if r.source_id == entity_id or r.target_id == entity_id
        ]


# Ontology schema for AI extraction prompt
CONTRACT_ONTOLOGY_SCHEMA = {
    "entities": {
        EntityType.CONTRACT: {
            "description": "The contract document itself",
            "properties": ["title", "type", "status", "governing_law", "jurisdiction"]
        },
        EntityType.PARTY: {
            "description": "A party to the contract",
            "properties": ["name", "role", "type"]
        },
        EntityType.ORGANIZATION: {
            "description": "A company or organization",
            "properties": ["name", "registration_number", "address", "country"]
        },
        EntityType.PERSON: {
            "description": "An individual person",
            "properties": ["name", "title", "role"]
        },
        EntityType.CLAUSE: {
            "description": "A clause or section of the contract",
            "properties": ["number", "title", "type", "risk_level"]
        },
        EntityType.OBLIGATION: {
            "description": "An obligation or duty",
            "properties": ["description", "type", "deadline", "frequency"]
        },
        EntityType.PAYMENT: {
            "description": "A payment term or amount",
            "properties": ["amount", "currency", "due_date", "frequency", "conditions"]
        },
        EntityType.DATE: {
            "description": "An important date",
            "properties": ["date", "type", "description"]
        },
        EntityType.ASSET: {
            "description": "An asset covered by the contract",
            "properties": ["name", "type", "value", "description"]
        },
        EntityType.SERVICE: {
            "description": "A service being provided",
            "properties": ["name", "description", "scope"]
        },
        EntityType.TERM: {
            "description": "A key term or definition",
            "properties": ["term", "definition"]
        },
        EntityType.CONDITION: {
            "description": "A condition or requirement",
            "properties": ["description", "type", "consequence"]
        }
    },
    "relationships": {
        rel.value: rel.name.replace("_", " ").title()
        for rel in RelationshipType
    }
}
