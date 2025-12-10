# Contract Management AI

An AI-powered contract management system that uses Google Gemini for intelligent contract analysis, knowledge graph extraction, and conversational AI.

## Features

- **Contract Ingestion**: Upload PDF, DOCX, DOC, or TXT contract files
- **AI-Powered Extraction**: Automatically extract metadata, parties, clauses, and obligations
- **Knowledge Graph**: Build and query a contract ontology stored in Neo4j
- **Vector Search**: Semantic search across contracts using Weaviate
- **Dashboard Analytics**: Real-time insights and statistics stored in MongoDB
- **Conversational AI**: Chat with your contracts using natural language

## Tech Stack

### Backend
- **Python 3.11+** with FastAPI
- **Google Gemini** for AI/LLM capabilities
- **Neo4j** for knowledge graph storage
- **Weaviate** for vector embeddings
- **MongoDB** for document storage and analytics

### Frontend
- **React 18** with TypeScript
- **Vite** for build tooling
- **TailwindCSS** for styling
- **React Query** for data fetching
- **Recharts** for visualizations

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Google Cloud API Key with Gemini API access

### Quick Start

1. Clone the repository:
```bash
git clone <repository-url>
cd contract-management-ai
```

2. Set up environment variables:
```bash
cp docker/.env.example docker/.env
# Edit docker/.env and add your GOOGLE_API_KEY
```

3. Start all services:
```bash
cd docker
docker-compose up -d
```

4. Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Neo4j Browser: http://localhost:7474
- API Docs: http://localhost:8000/docs

### Development Setup

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your configuration
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

### Contracts
- `POST /api/contracts/upload` - Upload a new contract
- `GET /api/contracts` - List all contracts
- `GET /api/contracts/{id}` - Get contract details
- `GET /api/contracts/search` - Search contracts
- `DELETE /api/contracts/{id}` - Delete a contract

### Chat
- `POST /api/chat` - Send a message
- `GET /api/chat/conversations` - List conversations
- `GET /api/chat/conversations/{id}` - Get conversation

### Dashboard
- `GET /api/dashboard` - Get dashboard data
- `GET /api/dashboard/stats` - Get statistics
- `GET /api/dashboard/alerts` - Get alerts

### Graph
- `GET /api/graph/contract/{id}` - Get contract graph
- `GET /api/graph/search` - Search knowledge graph
- `GET /api/graph/parties` - Get parties network

## Architecture

```
┌─────────────────┐     ┌─────────────────┐
│   React UI      │────▶│   FastAPI       │
│   (Port 3000)   │     │   (Port 8000)   │
└─────────────────┘     └────────┬────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                        │                        │
        ▼                        ▼                        ▼
┌───────────────┐      ┌───────────────┐      ┌───────────────┐
│   MongoDB     │      │    Neo4j      │      │   Weaviate    │
│  (Port 27017) │      │  (Port 7687)  │      │  (Port 8080)  │
│               │      │               │      │               │
│  - Contracts  │      │  - Knowledge  │      │  - Embeddings │
│  - Dashboard  │      │    Graph      │      │  - Semantic   │
│  - Chat       │      │  - Ontology   │      │    Search     │
└───────────────┘      └───────────────┘      └───────────────┘
```

## Contract Ontology

The system extracts the following entity types:
- Contract, Party, Person, Organization
- Clause, Obligation, Payment
- Date, Location, Asset, Service
- Term, Condition

Relationships include:
- PARTY_TO, SIGNED_BY, REPRESENTS
- CONTAINS_CLAUSE, HAS_OBLIGATION
- PAYS, RECEIVES_PAYMENT
- EFFECTIVE_FROM, EXPIRES_ON
- And more...

## License

MIT License
