# Agent Activity Logs Feature

## Overview
The web application now displays **real-time agent activity logs** that show exactly what each agent is doing during query processing. This provides full transparency into the Agent-to-Agent (A2A) orchestration process.

## What You'll See

When you ask a question, you'll now see a detailed activity log showing:

### 1. **Orchestrator Actions** (Red Border)
- Shows when the Orchestrator decides which agents to call
- Example: `[Orchestrator -> Tool] ask_team_agent({'query': 'Get ALL members of Alpha Team...'})`

### 2. **Agent Tool Calls** (Orange Border)  
- Shows when an agent uses a database or API tool
- Example: `[TeamAgent -> Tool] run_cypher_query({'query': "MATCH (e:Employee)..."})`

### 3. **Tool Results** (Blue Border)
- Shows the data returned from database queries or API calls
- Example: `[TeamAgent <- Result] [{"name": "Ravi Verma", "email": "ravi.verma@example.com"}...]`

### 4. **Agent Responses** (Blue Border)
- Shows the processed response from each agent
- Example: `[Orchestrator <- Result] Here are the members of the Alpha Team: - Ravi Verma...`

## Visual Design

The activity log appears as a **collapsible card** with:
- **Purple gradient header**: "🧠 Agent Activity Log"
- **Color-coded entries**: Different colors for different action types
- **Monospace font**: Easy to read technical details
- **Scrollable content**: Handles long logs gracefully
- **Auto-scroll**: New entries appear smoothly

## Example Query Flow

**Query:** "Who is in Alpha Team?"

**Activity Log Shows:**
```
🔍 Analyzing your request...
⚙️ Initializing AI agents...
✅ All agents ready
🤖 Orchestrator deciding which agents to consult...

[Orchestrator -> Tool] ask_team_agent({'query': 'Get ALL members of Alpha Team with their names and emails'})
[TeamAgent -> Tool] run_cypher_query({'query': "MATCH (e:Employee)-[:WORKS_IN]->(t:Team {name: 'Alpha Team'}) RETURN e.name AS name, e.email AS email"})
[TeamAgent <- Result] [{"name": "Ravi Verma", "email": "ravi.verma@example.com"}, {"name": "Jane Smith"...
[Orchestrator <- Result] Here are the members of the Alpha Team: - Ravi Verma, email: ravi.verma@example.com...

✨ Response generated successfully
```

## Technical Implementation

### Backend (a2a_chatbot_core.py)
- Added `log_callback` parameter to `Agent` class
- Each agent logs tool calls and results via callback
- Orchestrator logs agent delegation decisions
- Callback function captures logs for UI display

### Backend (web_chatbot.py)
- `log_thinking()` function collects logs per session
- Logs stored in `thinking_logs` dictionary
- Returned with response in `/chat` endpoint

### Frontend (chatbot.html)
- `addThinkingProcess()` creates styled activity log card
- Automatic color-coding based on message type
- Smooth animations for new entries
- Responsive design with max-height and scrolling

## Benefits

1. **Transparency**: See exactly how your query is processed
2. **Debugging**: Identify which agent/tool had issues
3. **Learning**: Understand the A2A orchestration pattern
4. **Trust**: Know what data is being accessed
5. **Performance**: See which operations take time

## Color Coding

| Color | Type | Example |
|-------|------|---------|
| 🔴 Red | Orchestrator actions | Agent delegation decisions |
| 🟢 Green | Agent actions | Agent processing queries |
| 🟠 Orange | Tool calls | Database queries, API calls |
| 🔵 Blue | Results | Data returned from tools/agents |

## Try It Out!

Visit http://localhost:5001 and ask any question. You'll see the complete agent activity log showing every step of the process!

**Example Queries:**
- "Who is in Alpha Team?"
- "What are Sarah's dietary restrictions?"
- "Plan a trip to Paris for 4 people"
- "Show me the most popular destinations"
