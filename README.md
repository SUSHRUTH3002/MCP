# Distributed AI Trip Planner

A production-grade multi-agent AI system that orchestrates specialized agents to automate intelligent trip planning. Built with **Next.js**, **Python**, **Google Gemini LLM**, and integrates **Neo4j**, **PostgreSQL**, **VictoriaLogs**, and **OpenWeather API** through a unified conversational interface.

## 🌟 Key Features

- **🤖 Multi-Agent Orchestration**: 4 specialized AI agents (Team, Food, Travel, Analytics) coordinated by central orchestrator
- **🔗 3-Layer Protocol Integration**: AG-UI (UI-Agent), A2A (Agent-to-Agent), MCP (Data Access)
- **💬 Real-time Streaming Chat**: Interactive conversational interface with live agent status updates
- **📊 Dynamic Data Visualization**: Specialized cards for teams, food preferences, travel plans, and analytics
- **👥 Human-in-the-Loop**: Interactive forms for user input during agent workflows
- **🌐 Multi-Database Integration**: Unified access to Neo4j, PostgreSQL, VictoriaLogs, and external APIs
- **⚡ Microservices Architecture**: Independent agents running on separate ports (8000-8004)
- **🎯 Intelligent Task Decomposition**: LLM-powered query analysis and agent delegation

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                 FRONTEND (Next.js + React)                   │
│  • Real-time chat with CopilotKit                            │
│  • Dynamic data cards (Team, Food, Travel, Analytics)        │
│  • Agent communication timeline visualization                │
└─────────────────────────────────────────────────────────────┘
                            ↕ AG-UI Protocol
┌─────────────────────────────────────────────────────────────┐
│            API ROUTE (/api/copilotkit/route.ts)              │
│  • A2AMiddlewareAgent (protocol bridge)                      │
│  • HttpAgent (orchestrator connection)                       │
└─────────────────────────────────────────────────────────────┘
                            ↕ AG-UI Protocol
┌─────────────────────────────────────────────────────────────┐
│         ORCHESTRATOR (Port 8000) - Google Gemini             │
│  • Task analysis & decomposition                             │
│  • Agent coordination & synthesis                            │
│  • LLM-powered decision making                               │
└─────────────────────────────────────────────────────────────┘
                            ↕ A2A Protocol
┌─────────────────────────────────────────────────────────────┐
│               SPECIALIZED AGENTS (A2A Servers)               │
│  📋 Team Agent (Port 8001) → Neo4j (org data)                │
│  🍽️  Food Agent (Port 8002) → PostgreSQL (preferences)       │
│  ✈️  Travel Agent (Port 8003) → Weather API + trip planning  │
│  📊 Analytics Agent (Port 8004) → VictoriaLogs (insights)    │
└─────────────────────────────────────────────────────────────┘
                            ↕ MCP Protocol
┌─────────────────────────────────────────────────────────────┐
│                   DATA LAYER (MCP Server)                    │
│  • run_cypher_query (Neo4j)                                  │
│  • run_sql_query (PostgreSQL)                                │
│  • query_victorialogs (VictoriaLogs)                         │
│  • get_trip_recommendations (OpenWeather API)                │
└─────────────────────────────────────────────────────────────┘
```

## 📋 Prerequisites

1.  **Docker Desktop**: Ensure Docker is installed and running
2.  **Node.js 18+**: For frontend application
3.  **Python 3.10+**: For backend agents and orchestrator

## 🚀 Quick Start

### 1. Start Databases
```bash
docker-compose up -d
```
This starts:
- **Neo4j** (ports 7474, 7687) - Employee organizational graph
- **PostgreSQL** (port 5432) - Food preferences and trip data
- **VictoriaLogs** (port 9428) - System logs and analytics

### 2. Setup Python Environment
```bash
python -m venv venv
source venv/bin/activate  # Mac/Linux
# venv\Scripts\activate    # Windows

pip install -r requirements.txt
```

### 3. Configure Environment Variables
```bash
cp .env.example .env
```
Edit `.env` and add:
```env
GOOGLE_API_KEY=your-gemini-api-key        # Get from https://makersuite.google.com/app/apikey
OPENWEATHER_API_KEY=your-openweather-key  # Get from https://openweathermap.org/api
```

### 4. Seed Databases
```bash
# Seed Neo4j with organizational data
python src/db_utils.py

# Seed VictoriaLogs with historical logs (optional)
python data/victorialogs_init.py
```

### 5. Setup Frontend
```bash
cd frontend-new
npm install
```

### 6. Run the Complete System 🎉
```bash
cd frontend-new
npm run dev:all
```

This single command launches **all 6 services concurrently**:
- 🎯 Orchestrator (port 8000)
- 📋 Team Agent (port 8001)
- 🍽️  Food Agent (port 8002)
- ✈️  Travel Agent (port 8003)
- 📊 Analytics Agent (port 8004)
- 🌐 Next.js Frontend (port 3000)

**Access the app**: Open `http://localhost:3000` in your browser

## 💬 Example Queries

Try these in the chat interface:

### Team & Organization
- "Who are the members of Sarah's team?"
- "Get all employees under Bob Chen with their roles"
- "Show me the Alpha Team members and their emails"

### Food Preferences
- "What are Alice Johnson's food preferences?"
- "Find all employees with vegetarian restrictions"
- "Get food allergies for bob@example.com"

### Trip Planning
- "Plan a weekend trip to Paris"
- "Plan a 5-day trip to Goa for 3 people with preferences: food, culture, relaxation"
- "I want to visit Udaipur from December 20-25 with a budget of $1000"

### Combined Queries (Multi-Agent)
- "Get Sarah's team members and plan a trip to Goa considering their food preferences"
- "Find vegetarian-friendly restaurants in Mumbai for 5 people"
- "Plan a team outing to Jaipur for all members of the Beta Team"

### Analytics
- "What restaurants in Goa have vegetarian options?"
- "Show me system logs from the last 24 hours"
- "What are the most popular trip destinations?"

## 🔧 Component Details

### Frontend (`frontend-new/`)
**Tech Stack**: Next.js, React, TypeScript, TailwindCSS, CopilotKit

**Key Components**:
- `Chat.tsx` - Main chat interface with message streaming
- `TripForm.tsx` - Human-in-the-loop form for trip details
- `TeamCard.tsx` - Displays team member information
- `FoodCard.tsx` - Shows food preferences and restrictions
- `TravelCard.tsx` - Trip plans with weather and recommendations
- `AnalyticsCard.tsx` - Restaurant recommendations and logs

**API Integration**:
- `/app/api/copilotkit/route.ts` - CopilotRuntime with A2A middleware

### Orchestrator (`src/distributed/orchestrator.py`)
**Framework**: Google ADK + FastAPI

**Responsibilities**:
- Analyzes user queries with Gemini LLM
- Decomposes tasks and delegates to specialized agents
- Synthesizes responses from multiple agents
- Manages conversation flow

**Tools**:
- `send_message_to_a2a_agent` - Delegate tasks to specialized agents
- `gather_trip_details` - Trigger human-in-the-loop form

### Specialized Agents (`src/distributed/`)

#### Team Agent (Port 8001)
- **Database**: Neo4j (graph database)
- **Purpose**: Employee and organizational data queries
- **MCP Tools**: `run_cypher_query`
- **Example**: "MATCH (e:Employee)-[:WORKS_IN]->(t:Team) WHERE t.name='Alpha' RETURN e"

#### Food Agent (Port 8002)
- **Database**: PostgreSQL
- **Purpose**: Food preferences, dietary restrictions, allergies
- **MCP Tools**: `run_sql_query`
- **Example**: "SELECT * FROM dietary_restrictions WHERE employee_email='alice@example.com'"

#### Travel Agent (Port 8003)
- **External APIs**: OpenWeather API, Country Info API
- **Purpose**: Trip planning with real-time weather data
- **MCP Tools**: `get_trip_recommendations`, `get_country_info`
- **Features**: Weather forecasts, activity recommendations, packing tips

#### Analytics Agent (Port 8004)
- **Database**: VictoriaLogs
- **Purpose**: System logs, restaurant recommendations, usage analytics
- **MCP Tools**: `query_victorialogs`
- **Example**: "log_type:restaurant_recommendation AND city:Goa AND vegetarian_friendly:true"

### MCP Server (`src/mcp_server.py`)
**Framework**: FastMCP

**Exposed Tools**:
```python
@mcp.tool()
run_cypher_query(query: str) -> dict
    """Execute Cypher query against Neo4j"""

@mcp.tool()
run_sql_query(query: str) -> dict
    """Execute SQL query against PostgreSQL"""

@mcp.tool()
query_victorialogs(query: str, limit: int) -> dict
    """Query VictoriaLogs with LogsQL syntax"""

@mcp.tool()
get_trip_recommendations(location: str, num_people: int, preferences: str) -> dict
    """Get trip recommendations with real-time weather"""

@mcp.tool()
get_country_info(country_name: str) -> dict
    """Get country metadata (currency, languages, etc.)"""
```

## 🔄 Request Flow Example

**User Query**: "Plan a trip to Goa for Sarah's team"

1. **Frontend** → User types message in chat
2. **API Route** → Forwards to orchestrator via AG-UI protocol
3. **Orchestrator** → Gemini LLM analyzes query and decides to:
   - Call Team Agent to get Sarah's team members
   - Call Food Agent to get dietary preferences
   - Call Travel Agent to plan trip
   - Call Analytics Agent to find restaurants
4. **Team Agent** → Executes Cypher query on Neo4j → Returns team data
5. **Food Agent** → Executes SQL query on PostgreSQL → Returns preferences
6. **Travel Agent** → Calls OpenWeather API → Returns trip plan with weather
7. **Analytics Agent** → Queries VictoriaLogs → Returns restaurant recommendations
8. **Orchestrator** → Synthesizes all responses into cohesive trip plan
9. **Frontend** → Displays results in specialized cards + final message

**UI Updates During Execution**:
- Green cards: "Orchestrator → team_agent" (outgoing request)
- Blue cards: "team_agent → Orchestrator ✓" (completed response)
- Data cards: TeamCard, FoodCard, TravelCard, AnalyticsCard populate in real-time

## 📦 Project Structure

```
MCP/
├── frontend-new/                    # Next.js Frontend Application
│   ├── app/
│   │   ├── api/copilotkit/
│   │   │   └── route.ts            # API route with A2A middleware
│   │   ├── page.tsx                # Main page
│   │   └── layout.tsx
│   ├── components/
│   │   ├── Chat.tsx                # Main chat interface
│   │   ├── TripForm.tsx            # Human-in-the-loop form
│   │   ├── TeamCard.tsx            # Team data visualization
│   │   ├── FoodCard.tsx            # Food preferences card
│   │   ├── TravelCard.tsx          # Trip plan card
│   │   └── AnalyticsCard.tsx       # Analytics & restaurants
│   └── package.json                # npm run dev:all script
│
├── src/
│   ├── distributed/                # Distributed Agent System
│   │   ├── orchestrator.py         # Central coordinator (port 8000)
│   │   ├── team_agent.py           # Team/org agent (port 8001)
│   │   ├── food_agent.py           # Food preferences (port 8002)
│   │   ├── travel_agent.py         # Trip planning (port 8003)
│   │   └── analytics_agent.py      # Analytics/logs (port 8004)
│   ├── mcp_server.py               # MCP tool server
│   └── db_utils.py                 # Database utilities
│
├── data/
│   ├── neo4j_init.cypher           # Neo4j seed data
│   ├── postgres_init.sql           # PostgreSQL seed data
│   └── victorialogs_init.py        # VictoriaLogs seed script
│
├── docker-compose.yml              # Database orchestration
├── requirements.txt                # Python dependencies
├── END_TO_END_FLOW_DOCUMENTATION.md # Complete flow documentation
├── ARCHITECTURE.md                 # System architecture details
└── README.md                       # This file
```

## 🎯 Protocol Details

### AG-UI Protocol (Frontend ↔ Orchestrator)
- **Purpose**: UI-Agent communication
- **Features**: Streaming responses, action invocation, structured output
- **Implementation**: CopilotKit + AG-UI ADK

### A2A Protocol (Orchestrator ↔ Agents)
- **Purpose**: Agent-to-agent communication
- **Features**: Task delegation, JSON responses, status tracking
- **Implementation**: A2A SDK + A2A Middleware

### MCP Protocol (Agents ↔ Data Sources)
- **Purpose**: Standardized data access
- **Features**: Type-safe tools, error handling, connection pooling
- **Implementation**: FastMCP + Tool decorators

## 🛠️ Development Commands

### Run Everything (Recommended)
```bash
cd frontend-new
npm run dev:all
```

### Run Services Individually

**Backend Agents**:
```bash
# Terminal 1: Orchestrator
python src/distributed/orchestrator.py

# Terminal 2: Team Agent
python src/distributed/team_agent.py

# Terminal 3: Food Agent
python src/distributed/food_agent.py

# Terminal 4: Travel Agent
python src/distributed/travel_agent.py

# Terminal 5: Analytics Agent
python src/distributed/analytics_agent.py
```

**Frontend**:
```bash
cd frontend-new
npm run dev
```

### Database Management
```bash
# Start databases
docker-compose up -d

# Stop databases
docker-compose down

# View logs
docker-compose logs -f

# Reset databases
docker-compose down -v
docker-compose up -d
python src/db_utils.py
python data/victorialogs_init.py
```

## 📚 Documentation

- **[END_TO_END_FLOW_DOCUMENTATION.md](END_TO_END_FLOW_DOCUMENTATION.md)** - Complete request flow with diagrams
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture details
- **[TRIP_RECOMMENDATIONS_GUIDE.md](TRIP_RECOMMENDATIONS_GUIDE.md)** - Trip planning tool guide
- **[VICTORIALOGS_GUIDE.md](VICTORIALOGS_GUIDE.md)** - VictoriaLogs integration guide
- **[VICTORIALOGS_QUERIES.md](VICTORIALOGS_QUERIES.md)** - LogsQL query examples

## 🐛 Troubleshooting

### Databases not connecting
```bash
docker-compose down -v
docker-compose up -d
# Wait 30 seconds for initialization
python src/db_utils.py
```

### Port already in use
```bash
# Find and kill process on port (e.g., 8000)
lsof -ti:8000 | xargs kill -9
```

### Frontend build errors
```bash
cd frontend-new
rm -rf node_modules package-lock.json
npm install
```

### Agent not responding
- Check `.env` file has valid `GOOGLE_API_KEY`
- Verify all databases are running: `docker-compose ps`
- Check agent logs in terminal for errors

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with `npm run dev:all`
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details

## 🙏 Acknowledgments

- **Google Generative AI** - Gemini LLM
- **CopilotKit** - AG-UI framework
- **A2A SDK** - Agent-to-agent communication
- **FastMCP** - Model Context Protocol implementation
- **OpenWeather** - Weather API
- **Neo4j**, **PostgreSQL**, **VictoriaLogs** - Data layer
