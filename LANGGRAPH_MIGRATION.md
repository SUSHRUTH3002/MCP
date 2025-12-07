# LangGraph Migration Guide

## Overview

The A2A chatbot has been successfully migrated from a basic agent-to-agent communication system to a **production-ready LangGraph-based architecture**. This provides advanced orchestration, state management, and observability features.

## What Changed?

### Architecture Evolution

**Before (Original):**
```
User Input → Orchestrator → Agent1 → Agent2 → Agent3 → Response
```
- Simple sequential execution
- No state persistence
- Limited error handling
- Hard to debug and monitor

**After (LangGraph):**
```
User Input → StateGraph with Checkpointing
    ↓
Orchestrator Node (Planning)
    ↓
Conditional Routing
    ↓
Agent Nodes (Parallel/Sequential)
    ↓
Synthesizer Node
    ↓
Persistent State + Response
```
- Graph-based execution with conditional routing
- Full state management with checkpointing
- Advanced error handling and recovery
- Complete observability and logging
- Production-ready architecture

## Key Features

### 1. **State Management** ✅
```python
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    user_input: str
    orchestrator_plan: Optional[str]
    team_data: Optional[dict]
    food_data: Optional[dict]
    travel_data: Optional[dict]
    agent_responses: dict
    final_response: Optional[str]
    error: Optional[str]
    metadata: dict
```

All conversation context is maintained in a typed state object that flows through the graph.

### 2. **Checkpointing & Persistence** ✅
```python
memory = MemorySaver()
app = workflow.compile(checkpointer=memory)
```

- Conversation history is automatically saved
- State can be recovered after interruptions
- Multi-turn conversations with full context
- Thread-based conversation management

### 3. **Conditional Routing** ✅
```python
workflow.add_conditional_edges(
    "orchestrator",
    self.route_after_orchestrator,
    {
        "team_agent": "team_agent",
        "food_agent": "food_agent",
        "travel_agent": "travel_agent",
        "synthesizer": "synthesizer"
    }
)
```

- Dynamic routing based on query analysis
- Agents called only when needed
- Optimized execution paths
- Intelligent dependency resolution

### 4. **Observable Execution** ✅
```python
def log_agent_action(agent_name: str, action: str, details: str = ""):
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [{agent_name}] {action}: {details}")
```

- Real-time logging of all agent actions
- Tool call tracking
- Error visibility
- Performance metrics

### 5. **Enhanced Error Handling** ✅
```python
class AgentResponse(TypedDict):
    agent_name: str
    response: str
    tool_calls: List[dict]
    success: bool
    error: Optional[str]
```

- Structured error responses
- Graceful degradation
- Fallback routing mechanisms
- Detailed error tracking

### 6. **Intelligent Orchestration** ✅

The orchestrator now creates execution plans:
```json
{
    "agents_needed": ["team", "food", "travel"],
    "execution_order": ["team", "food", "travel"],
    "agent_queries": {
        "team": "Get all members of Alpha Team",
        "food": "Check their food preferences",
        "travel": "Plan a trip based on preferences"
    },
    "reasoning": "Need team info first, then preferences, then plan trip"
}
```

### 7. **Context Enrichment** ✅

Agents automatically receive context from previous agents:
```python
if state.get("team_data"):
    query = f"{query}\n\nContext from Team Agent:\n{state['team_data']['response']}"
```

## File Structure

```
src/
├── a2a_chatbot.py              # Original implementation (preserved)
├── a2a_chatbot_langgraph.py    # New LangGraph implementation
├── mcp_server.py                # MCP server (unchanged)
├── orchestrator.py              # Legacy (can be deprecated)
└── ...
```

## How to Use

### Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

### Running the LangGraph Version

```bash
# Navigate to project directory
cd e:\Projects\Trip\trip-planner-poc

# Run the LangGraph chatbot
python src\a2a_chatbot_langgraph.py
```

### Example Interactions

**Example 1: Simple Query**
```
You: Plan a trip to Paris

[Orchestrator] Analyzing query
[Orchestrator] Plan created: Agents: ['travel']
[TravelAgent] Processing
[TravelAgent] Tool Call: get_trip_recommendations
[Synthesizer] Success