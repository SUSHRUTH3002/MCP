# End-to-End Flow Documentation: A2A Trip Planner Chatbot

## 🌐 Architecture Overview

This application implements an **Agent-to-Agent (A2A)** communication protocol integrated with **Model Context Protocol (MCP)** tools to create an intelligent trip planning chatbot with multi-agent collaboration.

### Key Components:
1. **Frontend**: HTML/JavaScript chat interface (`templates/chatbot.html`)
2. **Backend**: Flask web server (`src/web_chatbot.py`)
3. **Agent Orchestration**: A2A protocol implementation (`src/a2a_chatbot_core.py`)
4. **MCP Tools**: Database and API integrations (`src/mcp_server.py`)
5. **Data Stores**: Neo4j (Graph), PostgreSQL (Relational), VictoriaLogs (Time-series logs)

---

## 📊 Complete Data Flow Diagram

```
┌─────────────────┐
│   USER QUERY    │
│ "Plan a trip to │
│  Paris for      │
│  Sarah's team"  │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│              FRONTEND (chatbot.html)                    │
│  • Renders chat UI with message bubbles                 │
│  • Captures user input                                  │
│  • Sends POST to /chat_stream                           │
│  • Listens for Server-Sent Events (SSE)                 │
└────────┬────────────────────────────────────────────────┘
         │ POST /chat_stream
         │ { "message": "Plan a trip to Paris for Sarah's team" }
         ▼
┌─────────────────────────────────────────────────────────┐
│           BACKEND (web_chatbot.py)                      │
│  • Flask endpoint receives request                      │
│  • Creates session_id (if new user)                     │
│  • Initializes ChatbotManager                           │
│  • Sets up log callback for real-time streaming         │
│  • Invokes orchestrator asynchronously                  │
│  • Streams progress logs via SSE                        │
└────────┬────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│      CHATBOT MANAGER (a2a_chatbot_core.py)              │
│  • Manages multiple ChatbotSession instances            │
│  • One session per user/session_id                      │
│  • Initializes MCP connection and all agents            │
└────────┬────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│         MCP SERVER INITIALIZATION                       │
│  • Spawns mcp_server.py as subprocess (stdio)           │
│  • Establishes ClientSession with read/write streams    │
│  • Calls session.list_tools() to discover all MCP tools │
│  • Returns tools: run_cypher_query, run_sql_query,      │
│    get_trip_recommendations, query_victorialogs, etc.   │
└────────┬────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│         AGENT CREATION (a2a_chatbot_core.py)            │
│                                                          │
│  Creates 4 Specialized Agents + 1 Orchestrator:         │
│                                                          │
│  1. TeamAgent                                           │
│     • Tools: run_cypher_query                           │
│     • Purpose: Employee, teams, hierarchy (Neo4j)       │
│                                                          │
│  2. FoodAgent                                           │
│     • Tools: run_sql_query                              │
│     • Purpose: Food preferences, dietary info (Postgres)│
│                                                          │
│  3. TravelAgent                                         │
│     • Tools: get_trip_recommendations, get_country_info │
│     • Purpose: Trip planning, weather, activities       │
│                                                          │
│  4. AnalyticsAgent                                      │
│     • Tools: query_victorialogs                         │
│     • Purpose: Logs, trends, restaurant data            │
│                                                          │
│  5. Orchestrator (Main coordinator)                     │
│     • Local Tools: ask_team_agent, ask_food_agent,      │
│                    ask_travel_agent, ask_analytics_agent│
│     • Purpose: Routes queries to appropriate agents     │
└────────┬────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│         ORCHESTRATOR PROCESSES QUERY                    │
│                                                          │
│  Query: "Plan a trip to Paris for Sarah's team"         │
│                                                          │
│  Orchestrator's reasoning:                              │
│  1. Need to find Sarah's team members → TeamAgent       │
│  2. Need food preferences → FoodAgent                   │
│  3. Need trip plan → TravelAgent                        │
│  4. May need restaurant data → AnalyticsAgent           │
└────────┬────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│       A2A PROTOCOL - AGENT COMMUNICATION                │
│                                                          │
│  Step 1: Orchestrator → TeamAgent                       │
│  ┌──────────────────────────────────────────┐           │
│  │ Tool: ask_team_agent()                   │           │
│  │ Query: "Get ALL members of Sarah's team  │           │
│  │        with their names and emails"      │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  ┌──────────────────────────────────────────┐           │
│  │ TeamAgent invokes MCP tool:              │           │
│  │ run_cypher_query()                       │           │
│  │                                          │           │
│  │ Cypher Query:                            │           │
│  │ MATCH (e:Employee)-[:WORKS_IN]->(t:Team)│           │
│  │ WHERE t.name =~ '(?i).*Sarah.*' OR       │           │
│  │       (e)-[:MANAGES]->(t)                │           │
│  │ RETURN e.name, e.email                   │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  ┌──────────────────────────────────────────┐           │
│  │ MCP Server executes on Neo4j:            │           │
│  │ Returns: [                               │           │
│  │   {name: "Alice", email: "alice@..."},   │           │
│  │   {name: "Bob", email: "bob@..."},       │           │
│  │   {name: "Charlie", email: "charlie@..."}│           │
│  │ ]                                        │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  TeamAgent returns result to Orchestrator              │
│                                                          │
│  Step 2: Orchestrator → FoodAgent                       │
│  ┌──────────────────────────────────────────┐           │
│  │ Tool: ask_food_agent()                   │           │
│  │ Query: "Get food preferences for:        │           │
│  │   alice@..., bob@..., charlie@..."       │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  ┌──────────────────────────────────────────┐           │
│  │ FoodAgent invokes MCP tool:              │           │
│  │ run_sql_query()                          │           │
│  │                                          │           │
│  │ SQL Query:                               │           │
│  │ SELECT efp.employee_email,               │           │
│  │        dr.restriction_type,              │           │
│  │        mi.item_name, c.cuisine_name      │           │
│  │ FROM employee_food_preferences efp       │           │
│  │ LEFT JOIN dietary_restrictions dr        │           │
│  │   ON efp.employee_email = dr.employee... │           │
│  │ WHERE efp.employee_email ILIKE ANY(...)  │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  ┌──────────────────────────────────────────┐           │
│  │ MCP Server executes on PostgreSQL:       │           │
│  │ Returns: [                               │           │
│  │   {email: "alice@...", dietary: "veg"},  │           │
│  │   {email: "bob@...", cuisine: "Italian"},│           │
│  │   {email: "charlie@...", allergy: "nuts"}│           │
│  │ ]                                        │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  FoodAgent returns preferences to Orchestrator          │
│                                                          │
│  Step 3: Orchestrator → TravelAgent                     │
│  ┌──────────────────────────────────────────┐           │
│  │ Tool: ask_travel_agent()                 │           │
│  │ Query: "Plan trip to Paris for 3 people  │           │
│  │   with preferences: food, culture.       │           │
│  │   Consider vegetarian options."          │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  ┌──────────────────────────────────────────┐           │
│  │ TravelAgent invokes MCP tool:            │           │
│  │ get_trip_recommendations()               │           │
│  │                                          │           │
│  │ Parameters:                              │           │
│  │   location: "Paris"                      │           │
│  │   num_people: 3                          │           │
│  │   preferences: "food, culture"           │           │
│  │   start_date: "2025-12-20"               │           │
│  │   end_date: "2025-12-23"                 │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  ┌──────────────────────────────────────────┐           │
│  │ MCP Server:                              │           │
│  │ 1. Calls OpenWeather API (if API key set)│           │
│  │    GET api.openweathermap.org/forecast   │           │
│  │    Returns: Weather for Paris            │           │
│  │                                          │           │
│  │ 2. Generates recommendations based on    │           │
│  │    preferences (food, culture)           │           │
│  │                                          │           │
│  │ Returns JSON: {                          │           │
│  │   location: "Paris",                     │           │
│  │   weather_forecast: {...},               │           │
│  │   recommendations: [...],                │           │
│  │   tips: [...],                           │           │
│  │   useful_resources: {...}                │           │
│  │ }                                        │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  TravelAgent formats and returns to Orchestrator        │
│                                                          │
│  Step 4: Orchestrator → AnalyticsAgent (optional)       │
│  ┌──────────────────────────────────────────┐           │
│  │ Tool: ask_analytics_agent()              │           │
│  │ Query: "Get vegetarian restaurants       │           │
│  │        in Paris"                         │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  ┌──────────────────────────────────────────┐           │
│  │ AnalyticsAgent invokes MCP tool:         │           │
│  │ query_victorialogs()                     │           │
│  │                                          │           │
│  │ LogsQL Query:                            │           │
│  │ log_type:restaurant_recommendation AND   │           │
│  │ city:Paris AND vegetarian_friendly:true  │           │
│  │ | sort by rating desc | limit 10         │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  ┌──────────────────────────────────────────┐           │
│  │ MCP Server queries VictoriaLogs:         │           │
│  │ Returns: [                               │           │
│  │   {name: "Le Potager", rating: 4.8},     │           │
│  │   {name: "Gentle Gourmet", rating: 4.6}, │           │
│  │   ...                                    │           │
│  │ ]                                        │           │
│  └──────────┬───────────────────────────────┘           │
│             │                                            │
│             ▼                                            │
│  AnalyticsAgent returns restaurant list                 │
└────────┬────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│     ORCHESTRATOR SYNTHESIZES FINAL RESPONSE             │
│                                                          │
│  Combines all agent responses:                          │
│  • Team members: Alice, Bob, Charlie                    │
│  • Dietary needs: 1 vegetarian, 1 nut allergy           │
│  • Weather: Paris 12°C, partly cloudy                   │
│  • Trip plan with food & culture activities             │
│  • Restaurant recommendations: Le Potager, etc.         │
│                                                          │
│  Formats into natural language response                 │
└────────┬────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│      BACKEND STREAMING RESPONSE (web_chatbot.py)        │
│                                                          │
│  Throughout the process, logs are streamed:             │
│  • "🔍 Analyzing your request..."                       │
│  • "[Orchestrator] Consulting Team Agent..."            │
│  • "[TeamAgent -> Tool] run_cypher_query(...)"          │
│  • "[TeamAgent <- Result] Found 3 members"              │
│  • "[Orchestrator] Consulting Food Agent..."            │
│  • "[FoodAgent -> Tool] run_sql_query(...)"             │
│  • etc...                                               │
│                                                          │
│  SSE Stream format:                                     │
│  data: {"type": "log", "message": "..."}                │
│  data: {"type": "log", "message": "..."}                │
│  data: {"type": "response", "message": "..."}           │
│  data: {"type": "done"}                                 │
└────────┬────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│         FRONTEND RECEIVES AND RENDERS                   │
│                                                          │
│  JavaScript listens to SSE stream:                      │
│  • On "log" type → addThinkingStep()                    │
│    → Creates/updates thinking process box              │
│    → Shows agent activity in real-time                  │
│                                                          │
│  • On "response" type → addMessage()                    │
│    → Formats markdown response                          │
│    → Displays as bot message bubble                     │
│                                                          │
│  • On "form" type → renderInteractiveForm()             │
│    → Displays interactive input form                    │
│    → User fills and submits                             │
│    → Continues conversation with form data              │
└─────────────────────────────────────────────────────────┘
```

---

## 🔄 Detailed Flow Breakdown

### 1️⃣ **Frontend → Backend Communication**

**File**: `templates/chatbot.html`

```javascript
// User types message and clicks Send
async function sendMessage(message) {
    isProcessing = true;
    
    // POST to Flask endpoint
    const response = await fetch('/chat_stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: messageText })
    });
    
    // Read Server-Sent Events (SSE) stream
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        
        // Parse SSE data
        const data = JSON.parse(line.substring(6));
        
        if (data.type === 'log') {
            addThinkingStep(data.message);  // Show in thinking box
        } else if (data.type === 'form') {
            renderInteractiveForm(data.form_data);  // Show form
        } else if (data.type === 'response') {
            addMessage(data.message);  // Show final response
        }
    }
}
```

**Key Points**:
- Uses **Server-Sent Events (SSE)** for real-time streaming
- Message types: `log`, `form`, `response`, `error`, `done`
- Thinking process updated in real-time as agents work

---

### 2️⃣ **Backend Request Handling**

**File**: `src/web_chatbot.py`

```python
@app.route('/chat_stream', methods=['POST'])
def chat_stream():
    """Handle chat with real-time streaming"""
    
    def generate():
        # Get session_id from Flask session
        session_id = session.get('session_id', 'default')
        
        # Create streaming queue for this session
        streaming_queues[session_id] = queue.Queue()
        
        # Get or create ChatbotManager
        manager = get_chatbot_manager()
        
        # Log callback streams to queue
        def session_log_callback(msg):
            log_thinking(session_id, msg)
            streaming_queues[session_id].put({'message': msg})
        
        # Initialize chatbot if needed
        if not await manager.is_initialized(session_id):
            yield f"data: {json.dumps({'type': 'log', 'message': '⚙️ Initializing...'})}\n\n"
            await manager.initialize_chatbot(session_id, log_callback=session_log_callback)
        
        # Process message asynchronously
        future = executor.submit(lambda: run_async(manager.send_message(session_id, user_message)))
        
        # Stream logs as they come in
        while not future.done():
            log_entry = streaming_queues[session_id].get(timeout=0.1)
            yield f"data: {json.dumps({'type': 'log', 'message': log_entry['message']})}\n\n"
        
        # Get final response
        response = future.result()
        
        # Check if form needed (missing parameters)
        needs_input, form_data = detect_missing_parameters(response, user_message)
        
        if needs_input:
            yield f"data: {json.dumps({'type': 'form', 'form_data': form_data})}\n\n"
        else:
            yield f"data: {json.dumps({'type': 'response', 'message': response})}\n\n"
        
        yield "data: {\"type\": \"done\"}\n\n"
    
    return Response(generate(), mimetype='text/event-stream')
```

**Key Features**:
- **Asynchronous Processing**: Message processing in background thread
- **Real-time Logging**: Streams agent activity via SSE
- **Form Detection**: Analyzes response for missing parameters
- **Session Management**: Maintains separate state per user

---

### 3️⃣ **ChatbotManager & Session Initialization**

**File**: `src/a2a_chatbot_core.py`

```python
class ChatbotManager:
    """Manages multiple chatbot sessions"""
    
    async def initialize_chatbot(self, session_id, log_callback=None):
        """Initialize new session with all agents"""
        
        session = ChatbotSession(session_id, log_callback)
        await session.initialize()  # Creates MCP connection + agents
        self.sessions[session_id] = session

class ChatbotSession:
    """Represents one user's chatbot session"""
    
    async def initialize(self):
        """Initialize MCP and agents"""
        
        # 1. Start MCP Server as subprocess
        server_params = StdioServerParameters(
            command=sys.executable,
            args=[SERVER_SCRIPT],  # mcp_server.py
            env=None
        )
        
        # 2. Create MCP client connection
        self.mcp_client = stdio_client(server_params)
        read, write = await self.mcp_client.__aenter__()
        
        # 3. Initialize session
        self.session = ClientSession(read, write)
        await self.session.__aenter__()
        await self.session.initialize()
        
        # 4. Discover all MCP tools
        all_tools = await self.session.list_tools()
        tools_map = {t.name: t for t in all_tools.tools}
        # Returns: run_cypher_query, run_sql_query, get_trip_recommendations, etc.
        
        # 5. Create specialized agents with MCP tools
        team_agent = self._create_team_agent(self.session, tools_map)
        food_agent = self._create_food_agent(self.session, tools_map)
        travel_agent = self._create_travel_agent(self.session, tools_map)
        analytics_agent = self._create_analytics_agent(self.session, tools_map)
        
        # 6. Create orchestrator with A2A tools
        self.orchestrator = self._create_orchestrator(
            team_agent, food_agent, travel_agent, analytics_agent
        )
```

---

### 4️⃣ **Agent Creation with Tools**

Each agent is created with:
- **System Instruction**: Defines agent's role and knowledge
- **MCP Tools**: Database/API access tools from MCP server
- **Local Tools**: A2A delegation tools (orchestrator only)

```python
def _create_team_agent(self, session, tools_map):
    """Team Agent with Neo4j access"""
    
    team_tools = [tools_map.get("run_cypher_query")]
    
    return Agent(
        name="TeamAgent",
        system_instruction="""
        You are a Team Management expert.
        You have access to Neo4j via run_cypher_query.
        
        Schema:
        - Employee (name, email, employee_id, role, level)
        - Team (name, description, team_size)
        - Relationships: WORKS_IN, MANAGES, HAS_SKILL, etc.
        
        When asked about team members, ALWAYS return ALL with names and emails.
        """,
        mcp_session=session,
        mcp_tools=team_tools,
        log_callback=self.log_callback
    )

def _create_orchestrator(self, team_agent, food_agent, travel_agent, analytics_agent):
    """Orchestrator with A2A delegation tools"""
    
    # Create local tools for agent delegation
    async def ask_team_agent(query: str):
        return await team_agent.chat(query)
    
    async def ask_food_agent(query: str):
        return await food_agent.chat(query)
    
    # ... other delegation functions
    
    orchestrator_local_tools = {
        "ask_team_agent": {
            "func": ask_team_agent,
            "description": "Ask TeamAgent about employees, teams, hierarchy",
            "schema": {...}
        },
        "ask_food_agent": {...},
        "ask_travel_agent": {...},
        "ask_analytics_agent": {...}
    }
    
    return Agent(
        name="Orchestrator",
        system_instruction="""
        You coordinate with 4 specialized agents.
        Analyze user request, break into sub-tasks, delegate to agents.
        
        Example: "Plan trip for Sarah's team"
        1. ask_team_agent("Get ALL Sarah's team members with emails")
        2. ask_food_agent("Get food preferences for [emails]")
        3. ask_travel_agent("Plan trip for [count] people with preferences")
        4. ask_analytics_agent("Get restaurant recommendations")
        """,
        mcp_session=None,  # No MCP tools
        local_tools=orchestrator_local_tools  # A2A delegation
    )
```

---

### 5️⃣ **Agent Chat & Tool Execution**

**File**: `src/a2a_chatbot_core.py`

```python
class Agent:
    """AI Agent powered by Gemini with tools"""
    
    async def chat(self, user_input):
        """Send message and process function calls"""
        
        # Send message to Gemini
        response = await self.chat_session.send_message_async(user_input)
        
        while True:
            # Check for function calls
            function_calls = []
            for part in response.candidates[0].content.parts:
                if part.function_call:
                    function_calls.append(part.function_call)
            
            if function_calls:
                function_responses = []
                
                for fc in function_calls:
                    tool_name = fc.name
                    tool_args = dict(fc.args)
                    
                    # Log the tool call
                    if tool_name not in self.local_tools:
                        log_msg = f"  [{self.name} -> Tool] {tool_name}({tool_args})"
                        self.log_callback(log_msg)
                    
                    # Execute tool
                    if tool_name in self.local_tools:
                        # Local tool (A2A delegation)
                        result = await self.local_tools[tool_name]['func'](**tool_args)
                    else:
                        # MCP tool
                        result = await self.mcp_session.call_tool(tool_name, arguments=tool_args)
                        result = result.content[0].text
                    
                    # Log result
                    log_msg = f"  [{self.name} <- Result] {result[:200]}..."
                    self.log_callback(log_msg)
                    
                    # Add to response
                    function_responses.append(content.Part(
                        function_response=content.FunctionResponse(
                            name=tool_name,
                            response={"result": result}
                        )
                    ))
                
                # Send function results back to model
                response = await self.chat_session.send_message_async(function_responses)
            else:
                # No more function calls, return text response
                return response.text
```

**Key Behaviors**:
- **Function Calling Loop**: Continues until no more tool calls
- **Tool Routing**: Local tools (A2A) vs MCP tools
- **Logging**: Every tool call and result logged for transparency

---

### 6️⃣ **MCP Server & Tools**

**File**: `src/mcp_server.py`

The MCP server exposes tools that agents can call:

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("TripPlanner")

@mcp.tool()
def run_cypher_query(query: str) -> str:
    """Execute Cypher query on Neo4j"""
    driver = get_neo4j_driver()
    with driver.session() as session:
        result = session.run(query)
        records = [dict(record) for record in result]
    return json.dumps(records)

@mcp.tool()
def run_sql_query(query: str) -> str:
    """Execute SQL query on PostgreSQL"""
    conn = get_postgres_connection()
    with conn.cursor() as cur:
        cur.execute(query)
        records = cur.fetchall()
    return json.dumps(records)

@mcp.tool()
def get_trip_recommendations(location: str, start_date: str, ...) -> str:
    """Get trip recommendations with weather"""
    # 1. Call OpenWeather API
    weather_response = httpx.get(f"api.openweathermap.org/forecast?q={location}")
    weather_data = weather_response.json()
    
    # 2. Generate preference-based recommendations
    if "food" in preferences:
        recommendations.append({
            "category": "Food & Culture",
            "suggestions": ["Try local cuisine", "Food tours", ...]
        })
    
    # 3. Return comprehensive trip plan
    return json.dumps({
        "location": location,
        "weather_forecast": weather_data,
        "recommendations": recommendations,
        "tips": tips
    })

@mcp.tool()
def query_victorialogs(query: str, limit: int = 100) -> str:
    """Query VictoriaLogs with LogsQL"""
    response = httpx.post(
        "http://localhost:9428/select/logsql/query",
        params={"query": query, "limit": limit}
    )
    return response.text
```

**Tool Categories**:
1. **Database Tools**: `run_cypher_query`, `run_sql_query`
2. **API Tools**: `get_trip_recommendations`, `get_country_info`
3. **Analytics Tools**: `query_victorialogs`

---

### 7️⃣ **A2A Protocol Implementation**

The **Agent-to-Agent (A2A)** protocol enables the Orchestrator to delegate to specialized agents:

```python
# Orchestrator's local tools enable A2A communication
orchestrator_local_tools = {
    "ask_team_agent": {
        "func": ask_team_agent,  # Calls team_agent.chat()
        "description": "Ask TeamAgent about employees",
        "schema": {"type": "OBJECT", "properties": {"query": {"type": "STRING"}}}
    },
    # ... other agent delegation tools
}

# When Gemini model calls ask_team_agent function:
# 1. Orchestrator's Agent.chat() detects function_call
# 2. Executes local_tools["ask_team_agent"]["func"](query="Get Sarah's team")
# 3. Which internally calls: await team_agent.chat("Get Sarah's team")
# 4. TeamAgent processes with its MCP tools (run_cypher_query)
# 5. Result returns to Orchestrator
# 6. Orchestrator continues with next delegation or final synthesis
```

**Flow Example**:
```
User Query: "Plan trip for Sarah's team"
    ↓
Orchestrator.chat("Plan trip for Sarah's team")
    ↓ Gemini decides to call
ask_team_agent(query="Get ALL members of Sarah's team with emails")
    ↓ Executes
team_agent.chat("Get ALL members of Sarah's team with emails")
    ↓ TeamAgent's Gemini decides to call
run_cypher_query(query="MATCH (e:Employee)-[:WORKS_IN]->(t:Team)...")
    ↓ MCP Server executes on Neo4j
Returns: [{"name": "Alice", "email": "alice@..."},...]
    ↓ Back to TeamAgent
TeamAgent synthesizes: "Sarah's team has 3 members: Alice, Bob, Charlie"
    ↓ Back to Orchestrator
Orchestrator receives result, decides next step
    ↓ Next call
ask_food_agent(query="Get food preferences for alice@..., bob@..., charlie@...")
    ... continues ...
```

---

### 8️⃣ **Interactive Forms on UI**

**When Forms Appear**:

**Backend Detection** (`src/web_chatbot.py`):
```python
def detect_missing_parameters(response_text, query):
    """Detect if agent is asking for missing info"""
    
    # If asking about location
    if "where" in response_lower or "which location" in response_lower:
        missing_params.append({
            'type': 'text',
            'name': 'location',
            'label': 'Destination',
            'required': True
        })
    
    # If asking about dates
    if "when" in response_lower or "what dates" in response_lower:
        missing_params.append({
            'type': 'date',
            'name': 'start_date',
            'label': 'Start Date',
            'required': True
        })
    
    # If asking about preferences
    if "preferences" in response_lower or "interests" in response_lower:
        missing_params.append({
            'type': 'multiselect',
            'name': 'preferences',
            'options': [
                {'value': 'adventure', 'label': '🏔️ Adventure'},
                {'value': 'food', 'label': '🍽️ Food & Dining'},
                ...
            ]
        })
    
    return True, {
        'type': 'form',
        'title': '✈️ Trip Planning Details',
        'fields': missing_params
    }
```

**Frontend Rendering** (`templates/chatbot.html`):
```javascript
function renderInteractiveForm(formData) {
    formHtml = `
        <div class="interactive-form">
            <div class="form-header">
                <h3>${formData.title}</h3>
            </div>
            <div class="form-body">
                <form id="interactive-form">
    `;
    
    formData.fields.forEach(field => {
        if (field.type === 'text') {
            formHtml += `
                <label>${field.label}</label>
                <input type="text" name="${field.name}" required>
            `;
        } else if (field.type === 'date') {
            formHtml += `
                <label>${field.label}</label>
                <input type="date" name="${field.name}" required>
            `;
        } else if (field.type === 'multiselect') {
            formHtml += `<div class="multiselect-options">`;
            field.options.forEach(option => {
                formHtml += `
                    <input type="checkbox" name="${field.name}" value="${option.value}">
                    <label>${option.label}</label>
                `;
            });
            formHtml += `</div>`;
        }
    });
    
    formHtml += `
                <button onclick="submitForm()">Submit</button>
            </form>
        </div>
    `;
}

async function submitForm() {
    const formData = new FormData(document.getElementById('interactive-form'));
    const data = {};
    
    for (const [key, value] of formData.entries()) {
        data[key] = value;
    }
    
    // Submit to backend
    const response = await fetch('/submit_form', {
        method: 'POST',
        body: JSON.stringify({ form_data: data })
    });
    
    const result = await response.json();
    
    // Continue conversation with enhanced query
    await sendMessage(result.enhanced_query);
}
```

**Form Submission Flow**:
```
1. User fills form (location: Paris, dates: Dec 20-23, preferences: food, culture)
2. JavaScript submits to POST /submit_form
3. Backend enhances query: "Plan trip to Paris" + "User provided: location=Paris, start_date=2025-12-20, preferences=food, culture"
4. Sends enhanced query back to orchestrator
5. Orchestrator now has all needed info, generates complete plan
```

---

### 9️⃣ **Response Rendering on UI**

**Markdown Formatting** (`templates/chatbot.html`):
```javascript
function formatResponse(text) {
    // Convert markdown to HTML
    text = text
        .replace(/^### (.+)$/gm, '<h3>$1</h3>')
        .replace(/^## (.+)$/gm, '<h2>$1</h2>')
        .replace(/^\* (.+)$/gm, '<li>$1</li>')
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/`(.+?)`/g, '<code>$1</code>');
    
    return text;
}

function addMessage(text, isUser = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isUser ? 'user' : 'bot'}`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.innerHTML = isUser ? text : formatResponse(text);
    
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}
```

**Thinking Process Display**:
```javascript
function addThinkingStep(message) {
    const stepDiv = document.createElement('div');
    stepDiv.className = 'thinking-step';
    
    // Highlight agent names and tools
    formattedMessage = message
        .replace(/\[(\w+Agent)\s*->/g, '<strong style="color: #667eea;">[$1 →</strong>')
        .replace(/run_cypher_query/g, '<code>run_cypher_query</code>')
        .replace(/ask_team_agent/g, '<code>ask_team_agent</code>');
    
    stepDiv.innerHTML = formattedMessage;
    currentThinkingContent.appendChild(stepDiv);
}
```

**CSS Styling** (`templates/chatbot.html`):
```css
/* User messages: right-aligned, purple gradient */
.message.user .message-content {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border-bottom-right-radius: 5px;
}

/* Bot messages: left-aligned, white with border */
.message.bot .message-content {
    background: white;
    color: #2c3e50;
    border: 1px solid #e0e0e0;
}

/* Thinking process: gradient background with steps */
.thinking-process {
    background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
    border-radius: 16px;
}

.thinking-step {
    padding: 8px 12px;
    margin: 4px 0;
    background: white;
    border-radius: 8px;
}

/* Interactive forms */
.interactive-form {
    background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
    border-radius: 16px;
    padding: 24px;
}
```

---

## 🎯 Summary of Key Integration Points

### **A2A Protocol Integration**
- **Location**: `src/a2a_chatbot_core.py`
- **Mechanism**: Orchestrator has local tools (`ask_team_agent`, etc.) that internally call `agent.chat()`
- **Benefit**: Hierarchical multi-agent collaboration with clear delegation

### **MCP Integration**
- **Location**: `src/mcp_server.py` (server), `src/a2a_chatbot_core.py` (client)
- **Mechanism**: MCP server exposes tools via stdio, agents call via `session.call_tool()`
- **Benefit**: Standardized tool interface, easy to add new data sources

### **Real-time UI Updates**
- **Location**: `src/web_chatbot.py` (SSE streaming), `templates/chatbot.html` (EventSource)
- **Mechanism**: Backend yields SSE messages as agents work, frontend renders in real-time
- **Benefit**: Transparent AI process, user sees agent reasoning

### **Interactive Forms**
- **Location**: `src/web_chatbot.py` (detection), `templates/chatbot.html` (rendering)
- **Mechanism**: Backend detects missing params, sends form schema, frontend renders inputs
- **Benefit**: Guided user input, context-aware form fields

### **Multi-Database Architecture**
- **Neo4j**: Team/organizational graph data
- **PostgreSQL**: Food preferences, dietary restrictions
- **VictoriaLogs**: Analytics, system logs, restaurant data
- **OpenWeather API**: Real-time weather forecasts

---

## 🚀 Request Flow Example: "Plan a trip to Goa for Sarah's team"

```
1. USER → FRONTEND
   - Types query in input field
   - Clicks "Send" button

2. FRONTEND → BACKEND
   - POST /chat_stream
   - Body: {"message": "Plan a trip to Goa for Sarah's team"}
   - Opens SSE stream

3. BACKEND → CHATBOT MANAGER
   - Gets/creates session for user
   - Initializes if needed (MCP + agents)
   - Sets up log callback for streaming

4. CHATBOT MANAGER → MCP SERVER
   - Spawns mcp_server.py subprocess
   - Discovers tools: run_cypher_query, run_sql_query, etc.
   - Creates 4 agents + orchestrator

5. ORCHESTRATOR → TEAM AGENT (A2A)
   - Calls ask_team_agent("Get ALL Sarah's team members with emails")
   - Log: "[Orchestrator] 🎯 Consulting Team Agent"

6. TEAM AGENT → MCP SERVER
   - Calls run_cypher_query("MATCH (e:Employee)-[:WORKS_IN]->(t:Team)...")
   - Log: "[TeamAgent -> Tool] run_cypher_query(...)"

7. MCP SERVER → NEO4J
   - Executes Cypher query
   - Returns: [{"name": "Alice", "email": "alice@..."}, ...]
   - Log: "[TeamAgent <- Result] Found 3 members"

8. TEAM AGENT → ORCHESTRATOR
   - Returns: "Sarah's team has 3 members: Alice, Bob, Charlie"

9. ORCHESTRATOR → FOOD AGENT (A2A)
   - Calls ask_food_agent("Get food preferences for alice@..., bob@..., charlie@...")
   - Log: "[Orchestrator] 🎯 Consulting Food Agent"

10. FOOD AGENT → MCP SERVER
    - Calls run_sql_query("SELECT ... FROM employee_food_preferences...")
    - Log: "[FoodAgent -> Tool] run_sql_query(...)"

11. MCP SERVER → POSTGRESQL
    - Executes SQL query
    - Returns dietary restrictions and preferences
    - Log: "[FoodAgent <- Result] Found preferences"

12. FOOD AGENT → ORCHESTRATOR
    - Returns: "1 vegetarian, preferences: Indian, seafood"

13. ORCHESTRATOR → TRAVEL AGENT (A2A)
    - Calls ask_travel_agent("Plan trip to Goa for 3 people, preferences: food, culture, vegetarian options")
    - Log: "[Orchestrator] 🎯 Consulting Travel Agent"

14. TRAVEL AGENT → MCP SERVER
    - Calls get_trip_recommendations(location="Goa", num_people=3, preferences="food, culture")
    - Log: "[TravelAgent -> Tool] get_trip_recommendations(...)"

15. MCP SERVER → OPENWEATHER API
    - GET api.openweathermap.org/forecast?q=Goa
    - Returns weather forecast
    - Log: "[TravelAgent <- Result] Weather: 28°C, sunny"

16. TRAVEL AGENT → ORCHESTRATOR
    - Returns: Complete trip plan with weather, activities, recommendations

17. ORCHESTRATOR → ANALYTICS AGENT (A2A)
    - Calls ask_analytics_agent("Get vegetarian restaurants in Goa")
    - Log: "[Orchestrator] 🎯 Consulting Analytics Agent"

18. ANALYTICS AGENT → MCP SERVER
    - Calls query_victorialogs("log_type:restaurant_recommendation AND city:Goa AND vegetarian_friendly:true")
    - Log: "[AnalyticsAgent -> Tool] query_victorialogs(...)"

19. MCP SERVER → VICTORIALOGS
    - Queries log database
    - Returns restaurant list with ratings
    - Log: "[AnalyticsAgent <- Result] Found 5 restaurants"

20. ANALYTICS AGENT → ORCHESTRATOR
    - Returns: List of vegetarian restaurants with ratings

21. ORCHESTRATOR → BACKEND
    - Synthesizes all responses
    - Returns comprehensive trip plan

22. BACKEND → FRONTEND (SSE)
    - Streams all logs in real-time
    - Final message: Complete trip plan with:
      * Team info (3 members)
      * Dietary needs (1 vegetarian)
      * Weather (28°C, sunny)
      * Activities (beaches, temples, food tours)
      * Restaurant recommendations (5 vegetarian options)
      * Travel tips

23. FRONTEND → USER
    - Displays thinking process in collapsible box
    - Shows formatted response with markdown
    - User sees complete trip plan
```

---

## 📝 Configuration & Environment

**Required Environment Variables** (`.env`):
```bash
# Google Gemini API
GOOGLE_API_KEY=your_gemini_api_key

# OpenWeather API (optional, for real-time weather)
OPENWEATHER_API_KEY=your_openweather_api_key

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=travel_planner
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password

# VictoriaLogs
VICTORIALOGS_URL=http://localhost:9428
```

**Running the Application**:
```bash
# Install dependencies
pip install -r requirements.txt

# Start databases (Docker)
docker-compose up -d

# Start Flask web server
python src/web_chatbot.py

# Open browser
http://localhost:5000
```

---

## 🎓 Key Takeaways

1. **A2A Protocol**: Enables hierarchical agent collaboration via local tools
2. **MCP Integration**: Standardized interface for database and API access
3. **Real-time Streaming**: SSE provides transparent AI reasoning to users
4. **Interactive Forms**: Dynamic form generation based on conversation context
5. **Multi-Agent System**: Specialized agents for specific domains (team, food, travel, analytics)
6. **Async Processing**: Non-blocking message handling with background threads
7. **Session Management**: Isolated state per user for concurrent access
8. **Tool Routing**: Automatic distinction between MCP tools and A2A delegation
9. **Logging**: Comprehensive activity logs for debugging and transparency
10. **Markdown Rendering**: Rich text formatting for enhanced user experience

This architecture demonstrates a production-ready multi-agent AI system with clean separation of concerns, scalable design, and excellent user experience through real-time feedback and interactive elements.
