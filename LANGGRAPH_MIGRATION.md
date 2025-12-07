# LangGraph Migration Guide

## Overview

This document describes the migration from the MCP/A2A protocol-based chatbot to a LangGraph-based implementation. The migration preserves all existing functionality while adding enhanced capabilities for better state management, conditional routing, and agent orchestration.

## Architecture Comparison

### Original MCP/A2A Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    ChatbotManager                           │
│  ┌─────────────────────────────────────────────────────┐   │
│  │               ChatbotSession                        │   │
│  │  ┌─────────────────────────────────────────────┐   │   │
│  │  │           Orchestrator (Agent)               │   │   │
│  │  │  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐│   │   │
│  │  │  │ Team   │ │ Food   │ │Travel  │ │Analytic││   │   │
│  │  │  │ Agent  │ │ Agent  │ │ Agent  │ │ Agent  ││   │   │
│  │  │  └───┬────┘ └───┬────┘ └───┬────┘ └───┬────┘│   │   │
│  │  └──────┼──────────┼──────────┼──────────┼─────┘   │   │
│  │         │          │          │          │         │   │
│  │  ┌──────▼──────────▼──────────▼──────────▼─────┐   │   │
│  │  │              MCP Client Session             │   │   │
│  │  └──────────────────┬──────────────────────────┘   │   │
│  └─────────────────────┼──────────────────────────────┘   │
└────────────────────────┼──────────────────────────────────┘
                         │
                ┌────────▼────────┐
                │   MCP Server    │
                │  (mcp_server.py)│
                └────────┬────────┘
                         │
         ┌───────────────┼───────────────┐
         ▼               ▼               ▼
    ┌────────┐      ┌────────┐      ┌────────┐
    │ Neo4j  │      │Postgres│      │External│
    │        │      │        │      │  APIs  │
    └────────┘      └────────┘      └────────┘
```

### New LangGraph Architecture

```
                    ┌─────────────────────────────────────┐
                    │         TripPlannerGraph            │
                    │  ┌─────────────────────────────┐   │
                    │  │      StateGraph<AgentState>  │   │
                    │  │                              │   │
    START ──────────┼──┼──▶ [orchestrator_node]       │   │
                    │  │           │                  │   │
                    │  │     ┌─────▼─────┐            │   │
                    │  │     │  Router   │            │   │
                    │  │     └─────┬─────┘            │   │
                    │  │   ┌───────┼───────┬──────┐   │   │
                    │  │   ▼       ▼       ▼      ▼   │   │
                    │  │ [team] [food] [travel] [ana] │   │
                    │  │   │       │       │      │   │   │
                    │  │   └───────┴───────┴──────┘   │   │
                    │  │           │                  │   │
                    │  │     ┌─────▼─────┐            │   │
                    │  │     │synthesizer│            │   │
                    │  │     └─────┬─────┘            │   │
                    │  │           │                  │   │
    END ◀───────────┼──┼───────────┘                  │   │
                    │  │                              │   │
                    │  │  MemorySaver (Checkpointing) │   │
                    │  └─────────────────────────────┘   │
                    └─────────────────────────────────────┘
```

## Key Changes

### 1. State Management

**Before (MCP/A2A):**
- State scattered across multiple class instances
- Chat history managed by Gemini SDK
- Context passed as function parameters

**After (LangGraph):**
```python
class AgentState(TypedDict):
    messages: Annotated[Sequence[Message], add_messages]
    current_agent: Optional[str]
    pending_tasks: List[str]
    completed_tasks: List[str]
    context: Dict[str, Any]
    team_data: Optional[Dict]
    food_data: Optional[Dict]
    travel_data: Optional[Dict]
    analytics_data: Optional[Dict]
    final_response: Optional[str]
    error: Optional[str]
    requires_human_input: bool
    session_id: str
```

### 2. Orchestration Logic

**Before (MCP/A2A):**
- Orchestrator is an LLM Agent with local tools
- Uses `ask_*_agent` functions for delegation
- Sequential execution based on LLM decisions

**After (LangGraph):**
- Declarative graph with conditional edges
- Explicit routing logic
- Parallel execution support
- Built-in checkpointing

### 3. Tool Integration

**Before (MCP/A2A):**
```python
# Tools defined in mcp_server.py
@mcp.tool()
def run_cypher_query(query: str) -> str:
    ...

# Called via MCP session
result = await session.call_tool("run_cypher_query", arguments={"query": cypher})
```

**After (LangGraph):**
```python
# Tools as static methods
class MCPTools:
    @staticmethod
    def run_cypher_query(query: str) -> str:
        ...

# Direct function calls
result = MCPTools.run_cypher_query(query)
```

## File Structure

```
src/
├── a2a_chatbot_core.py      # Original MCP/A2A implementation
├── a2a_chatbot.py           # Original CLI interface
├── chatbot.py               # Basic MCP chatbot
├── mcp_server.py            # MCP server (still used)
├── db_utils.py              # Database utilities
├── orchestrator.py          # Basic orchestrator demo
│
├── langgraph_chatbot.py     # ✨ New LangGraph implementation
├── langgraph_advanced.py    # ✨ Advanced features
└── web_langgraph.py         # ✨ Web interface for LangGraph
```

## Feature Comparison

| Feature | MCP/A2A | LangGraph | LangGraph Advanced |
|---------|---------|-----------|-------------------|
| Multi-agent orchestration | ✅ | ✅ | ✅ |
| State persistence | ❌ | ✅ | ✅ |
| Checkpointing | ❌ | ✅ | ✅ |
| Conditional routing | Via LLM | Declarative | Declarative |
| Parallel execution | ❌ | ✅ | ✅ |
| Human-in-the-loop | ❌ | ❌ | ✅ |
| Retry logic | ❌ | ❌ | ✅ |
| Execution tracking | ❌ | Basic | Full |
| Error recovery | Basic | ✅ | ✅ |
| Streaming support | ❌ | ✅ | ✅ |

## Usage

### Basic LangGraph Chatbot

```python
from langgraph_chatbot import TripPlannerGraph

# Initialize
graph = TripPlannerGraph()

# Chat
response = await graph.chat("Plan a trip to Goa for Alpha Team")
print(response)

# Stream events
async for event in graph.stream_chat("What are popular destinations?"):
    print(event)
```

### Advanced LangGraph Chatbot

```python
from langgraph_advanced import AdvancedTripPlannerGraph

# Initialize with human-in-the-loop
graph = AdvancedTripPlannerGraph(enable_hitl=True)

# Chat with full state tracking
response = await graph.chat("Book a trip to Paris", session_id="user123")
```

### Web Interface

```bash
# Run the Flask server
python src/web_langgraph.py

# Open in browser
# http://localhost:5000
```

## Running the Applications

### CLI - Basic LangGraph
```bash
cd trip-planner-poc
python src/langgraph_chatbot.py
```

### CLI - Advanced LangGraph
```bash
cd trip-planner-poc
python src/langgraph_advanced.py
```

### Web Interface
```bash
cd trip-planner-poc
python src/web_langgraph.py
```

## Graph Visualization

The LangGraph implementation includes a Mermaid diagram:

```mermaid
graph TD
    START([Start]) --> O[Orchestrator]
    O --> R{Router}
    R -->|team| TA[Team Agent]
    R -->|food| FA[Food Agent]
    R -->|travel| TrA[Travel Agent]
    R -->|analytics| AA[Analytics Agent]
    R -->|synthesize| S[Synthesizer]
    
    TA --> CP{Check Pending}
    FA --> CP
    TrA --> CP
    AA --> CP
    
    CP -->|continue| O
    CP -->|done| S
    
    S --> END([End])
```

## Migration Notes

### Breaking Changes
- None for external interfaces. The web API remains compatible.

### New Dependencies
```
langgraph>=0.2.0
langchain>=0.3.0
langchain-core>=0.3.0
```

### Configuration
- Same environment variables (`.env` file)
- Same database connections
- Same external API integrations

## Benefits of Migration

1. **Better State Management**: Explicit state schema with TypedDict ensures type safety and clear data flow.

2. **Checkpointing**: Automatic conversation persistence allows resuming sessions.

3. **Conditional Routing**: Declarative edges make the flow easier to understand and modify.

4. **Streaming**: Native support for streaming responses enables real-time UI updates.

5. **Debugging**: State can be inspected at any point in the graph.

6. **Scalability**: The graph structure is more maintainable as complexity grows.

7. **Human-in-the-Loop**: Built-in support for human intervention when needed.

## Future Enhancements

With LangGraph, the following enhancements become easier:

1. **Parallel Agent Execution**: Run independent agents simultaneously
2. **Agent Subgraphs**: Encapsulate complex agent logic in subgraphs
3. **Dynamic Routing**: Adjust routing based on runtime conditions
4. **Feedback Loops**: Allow agents to request more information
5. **Multi-turn Planning**: Maintain complex planning state across turns
6. **Observability**: Integrate with LangSmith for tracing and monitoring
