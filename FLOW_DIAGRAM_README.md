# Flow Diagram Visualization Guide

## Overview
This directory contains a comprehensive Graphviz diagram showing the end-to-end flow of the "Plan a trip to Goa for Sarah's team" request through the distributed trip planner system.

## Files
- `FLOW_DIAGRAM.dot` - Graphviz source file with complete flow definition
- `FLOW_DIAGRAM_README.md` - This file

## How to Generate the Visual Diagram

### Option 1: Using Graphviz Command Line

#### Install Graphviz (if not already installed)

**macOS:**
```bash
brew install graphviz
```

**Ubuntu/Debian:**
```bash
sudo apt-get install graphviz
```

**Windows:**
Download from https://graphviz.org/download/

#### Generate PNG Image
```bash
dot -Tpng FLOW_DIAGRAM.dot -o FLOW_DIAGRAM.png
```

#### Generate SVG (Scalable)
```bash
dot -Tsvg FLOW_DIAGRAM.dot -o FLOW_DIAGRAM.svg
```

#### Generate PDF
```bash
dot -Tpdf FLOW_DIAGRAM.dot -o FLOW_DIAGRAM.pdf
```

### Option 2: Using Online Graphviz Editors

1. **Graphviz Online** (https://dreampuf.github.io/GraphvizOnline/)
   - Copy the contents of `FLOW_DIAGRAM.dot`
   - Paste into the editor
   - View the rendered diagram
   - Download as PNG/SVG

2. **Edotor** (https://edotor.net/)
   - Upload `FLOW_DIAGRAM.dot` file
   - View and export the diagram

3. **WebGraphviz** (http://www.webgraphviz.com/)
   - Paste the DOT code
   - Generate and download

### Option 3: Using VS Code Extension

1. Install "Graphviz Preview" extension in VS Code
2. Open `FLOW_DIAGRAM.dot`
3. Press `Cmd+Shift+P` (macOS) or `Ctrl+Shift+P` (Windows/Linux)
4. Type "Graphviz: Open Preview to the Side"
5. View the rendered diagram

## Diagram Features

### 51 Steps Covered
The diagram shows all 51 steps from user input to final UI rendering:
1. User types message
2-7. Frontend to API route communication
8. Orchestrator reasoning
9-17. Team Agent flow (Blue)
18-26. Food Agent flow (Green)
27-33. Travel Agent flow (Purple)
34-40. Analytics Agent flow (Red)
41-46. Response synthesis and return
47-51. Frontend rendering and display

### Component Layers

#### 1. **Frontend Layer** (Light Green)
- Chat.tsx component
- CopilotKit wrapper
- UI Cards (TeamCard, FoodCard, etc.)
- Communication timeline tracker

#### 2. **API Route Layer** (Light Yellow)
- Next.js API route handler
- CopilotRuntime
- A2AMiddlewareAgent (injects `send_message_to_a2a_agent`)
- HttpAgent

#### 3. **Orchestrator Layer** (Light Coral)
- orchestrator.py (Port 8000)
- LlmAgent with Gemini 2.5 Pro
- ADKAgent wrapper
- Task decomposition logic

#### 4. **Specialized Agents Layer** (Light Pink)
- team_agent.py (Port 8001) - Neo4j
- food_agent.py (Port 8002) - PostgreSQL
- travel_agent.py (Port 8003) - Weather API
- analytics_agent.py (Port 8004) - VictoriaLogs

#### 5. **MCP Layer** (Light Cyan)
- mcp_server.py with FastMCP
- db_utils.py with connection helpers
- Tool definitions (@mcp.tool())

#### 6. **Database Layer** (Light Gray)
- Neo4j (Graph database)
- PostgreSQL (Relational database)
- VictoriaLogs (Log analytics)
- OpenWeather API (External service)

### Technical Details Included

#### For Each Component:
- **File name** (e.g., `orchestrator.py`)
- **Port number** (e.g., Port 8000)
- **Module imports** (e.g., `from ag_ui_adk import...`)
- **Class names** (e.g., `LlmAgent`, `A2aAgentExecutor`)
- **Function calls** (e.g., `run_cypher_query()`, `get_neo4j_driver()`)
- **Variable names** (e.g., `orchestrator_llm`, `runner`)

#### For Each Data Flow:
- **Protocol used** (AG-UI, A2A, or MCP)
- **HTTP method and endpoint** (e.g., POST http://localhost:8001)
- **Data structure** (JSON examples)
- **Response format** (with actual data shapes)

### Color Coding

The diagram uses color-coded arrows to distinguish agent flows:
- **Blue arrows** 🔵: Team Agent flow (Steps 9-17)
- **Green arrows** 🟢: Food Agent flow (Steps 18-26)
- **Purple arrows** 🟣: Travel Agent flow (Steps 27-33)
- **Red arrows** 🔴: Analytics Agent flow (Steps 34-40)
- **Black arrows** ⚫: Main orchestration flow

### Response Data Boxes

White note-shaped boxes show actual JSON responses:
- **Team Data Response**: 3 team members with names and emails
- **Food Data Response**: Preferences, restrictions, and allergies
- **Travel Data Response**: Trip details, weather, recommendations
- **Analytics Data Response**: 8 restaurants with ratings
- **Final Synthesis**: Complete human-readable response

## Understanding the Flow

### Key Patterns to Notice

#### 1. Protocol Transitions
- **AG-UI Protocol**: User → Frontend → API Route → Orchestrator
- **A2A Protocol**: Orchestrator → Specialized Agents
- **MCP Protocol**: Agents → Databases/APIs

#### 2. Parallel Agent Calls
While shown sequentially in the diagram, the orchestrator can call agents in parallel:
- Team Agent + Food Agent (can run simultaneously)
- Travel Agent + Analytics Agent (can run simultaneously)

#### 3. Data Transformations
- User text → JSON request
- Agent responses → Structured JSON
- JSON → UI components (React cards)

#### 4. Tool Invocation Chain
```
Orchestrator LLM decides
  → send_message_to_a2a_agent(agentName, task)
    → A2AMiddleware routes to agent
      → Agent LLM receives task
        → Agent invokes MCP tool
          → MCP tool queries database
            → Database returns results
              → Agent formats JSON
                → Returns to orchestrator
                  → Orchestrator synthesizes
                    → Frontend renders
```

## Reading the Diagram

### Step-by-Step Guide

1. **Start at the top**: User input (blue oval)

2. **Follow the numbered arrows**: Each arrow is labeled with step numbers (1-51) and descriptions

3. **Notice the layers**: Components are grouped by function (Frontend, API, Orchestrator, Agents, MCP, Databases)

4. **Track protocol changes**: Look for "Protocol: AG-UI" and "Protocol: A2A" labels

5. **Observe parallel paths**: Blue, green, purple, and red paths show different agent flows

6. **Read the code snippets**: Each box contains actual code and function names used in implementation

7. **Check the legend**: Bottom-right corner explains protocols and color coding

## Example Use Cases

### For Developers
- Understand the complete request lifecycle
- Identify integration points between components
- Debug issues by tracing the flow
- Plan new features by seeing existing patterns

### For System Architects
- Visualize component interactions
- Understand protocol boundaries
- Identify potential bottlenecks
- Design similar distributed systems

### For Non-Technical Stakeholders
- See the big picture of system operation
- Understand data flow without code
- Appreciate system complexity
- Make informed decisions about features

## Customization

You can modify `FLOW_DIAGRAM.dot` to:
- Add new agents or components
- Change colors or styles
- Add more detail to specific areas
- Create focused views of subsystems
- Generate alternative layouts (LR for left-to-right)

### Example: Change to Left-to-Right Layout
```dot
// Change this line at the top:
rankdir=TB;  // Top to Bottom

// To:
rankdir=LR;  // Left to Right
```

## Tips for Best Viewing

1. **For detailed inspection**: Use SVG format (zoomable)
2. **For presentations**: Use PDF format (high quality)
3. **For documentation**: Use PNG format (widely compatible)
4. **For web**: Use SVG with HTML embed

## Troubleshooting

### Diagram too large?
- Generate as SVG for infinite zoom
- Or split into multiple focused diagrams

### Text overlapping?
- Increase `fontsize` values in the DOT file
- Adjust node sizes with width/height attributes

### Colors not showing?
- Check that Graphviz version supports color names
- Use hex codes instead: `fillcolor="#90EE90"` for lightgreen

## Related Documentation

- `END_TO_END_FLOW_DOCUMENTATION.md` - Detailed text documentation
- `ARCHITECTURE.md` - System architecture overview
- `QUICK_REFERENCE.md` - Quick reference guide

## Questions?

This diagram represents the actual implementation in the codebase. Each component, function, and module name corresponds to real files in the project:

- Frontend: `frontend-new/`
- Orchestrator: `src/distributed/orchestrator.py`
- Agents: `src/distributed/team_agent.py`, `food_agent.py`, etc.
- MCP Server: `src/mcp_server.py`
- Database Utils: `src/db_utils.py`

Refer to these files for implementation details!
