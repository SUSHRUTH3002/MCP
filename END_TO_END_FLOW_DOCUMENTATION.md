# End-to-End Flow Documentation: Distributed Trip Planner

## Table of Contents
1. [System Architecture Overview](#system-architecture-overview)
2. [Protocol Integration](#protocol-integration)
3. [Complete Request Flow](#complete-request-flow)
4. [Agent-to-Agent Communication](#agent-to-agent-communication)
5. [UI Rendering & Forms](#ui-rendering--forms)
6. [Data Flow Diagrams](#data-flow-diagrams)

---

## System Architecture Overview

### Component Stack
```
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND (Next.js + React)                │
│  Components: Chat.tsx, TripForm.tsx, Cards (Team, Food, etc.)│
│  Libraries: CopilotKit, @ag-ui/client, @ag-ui/a2a-middleware│
└─────────────────────────────────────────────────────────────┘
                            ↕ HTTP (AG-UI Protocol)
┌─────────────────────────────────────────────────────────────┐
│            API ROUTE (/api/copilotkit/route.ts)             │
│  - CopilotRuntime                                           │
│  - A2AMiddlewareAgent (injects send_message_to_a2a_agent)   │
│  - HttpAgent (connects to orchestrator)                     │
└─────────────────────────────────────────────────────────────┘
                            ↕ HTTP (AG-UI Protocol)
┌─────────────────────────────────────────────────────────────┐
│          ORCHESTRATOR (orchestrator.py - Port 8000)         │
│  Framework: ag-ui-adk + ADKAgent                            │
│  LLM: Google Gemini (LlmAgent)                              │
│  Role: Coordination, task decomposition, synthesis          │
└─────────────────────────────────────────────────────────────┘
                            ↕ HTTP (A2A Protocol)
┌─────────────────────────────────────────────────────────────┐
│               SPECIALIZED AGENTS (A2A Servers)              │
│  - team_agent.py (Port 8001) - Neo4j queries                │
│  - food_agent.py (Port 8002) - PostgreSQL queries           │
│  - travel_agent.py (Port 8003) - Weather API + MCP tools    │
│  - analytics_agent.py (Port 8004) - VictoriaLogs queries    │
│  Framework: a2a-sdk + A2aAgentExecutor + Google ADK         │
└─────────────────────────────────────────────────────────────┘
                            ↕ 
┌─────────────────────────────────────────────────────────────┐
│                  DATA LAYER (MCP Server)                    │
│  mcp_server.py - Tools for database access:                 │
│  - run_cypher_query (Neo4j)                                 │
│  - run_sql_query (PostgreSQL)                               │
│  - query_victorialogs (VictoriaLogs)                        │
│  - get_trip_recommendations (OpenWeather API)               │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                      DATABASES                              │
│  - Neo4j (Graph DB - Teams, Employees, Relationships)       │
│  - PostgreSQL (Relational DB - Food, Venues, Bookings)      │
│  - VictoriaLogs (Log Analytics - System metrics, Activity)  │
│  - OpenWeather API (External - Weather forecasts)           │
└─────────────────────────────────────────────────────────────┘
```

---

## Protocol Integration

### 1. **AG-UI Protocol** (Agent-UI Communication)
**Between**: Frontend ↔ API Route ↔ Orchestrator

**Purpose**: Enables the UI to communicate with agents, send user messages, display agent responses, and render interactive UI components.

**Implementation**:
- **Frontend**: Uses `@copilotkit/react-core` and `@copilotkit/react-ui`
  - `CopilotKit` wrapper component connects to `/api/copilotkit`
  - `useCopilotChat()` hook provides message stream
  - `useCopilotAction()` hook registers actions (tools)
  
- **API Route**: [`frontend-new/app/api/copilotkit/route.ts`](frontend-new/app/api/copilotkit/route.ts)
  - `CopilotRuntime` manages the session
  - `HttpAgent` wraps the orchestrator endpoint
  - `A2AMiddlewareAgent` bridges AG-UI and A2A protocols

- **Orchestrator**: [`src/distributed/orchestrator.py`](src/distributed/orchestrator.py)
  - `ADKAgent` wraps Google's `LlmAgent`
  - `add_adk_fastapi_endpoint()` exposes AG-UI compatible endpoint
  - Receives instructions, executes LLM reasoning, invokes tools

**Key Features**:
- Streaming responses
- Action invocation (tools like `gather_trip_details`, `send_message_to_a2a_agent`)
- Structured output for UI rendering

---

### 2. **A2A Protocol** (Agent-to-Agent Communication)
**Between**: Orchestrator ↔ Specialized Agents (Team, Food, Travel, Analytics)

**Purpose**: Enables the orchestrator to delegate specialized tasks to domain-specific agents.

**Implementation**:
- **Middleware**: `A2AMiddlewareAgent` in API route
  - Automatically injects `send_message_to_a2a_agent` tool
  - Routes requests to appropriate agent URLs
  - Manages task lifecycle (pending → complete)

- **Orchestrator**: Invokes `send_message_to_a2a_agent(agentName, task)`
  - Example: `send_message_to_a2a_agent(agentName="team_agent", task="Get ALL members of Alpha Team")`

- **Specialized Agents**: Each agent runs as an A2A server
  - Framework: `A2AStarletteApplication` + `A2aAgentExecutor`
  - Exposes `AgentCard` with capabilities
  - Receives A2A requests, executes tools, returns JSON results

**A2A Request Flow**:
```
1. Orchestrator LLM decides to call send_message_to_a2a_agent
2. A2AMiddlewareAgent intercepts the call
3. Middleware makes HTTP POST to agent URL (e.g., http://localhost:8001)
4. Agent's A2aAgentExecutor receives request
5. Agent LLM processes task, invokes MCP tools
6. Agent returns JSON result
7. Middleware forwards result back to Orchestrator
8. Orchestrator synthesizes final response
```

**Key Features**:
- Asynchronous task execution
- JSON-based responses
- Agent cards with metadata (name, description, capabilities)

---

### 3. **MCP Protocol** (Model Context Protocol)
**Between**: Specialized Agents ↔ Data Sources

**Purpose**: Standardized interface for agents to access external data sources (databases, APIs).

**Implementation**: [`src/mcp_server.py`](src/mcp_server.py)
- `FastMCP` server with decorated tools:
  - `@mcp.tool() run_cypher_query()` - Neo4j queries
  - `@mcp.tool() run_sql_query()` - PostgreSQL queries
  - `@mcp.tool() query_victorialogs()` - VictoriaLogs queries
  - `@mcp.tool() get_trip_recommendations()` - Weather API + trip planning
  - `@mcp.tool() get_country_info()` - Country metadata

**Agent Integration**:
- Each agent imports MCP tools directly:
  ```python
  from mcp_server import run_cypher_query, run_sql_query, query_victorialogs
  
  agent = LlmAgent(
      tools=[run_cypher_query],  # Tool registered with LLM
      instruction="Use run_cypher_query for team data..."
  )
  ```

**Key Features**:
- Type-safe tool definitions
- Error handling and logging
- Connection pooling for databases

---

## Complete Request Flow

### Example: "Plan a trip to Goa for Sarah's team"

#### **Step 1: User Input** → Frontend
```typescript
// User types message in Chat.tsx
<CopilotChat 
  className="h-full"
  labels={{initial: "👋 Hi! I'm your Distributed Trip Planner..."}}
/>
```

#### **Step 2: Frontend → API Route** (AG-UI Protocol)
```typescript
// frontend-new/app/api/copilotkit/route.ts
const runtime = new CopilotRuntime({
  agents: { a2a_chat: a2aMiddlewareAgent }
});

// Sends POST to /api/copilotkit with:
{
  messages: [{role: "user", content: "Plan a trip to Goa for Sarah's team"}],
  agent: "a2a_chat"
}
```

#### **Step 3: API Route → Orchestrator** (AG-UI Protocol)
```typescript
// HttpAgent forwards request to orchestrator
const orchestrationAgent = new HttpAgent({
  url: "http://localhost:8000/api/copilotkit"
});

// A2AMiddlewareAgent wraps the orchestrator and injects tools
const a2aMiddlewareAgent = new A2AMiddlewareAgent({
  orchestrationAgent,
  agentUrls: [
    "http://localhost:8001", // team_agent
    "http://localhost:8002", // food_agent
    "http://localhost:8003", // travel_agent
    "http://localhost:8004"  // analytics_agent
  ]
});
```

#### **Step 4: Orchestrator Reasoning** (LLM)
```python
# src/distributed/orchestrator.py
orchestrator_llm = LlmAgent(
    name="OrchestratorAgent",
    model="gemini-2.5-pro",
    instruction="""
    You coordinate with specialized agents:
    1. team_agent - Neo4j (teams, employees)
    2. food_agent - PostgreSQL (food preferences)
    3. travel_agent - Weather + trip planning
    4. analytics_agent - VictoriaLogs (restaurant recommendations)
    
    WORKFLOW: Analyze → Decompose → Delegate → Synthesize
    """
)

# LLM decides to:
# 1. Get team members from team_agent
# 2. Get food preferences from food_agent
# 3. Plan trip with travel_agent
# 4. Get restaurant recommendations from analytics_agent
```

#### **Step 5: Orchestrator → Team Agent** (A2A Protocol)
```python
# Orchestrator invokes send_message_to_a2a_agent
send_message_to_a2a_agent(
    agentName="team_agent",
    task="Get ALL members in Sarah's team with their names and emails"
)

# A2AMiddlewareAgent routes to http://localhost:8001
```

**Frontend Visualization**:
```typescript
// Chat.tsx captures this action and displays:
<MessageToA2A args={{agentName: "team_agent", task: "Get ALL members..."}} />
// Renders green card: "Orchestrator → team_agent"
```

#### **Step 6: Team Agent Processing** (MCP)
```python
# src/distributed/team_agent.py
agent = LlmAgent(
    name='team_agent',
    tools=[run_cypher_query],  # MCP tool
    instruction="""
    Use Neo4j to query organization data.
    ALWAYS return JSON: {"members": [{"name": "...", "email": "..."}]}
    """
)

# Agent LLM generates Cypher query:
run_cypher_query(
    query="""
    MATCH (sarah:Employee {name: 'Sarah Williams'})-[:LEADS]->(t:Team)
    MATCH (e:Employee)-[:WORKS_IN]->(t)
    RETURN e.name AS name, e.email AS email
    """
)

# MCP executes query → Returns:
{
  "members": [
    {"name": "Alice Johnson", "email": "alice@example.com"},
    {"name": "Bob Smith", "email": "bob@example.com"},
    {"name": "Charlie Brown", "email": "charlie@example.com"}
  ]
}
```

#### **Step 7: Team Agent → Orchestrator** (A2A Protocol)
```python
# Agent returns JSON result to middleware
# Middleware forwards to orchestrator
# Orchestrator receives team member list
```

**Frontend Visualization**:
```typescript
// Chat.tsx detects ResultMessage and displays:
<MessageFromA2A args={{agentName: "team_agent"}} status="complete" />
// Renders blue card: "team_agent → Orchestrator ✓"

// Extracts JSON and renders TeamCard
<TeamCard data={{
  members: [
    {name: "Alice Johnson", email: "alice@example.com"},
    {name: "Bob Smith", email: "bob@example.com"},
    {name: "Charlie Brown", email: "charlie@example.com"}
  ]
}} />
```

#### **Step 8: Orchestrator → Food Agent** (A2A Protocol)
```python
# Orchestrator continues workflow
send_message_to_a2a_agent(
    agentName="food_agent",
    task="Get complete food preferences for ALL members: alice@example.com, bob@example.com, charlie@example.com"
)
```

#### **Step 9: Food Agent Processing** (MCP)
```python
# src/distributed/food_agent.py
agent = LlmAgent(
    name='food_agent',
    tools=[run_sql_query],  # MCP tool
    instruction="""
    Use PostgreSQL for food preferences.
    ALWAYS use ILIKE for case-insensitive matching.
    Return JSON: {"preferences": [{email, preferences, restrictions, allergies}]}
    """
)

# Agent generates SQL:
run_sql_query(
    query="""
    SELECT 
        dr.employee_email,
        ARRAY_AGG(DISTINCT dr.restriction_type) as restrictions,
        ARRAY_AGG(DISTINCT fa.allergen) as allergies,
        ARRAY_AGG(DISTINCT c.cuisine_name) as preferences
    FROM dietary_restrictions dr
    LEFT JOIN food_allergies fa ON dr.employee_email = fa.employee_email
    LEFT JOIN employee_food_preferences efp ON dr.employee_email = efp.employee_email
    LEFT JOIN menu_items mi ON efp.item_id = mi.item_id
    LEFT JOIN cuisines c ON mi.cuisine_id = c.cuisine_id
    WHERE dr.employee_email ILIKE ANY(ARRAY['alice@example.com', 'bob@example.com', 'charlie@example.com'])
    GROUP BY dr.employee_email
    """
)

# Returns:
{
  "preferences": [
    {"email": "alice@example.com", "preferences": ["Indian"], "restrictions": ["vegetarian"], "allergies": []},
    {"email": "bob@example.com", "preferences": ["Italian"], "restrictions": [], "allergies": ["peanuts"]},
    {"email": "charlie@example.com", "preferences": ["Chinese"], "restrictions": ["vegan"], "allergies": []}
  ]
}
```

**Frontend Visualization**:
```typescript
<FoodCard data={{
  preferences: [
    {email: "alice@example.com", preferences: ["Indian"], restrictions: ["vegetarian"]},
    {email: "bob@example.com", preferences: ["Italian"], allergies: ["peanuts"]},
    {email: "charlie@example.com", preferences: ["Chinese"], restrictions: ["vegan"]}
  ]
}} />
```

#### **Step 10: Orchestrator → Travel Agent** (A2A Protocol)
```python
send_message_to_a2a_agent(
    agentName="travel_agent",
    task="Plan a trip to Goa for 3 people with preferences: food, culture, relaxation. Consider vegetarian, vegan, and Italian cuisine options."
)
```

#### **Step 11: Travel Agent Processing** (MCP)
```python
# src/distributed/travel_agent.py
agent = LlmAgent(
    name='travel_agent',
    tools=[get_trip_recommendations, get_country_info],
    instruction="""
    Use get_trip_recommendations for trip planning with real-time weather.
    Return JSON matching TripData structure.
    """
)

# Agent calls MCP tool:
get_trip_recommendations(
    location="Goa",
    num_people=3,
    preferences="food, culture, relaxation"
)

# MCP tool:
# 1. Calls OpenWeather API for weather forecast
# 2. Generates recommendations based on preferences
# 3. Returns structured trip data:
{
  "location": "Goa",
  "trip_details": {
    "start_date": "2025-12-20",
    "end_date": "2025-12-22",
    "duration_days": 3,
    "num_people": 3,
    "preferences": ["food", "culture", "relaxation"]
  },
  "weather_forecast": {
    "summary": "Weather in Goa: clear sky, 28°C",
    "forecasts": [...]
  },
  "recommendations": [
    {"category": "Food & Dining", "suggestions": ["Try Goan seafood", "Visit local markets"]},
    {"category": "Culture & Sightseeing", "suggestions": ["Old Goa churches", "Spice plantations"]},
    {"category": "Relaxation", "suggestions": ["Beach resorts", "Sunset cruises"]}
  ],
  "tips": ["Book accommodations early", "Rent a scooter for mobility"]
}
```

**Frontend Visualization**:
```typescript
<TravelCard data={{
  location: "Goa",
  trip_details: {duration_days: 3, num_people: 3},
  weather_forecast: {summary: "Weather in Goa: clear sky, 28°C"},
  recommendations: [...],
  tips: [...]
}} />
```

#### **Step 12: Orchestrator → Analytics Agent** (A2A Protocol)
```python
send_message_to_a2a_agent(
    agentName="analytics_agent",
    task="Get restaurants in Goa with vegetarian_friendly:true and vegan options"
)
```

#### **Step 13: Analytics Agent Processing** (MCP)
```python
# src/distributed/analytics_agent.py
agent = LlmAgent(
    name='analytics_agent',
    tools=[query_victorialogs],
    instruction="""
    Query VictoriaLogs for system logs and restaurant recommendations.
    Return JSON: {query, total_results, logs, summary}
    """
)

# Agent generates LogsQL query:
query_victorialogs(
    query="log_type:restaurant_recommendation AND city:Goa AND vegetarian_friendly:true AND vegan_options:true",
    limit=10
)

# Returns:
{
  "query": "log_type:restaurant_recommendation AND city:Goa...",
  "total_results": 8,
  "logs": [
    {
      "restaurant_name": "Green Leaf Café",
      "cuisine_type": "Indian",
      "specialties": "Paneer tikka, Dosas",
      "rating": 4.5,
      "vegetarian_friendly": true,
      "vegan_options": true
    },
    ...
  ],
  "summary": "Found 8 restaurants in Goa with vegetarian and vegan options"
}
```

**Frontend Visualization**:
```typescript
<AnalyticsCard data={{
  query: "log_type:restaurant_recommendation AND city:Goa...",
  total_results: 8,
  logs: [...]
}} />
```

#### **Step 14: Orchestrator Synthesis**
```python
# Orchestrator combines all agent responses
final_response = """
Based on the information gathered:

**Team**: Sarah's team has 3 members - Alice, Bob, and Charlie.

**Food Preferences**: 
- Alice is vegetarian and prefers Indian cuisine
- Bob has peanut allergy and likes Italian food
- Charlie is vegan and enjoys Chinese cuisine

**Trip Plan to Goa** (3 days, Dec 20-22):
- Weather: Sunny, 28°C - perfect beach weather!
- Activities: Beach resorts, Old Goa churches, spice plantations, local markets
- Dining: 8 vegetarian/vegan-friendly restaurants found including Green Leaf Café

**Recommendations**:
- Book beach resort for group accommodation
- Visit Old Goa for culture, then relax at beach
- Dinner at Green Leaf Café (vegetarian & vegan options)
- Rent scooters for easy mobility

Have a wonderful trip! 🏖️
"""
```

#### **Step 15: Orchestrator → Frontend** (AG-UI Protocol)
```typescript
// API route streams response back to frontend
// CopilotChat displays final message
```

---

## Agent-to-Agent Communication

### Communication Pattern

```
┌─────────────┐                    ┌──────────────┐
│             │  send_message_to   │              │
│ Orchestrator│─────────────────→  │ Team Agent   │
│   (ADK)     │  agentName, task   │  (A2A Server)│
│             │←─────────────────  │              │
│             │  JSON response     │              │
└─────────────┘                    └──────────────┘
```

### A2A Message Structure

**Request** (Orchestrator → Agent):
```json
{
  "task": {
    "id": "task-123",
    "input": {
      "mode": "text",
      "parts": [{
        "text": "Get ALL members of Alpha Team with their names and emails"
      }]
    },
    "created": "2025-12-12T10:00:00Z"
  }
}
```

**Response** (Agent → Orchestrator):
```json
{
  "output": {
    "mode": "text",
    "parts": [{
      "text": "{\"members\": [{\"name\": \"Alice\", \"email\": \"alice@example.com\"}]}"
    }]
  },
  "status": "completed",
  "completed": "2025-12-12T10:00:05Z"
}
```

### A2A Agent Implementation

Each specialized agent follows this structure:

```python
# 1. Define LLM agent with tools
agent = LlmAgent(
    model="gemini-2.0-flash",
    name="team_agent",
    description="Manages team and organization data",
    instruction="Use run_cypher_query to access Neo4j...",
    tools=[run_cypher_query]  # MCP tools
)

# 2. Create ADK Runner
runner = Runner(
    app_name=agent.name,
    agent=agent,
    artifact_service=InMemoryArtifactService(),
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
)

# 3. Wrap in A2A Executor
executor = A2aAgentExecutor(runner=runner)

# 4. Create A2A server with AgentCard
public_agent_card = AgentCard(
    name=agent.name,
    description=agent.description,
    url=f"http://localhost:8001",
    version='1.0.0',
    defaultInputModes=['text'],
    defaultOutputModes=['text'],
    capabilities=AgentCapabilities(streaming=True),
)

# 5. Set up request handler
task_store = InMemoryTaskStore()
request_handler = DefaultRequestHandler(
    agent_executor=executor,
    task_store=task_store,
)

# 6. Create Starlette application
app = A2AStarletteApplication(
    agent_card=public_agent_card,
    http_handler=request_handler,
    extended_agent_card=public_agent_card,
)

# 7. Run server
uvicorn.run(app.build(), host="0.0.0.0", port=8001)
```

### Communication Tracking in Frontend

```typescript
// Chat.tsx tracks A2A communications
const [comms, setComms] = useState<Array<any>>([]);

// Capture outgoing requests
if (msg.actionName === "send_message_to_a2a_agent") {
  setComms(existing => [...existing, {
    id: msg.id,
    agent: msg.args.agentName,
    from: 'Orchestrator',
    to: msg.args.agentName,
    task: msg.args.task,
    status: 'pending',
    ts: Date.now()
  }]);
}

// Capture responses
if (msg.type === "ResultMessage" && msg.actionName === "send_message_to_a2a_agent") {
  setComms(existing => {
    const idx = existing.findIndex(e => 
      e.agent === msg.args.agentName && e.status === 'pending'
    );
    if (idx >= 0) {
      existing[idx] = {...existing[idx], status: 'complete'};
    }
    return [...existing];
  });
}

// Render communication timeline
comms.map(c => (
  <div>
    {/* Request card */}
    <div className="bg-green-50">
      Orchestrator → {c.agent}: {c.task}
      <span>ADK → LangGraph</span>
    </div>
    
    {/* Response card */}
    {c.status === 'complete' && (
      <div className="bg-blue-50">
        {c.agent} → Orchestrator ✓
        <span>LangGraph → ADK</span>
      </div>
    )}
  </div>
))
```

---

## UI Rendering & Forms

### Form Rendering (Human-in-the-Loop)

**Use Case**: Orchestrator needs user input for trip planning

**Implementation**: [`frontend-new/components/TripForm.tsx`](frontend-new/components/TripForm.tsx)

#### Step 1: Register Action in Frontend
```typescript
// Chat.tsx
useCopilotAction({
  name: "gather_trip_details",
  description: "Gather trip details from the user",
  parameters: [
    {name: "location", type: "string", required: false},
    {name: "numPeople", type: "number", required: false},
    {name: "budget", type: "string", required: false},
    {name: "preferences", type: "string", required: false},
  ],
  renderAndWaitForResponse: ({ args, respond }) => {
    return <TripForm args={args} respond={respond} />;
  },
});
```

#### Step 2: Orchestrator Calls Action
```python
# orchestrator.py instruction includes:
"""
If user wants to plan a trip but hasn't provided details,
call gather_trip_details() FIRST.
"""

# LLM invokes: gather_trip_details()
```

#### Step 3: Frontend Renders Form
```typescript
// TripForm.tsx
export function TripForm({ args, respond }: ActionRenderProps<any>) {
  const [formData, setFormData] = useState({
    location: args.location || "",
    numPeople: args.numPeople || 1,
    preferences: args.preferences || "",
    budget: args.budget || "",
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    respond?.(formData);  // Send data back to orchestrator
  };

  return (
    <div className="bg-white p-4 rounded-lg shadow-md">
      <h3 className="text-lg font-semibold mb-4">Trip Details</h3>
      <form onSubmit={handleSubmit}>
        <input 
          type="text" 
          value={formData.location}
          onChange={(e) => setFormData({...formData, location: e.target.value})}
          placeholder="e.g. Paris, Tokyo"
          required
        />
        <input type="number" value={formData.numPeople} ... />
        <input type="text" value={formData.budget} ... />
        <input type="text" value={formData.preferences} ... />
        <button type="submit">Submit Trip Details</button>
      </form>
    </div>
  );
}
```

#### Step 4: Form Submission → Orchestrator
```typescript
// User fills form and clicks "Submit"
respond({
  location: "Paris",
  numPeople: 4,
  budget: "$1000",
  preferences: "culture, food, shopping"
});

// Data flows back to orchestrator as action result
```

#### Step 5: Orchestrator Continues Workflow
```python
# Orchestrator receives form data
trip_details = gather_trip_details()
# {location: "Paris", numPeople: 4, budget: "$1000", preferences: "culture, food, shopping"}

# Now orchestrator has all needed info to proceed
send_message_to_a2a_agent(
    agentName="travel_agent",
    task=f"Plan a {trip_details['numPeople']}-person trip to {trip_details['location']}..."
)
```

---

### Response Rendering (Structured Data Cards)

**Data Extraction**: Frontend parses JSON from agent responses

```typescript
// Chat.tsx - Extract data from messages
useEffect(() => {
  const extractDataFromMessages = () => {
    for (let msg of visibleMessages) {
      // Check TextMessage from assistant
      if (msg.type === "TextMessage" && msg.role === "assistant") {
        const jsonMatch = msg.content.match(/\{[\s\S]*\}|\[[\s\S]*\]/);
        if (jsonMatch) {
          const parsed = JSON.parse(jsonMatch[0]);
          
          // Route based on structure
          if (parsed.members || parsed.teams) {
            setTeamData(parsed as TeamData);
          } else if (parsed.preferences) {
            setFoodData(parsed as FoodData);
          } else if (parsed.trip_details) {
            setTripData(parsed as TripData);
          } else if (parsed.logs) {
            setAnalyticsData(parsed as AnalyticsData);
          }
        }
      }
      
      // Check A2A ResultMessage
      if (msg.type === "ResultMessage" && msg.actionName === "send_message_to_a2a_agent") {
        const agentName = msg.args?.agentName;
        let parsed = JSON.parse(msg.result);
        
        // Route to specific card based on agent
        if (agentName === "team_agent") setTeamData(parsed);
        if (agentName === "food_agent") setFoodData(parsed);
        if (agentName === "travel_agent") setTripData(parsed);
        if (agentName === "analytics_agent") setAnalyticsData(parsed);
      }
    }
  };
  
  extractDataFromMessages();
}, [visibleMessages]);
```

**Card Rendering**: Specialized components for each data type

```typescript
// Chat.tsx - Render cards in sidebar
<div className="w-[400px] h-full overflow-y-auto">
  {teamData && <TeamCard data={teamData} />}
  {foodData && <FoodCard data={foodData} />}
  {tripData && <TravelCard data={tripData} />}
  {analyticsData && <AnalyticsCard data={analyticsData} />}
</div>
```

#### TeamCard Example
```typescript
// TeamCard.tsx
export function TeamCard({ data }: { data: TeamData }) {
  return (
    <div className="bg-white p-4 rounded-lg shadow-md border border-blue-200">
      <h3 className="text-lg font-semibold text-blue-600">
        {data.teamName || "Team Information"}
      </h3>
      
      {data.members?.map(member => (
        <div key={member.email} className="flex justify-between">
          <div>
            <p className="font-medium">{member.name}</p>
            <p className="text-xs text-gray-500">{member.email}</p>
          </div>
          {member.role && (
            <span className="text-xs bg-blue-100 px-2 py-1 rounded-full">
              {member.role}
            </span>
          )}
        </div>
      ))}
    </div>
  );
}
```

#### TravelCard Example
```typescript
// TravelCard.tsx
export function TravelCard({ data }: { data: TripData }) {
  return (
    <div className="bg-white p-4 rounded-lg border border-purple-200">
      <div className="flex justify-between">
        <div>
          <h3 className="text-xl font-bold text-purple-600">
            Trip to {data.location}
          </h3>
          <p className="text-sm text-gray-500">
            {data.trip_details.duration_days} days • {data.trip_details.num_people} people
          </p>
        </div>
        {data.weather_forecast && (
          <p className="text-sm">{data.weather_forecast.summary}</p>
        )}
      </div>
      
      {data.recommendations.map(rec => (
        <div key={rec.category}>
          <h4 className="font-semibold text-sm">{rec.category}</h4>
          <ul className="list-disc list-inside text-sm">
            {rec.suggestions.map(s => <li key={s}>{s}</li>)}
          </ul>
        </div>
      ))}
      
      {data.tips.length > 0 && (
        <div className="bg-yellow-50 p-3 rounded">
          <h4 className="font-semibold text-sm text-yellow-800">Travel Tips</h4>
          <ul className="list-disc list-inside text-xs">
            {data.tips.map(tip => <li key={tip}>{tip}</li>)}
          </ul>
        </div>
      )}
    </div>
  );
}
```

---

## Data Flow Diagrams

### High-Level Request Flow
```
User Query
    ↓
┌─────────────────────────────────────────────────┐
│ FRONTEND (Chat.tsx)                             │
│ - CopilotKit wrapper                            │
│ - useCopilotChat() hook                         │
│ - Message stream display                        │
└─────────────────────────────────────────────────┘
    ↓ HTTP POST /api/copilotkit
┌─────────────────────────────────────────────────┐
│ API ROUTE (route.ts)                            │
│ - CopilotRuntime                                │
│ - A2AMiddlewareAgent                            │
│   * Injects send_message_to_a2a_agent tool      │
│   * Routes to specialized agents                │
│ - HttpAgent (wraps orchestrator)                │
└─────────────────────────────────────────────────┘
    ↓ HTTP POST http://localhost:8000/api/copilotkit
┌─────────────────────────────────────────────────┐
│ ORCHESTRATOR (orchestrator.py)                  │
│ - ADKAgent + LlmAgent (Gemini)                  │
│ - Task decomposition                            │
│ - Tool invocation:                              │
│   * send_message_to_a2a_agent(...)              │
│   * gather_trip_details()                       │
└─────────────────────────────────────────────────┘
    ↓ A2A Protocol (HTTP)
┌─────────────────────────────────────────────────┐
│ SPECIALIZED AGENTS                              │
│ ┌─────────────┬──────────────┬──────────────┐   │
│ │ Team Agent  │ Food Agent   │ Travel Agent │   │
│ │ (Port 8001) │ (Port 8002)  │ (Port 8003)  │   │
│ │ Neo4j       │ PostgreSQL   │ Weather API  │   │
│ └─────────────┴──────────────┴──────────────┘   │
│ - A2aAgentExecutor                              │
│ - LlmAgent with MCP tools                       │
│ - AgentCard (metadata)                          │
└─────────────────────────────────────────────────┘
    ↓ MCP Protocol
┌─────────────────────────────────────────────────┐
│ MCP SERVER (mcp_server.py)                      │
│ - run_cypher_query() → Neo4j                    │
│ - run_sql_query() → PostgreSQL                  │
│ - query_victorialogs() → VictoriaLogs           │
│ - get_trip_recommendations() → OpenWeather API  │
└─────────────────────────────────────────────────┘
    ↓ Database Queries
┌─────────────────────────────────────────────────┐
│ DATA SOURCES                                    │
│ - Neo4j (Teams, Employees, Relationships)       │
│ - PostgreSQL (Food, Venues, Bookings)           │
│ - VictoriaLogs (System logs, Restaurant data)   │
│ - OpenWeather API (Weather forecasts)           │
└─────────────────────────────────────────────────┘
```

### Agent Communication Flow
```
┌──────────────────────────────────────────────────────────────┐
│  ORCHESTRATOR                                                │
│  "Plan trip to Goa for Sarah's team"                         │
└──────────────────────────────────────────────────────────────┘
    │
    ├─→ send_message_to_a2a_agent("team_agent", "Get Sarah's team")
    │       ↓
    │   ┌─────────────────────────────────────────────────────┐
    │   │ TEAM AGENT                                          │
    │   │ run_cypher_query("MATCH (e:Employee)-[:WORKS_IN]...") │
    │   │ → Neo4j → Returns [{name, email}, ...]             │
    │   └─────────────────────────────────────────────────────┘
    │       ↓
    │   {"members": [{name: "Alice", email: "alice@..."}, ...]}
    │
    ├─→ send_message_to_a2a_agent("food_agent", "Get preferences for alice@..., bob@...")
    │       ↓
    │   ┌─────────────────────────────────────────────────────┐
    │   │ FOOD AGENT                                          │
    │   │ run_sql_query("SELECT ... FROM dietary_restrictions...")│
    │   │ → PostgreSQL → Returns [{email, restrictions}, ...]│
    │   └─────────────────────────────────────────────────────┘
    │       ↓
    │   {"preferences": [{email: "alice@...", restrictions: ["vegetarian"]}, ...]}
    │
    ├─→ send_message_to_a2a_agent("travel_agent", "Plan trip to Goa for 3 people...")
    │       ↓
    │   ┌─────────────────────────────────────────────────────┐
    │   │ TRAVEL AGENT                                        │
    │   │ get_trip_recommendations("Goa", num_people=3)       │
    │   │ → OpenWeather API → Weather forecast                │
    │   │ → Generate recommendations                          │
    │   └─────────────────────────────────────────────────────┘
    │       ↓
    │   {"location": "Goa", "trip_details": {...}, "recommendations": [...]}
    │
    ├─→ send_message_to_a2a_agent("analytics_agent", "Get restaurants in Goa...")
    │       ↓
    │   ┌─────────────────────────────────────────────────────┐
    │   │ ANALYTICS AGENT                                     │
    │   │ query_victorialogs("log_type:restaurant_recommendation...")│
    │   │ → VictoriaLogs → Returns restaurant logs            │
    │   └─────────────────────────────────────────────────────┘
    │       ↓
    │   {"logs": [{restaurant_name: "Green Leaf", ...}], "total_results": 8}
    │
    ↓
┌──────────────────────────────────────────────────────────────┐
│  ORCHESTRATOR SYNTHESIS                                      │
│  Combines all responses into final trip plan                 │
└──────────────────────────────────────────────────────────────┘
    ↓
┌──────────────────────────────────────────────────────────────┐
│  FRONTEND                                                    │
│  - Renders TeamCard, FoodCard, TravelCard, AnalyticsCard    │
│  - Displays A2A communication timeline                       │
│  - Shows final synthesized response in chat                  │
└──────────────────────────────────────────────────────────────┘
```

### Form Flow (Human-in-the-Loop)
```
User: "I want to plan a trip"
    ↓
┌──────────────────────────────────────────────────────────────┐
│ ORCHESTRATOR                                                 │
│ Detects missing trip details                                 │
│ Invokes: gather_trip_details()                               │
└──────────────────────────────────────────────────────────────┘
    ↓ AG-UI Protocol
┌──────────────────────────────────────────────────────────────┐
│ FRONTEND (Chat.tsx)                                          │
│ useCopilotAction detects gather_trip_details invocation      │
│ Calls renderAndWaitForResponse                               │
└──────────────────────────────────────────────────────────────┘
    ↓
┌──────────────────────────────────────────────────────────────┐
│ TRIPFORM COMPONENT                                           │
│ ┌────────────────────────────────────────────────────────┐   │
│ │ Trip Details Form                                      │   │
│ │ ┌────────────────────────────────────────────────────┐ │   │
│ │ │ Destination: [________________]                    │ │   │
│ │ │ Travelers:   [___]  Budget: [_______]              │ │   │
│ │ │ Preferences: [________________]                    │ │   │
│ │ │ [Submit Trip Details]                              │ │   │
│ │ └────────────────────────────────────────────────────┘ │   │
│ └────────────────────────────────────────────────────────┘   │
│                                                              │
│ User fills form and clicks Submit                            │
│ respond({location: "Paris", numPeople: 4, ...})              │
└──────────────────────────────────────────────────────────────┘
    ↓ AG-UI Protocol
┌──────────────────────────────────────────────────────────────┐
│ ORCHESTRATOR                                                 │
│ Receives form data:                                          │
│ {location: "Paris", numPeople: 4, budget: "$1000",          │
│  preferences: "culture, food, shopping"}                     │
│                                                              │
│ Proceeds with trip planning using this data                  │
└──────────────────────────────────────────────────────────────┘
    ↓
Continues with normal agent workflow...
```

---

## Summary

### Protocol Roles
- **AG-UI Protocol**: User ↔ Orchestrator communication (streaming, actions, UI rendering)
- **A2A Protocol**: Orchestrator ↔ Specialized Agents communication (task delegation, JSON responses)
- **MCP Protocol**: Agents ↔ Data Sources communication (tool invocation, database queries)

### Key Components
1. **Frontend**: React + CopilotKit (AG-UI client)
2. **API Route**: CopilotRuntime + A2AMiddlewareAgent (protocol bridge)
3. **Orchestrator**: ADKAgent + Gemini LLM (coordination & synthesis)
4. **Specialized Agents**: A2A servers with domain expertise (4 agents)
5. **MCP Server**: Unified tool interface for data access
6. **Databases**: Neo4j, PostgreSQL, VictoriaLogs, OpenWeather API

### Data Flow
```
User Query → Frontend → API Route → Orchestrator
    → [Team Agent → Neo4j]
    → [Food Agent → PostgreSQL]
    → [Travel Agent → Weather API]
    → [Analytics Agent → VictoriaLogs]
    → Orchestrator (synthesis)
    → Frontend (cards + chat)
```

### UI Features
- **Chat Interface**: Streaming responses, message history
- **Forms**: Human-in-the-loop input collection (TripForm)
- **Data Cards**: Structured display (TeamCard, FoodCard, TravelCard, AnalyticsCard)
- **Communication Timeline**: Visual A2A interaction tracking (green/blue cards)
- **Real-time Updates**: useEffect hooks extract and render data dynamically

---

## Running the System

```bash
# Terminal 1: Start all agents + frontend
cd frontend-new
npm run dev:all

# This runs concurrently:
# - Orchestrator (port 8000)
# - Team Agent (port 8001)
# - Food Agent (port 8002)
# - Travel Agent (port 8003)
# - Analytics Agent (port 8004)
# - Next.js Frontend (port 3000)
```

**Access**: Open `http://localhost:3000` in browser

---

**End of Documentation**
