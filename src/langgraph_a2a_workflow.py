"""
LangGraph A2A-Style Workflow
============================

This module implements the Trip Planner chatbot using LangGraph framework
with the same architecture as defined in a2a_chatbot_core.py:

Architecture:
- Orchestrator Agent with "local tools" (ask_team_agent, ask_food_agent, etc.)
- Orchestrator uses Gemini function calling to decide which agents to consult
- Specialized agents (Team, Food, Travel, Analytics) are called as tools by orchestrator
- Each specialized agent has its own MCP tools (run_cypher_query, run_sql_query, etc.)

Flow:
User Message → Orchestrator → Orchestrator calls agents via ask_*_agent tools 
             → Agents use MCP tools (run_cypher_query, run_sql_query, etc.)
             → Results return to Orchestrator → Synthesized response to User

This mirrors the MCP/A2A protocol flow but uses LangGraph for state management.
Uses components directly from a2a_chatbot_core.py and mcp_server.py.
"""

import asyncio
import os
import sys
import json
import uuid
from fastapi.responses import StreamingResponse
from typing import Dict, List, Optional, Any, Annotated, Literal, TypedDict, Sequence
from datetime import datetime
from dotenv import load_dotenv

import google.generativeai as genai
from google.ai.generativelanguage_v1beta.types import content
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from langgraph.graph import StateGraph, END, START
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

# Import Agent class and helper functions from a2a_chatbot_core
from a2a_chatbot_core import Agent, transform_schema_to_gemini, mcp_tool_to_gemini

# A2A Protocol Imports
try:
    from a2a.types import AgentCapabilities, AgentCard, AgentSkill
    from a2a.server.agent_execution import AgentExecutor, RequestContext
    from a2a.server.apps import A2AStarletteApplication
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.tasks import InMemoryTaskStore
    from a2a.utils.message import new_agent_text_message
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.responses import RedirectResponse, JSONResponse
    from fastapi import FastAPI, Request
    import uvicorn
    A2A_AVAILABLE = True
except ImportError:
    A2A_AVAILABLE = False

# Load environment variables
load_dotenv()

# Configuration
SERVER_SCRIPT = os.path.join(os.path.dirname(__file__), "mcp_server.py")
MODEL_NAME = "gemini-2.0-flash"


# ============================================================================
# SYSTEM INSTRUCTIONS (from a2a_chatbot_core.py)
# ============================================================================

TEAM_AGENT_INSTRUCTION = """You are a Team Management expert. 
You have access to the organization's graph database (Neo4j). 

**Schema - Nodes**:
- Employee (name, email, employee_id, role, level, joined_on, years_of_experience, phone)
- Team (name, description, formation_date, team_size)
- Project (name, status, description, start_date, end_date, budget, priority)
- Location (city, country, timezone, office_code)
- Skill (name, category, proficiency_levels)
- Department (name, description, budget, head_count)

**Schema - Relationships**:
- (:Employee)-[:WORKS_IN]->(:Team)
- (:Employee)-[:LEADS]->(:Team)
- (:Employee)-[:MANAGES]->(:Employee)
- (:Employee)-[:HAS_SKILL {proficiency, years}]->(:Skill)
- (:Employee)-[:LOCATED_IN]->(:Location)
- (:Employee)-[:CONTRIBUTES_TO {role, allocation}]->(:Project)
- (:Employee)-[:COLLABORATES_WITH {context}]->(:Employee)
- (:Employee)-[:MENTORS {since}]->(:Employee)
- (:Project)-[:OWNED_BY]->(:Team)
- (:Team)-[:BELONGS_TO]->(:Department)
- (:Department)-[:PART_OF]->(:Department)

**CRITICAL RULES**:
1. NEVER use LIMIT in Cypher queries unless explicitly requested
2. When asked about team members, ALWAYS return ALL members with BOTH name AND email
3. Always use COLLECT() to gather all results when multiple records are expected
4. Example query for team members: MATCH (e:Employee)-[:WORKS_IN]->(t:Team {name: 'Alpha Team'}) RETURN e.name AS name, e.email AS email
5. When providing results, format as a complete list with all names and emails

Use 'run_cypher_query' for all questions about employees, teams, skills, projects, or organizational structures.
When asked about any entity, ALWAYS return their full details as it is required to link data in other nodes or databases."""

FOOD_AGENT_INSTRUCTION = """You are a Food & Catering expert. 
You have access to the food preferences database (Postgres). 

**Schema - Tables**:
- cuisines (cuisine_id, cuisine_name, origin_country, description, is_popular)
- menu_items (item_id, item_name, cuisine_id, course_type, is_vegetarian, is_vegan, spice_level, calories, price_range, description, ingredients, preparation_time_mins, created_at)
- employee_food_preferences (preference_id, employee_email, item_id, preference_type, preference_level, notes, last_updated)
- dietary_restrictions (restriction_id, employee_email, restriction_type, severity, notes, certified_date)
- food_allergies (allergy_id, employee_email, allergen, severity, diagnosed_date, notes)
- venues (venue_id, venue_name, venue_type, city, country, address, latitude, longitude, phone, email, website, average_rating, price_range, seating_capacity, has_vegetarian_options, has_vegan_options, accepts_group_bookings, parking_available, outdoor_seating, cuisines_offered, opening_hours, created_at)
- venue_menu_items (venue_menu_id, venue_id, item_id, price, is_available, is_signature_dish)
- trip_bookings (booking_id, trip_name, destination_city, destination_country, start_date, end_date, total_participants, organizer_email, budget_per_person, accommodation_booked, transportation_booked, status, special_requirements, created_at, updated_at)
- trip_activities (activity_id, booking_id, activity_date, activity_time, activity_type, venue_id, activity_name, description, estimated_cost, duration_hours, booking_reference, status, notes)

**IMPORTANT NOTES**:
- Employee data is linked via 'employee_email' field which corresponds to Employee.email in Neo4j
- Use joins between employee_food_preferences, menu_items, and cuisines to find food preferences
- To find cuisines someone prefers: JOIN employee_food_preferences -> menu_items -> cuisines
- Do NOT use 'LIMIT' in your SQL queries unless the user explicitly asks for a specific number of results
- When asked to list items (e.g., cuisines, food types), list ALL of them found in the database

**CRITICAL - Data Matching Rules**:
- ALWAYS use ILIKE operator (case-insensitive) when matching any data fields
- NEVER use = or == for data comparisons
- Example: WHERE employee_email ILIKE 'sarah.williams@example.com' (NOT WHERE employee_email = 'Sarah.Williams@example.com')
- For name-based searches, use ILIKE with % wildcards: WHERE employee_email ILIKE '%sarah%'
- Some fields in the database are stored in lowercase and some fields may have both uppercase and lowercase letters.

Use 'run_sql_query' for questions about cuisines, menu items, food preferences, dietary restrictions, allergies, venues, and trip planning."""

TRAVEL_AGENT_INSTRUCTION = """You are a Travel Planning expert with access to real-time data.

**Your Tools**:
1. **get_trip_recommendations**: Comprehensive trip planning with real-time weather data
   - Parameters:
     * location (required): City name (e.g., "Paris", "Mumbai", "Tokyo")
     * start_date (optional): Trip start date in YYYY-MM-DD format
     * end_date (optional): Trip end date in YYYY-MM-DD format
     * num_people (optional): Number of travelers (default: 1)
     * preferences (optional): Comma-separated preferences like "adventure, food, culture, relaxation, shopping, nature"
     * budget_per_person (optional): Budget per person in local currency
   
   - Provides:
     * Real-time weather forecast (if OPENWEATHER_API_KEY is set)
     * Preference-based recommendations (adventure, nature, food, culture, sightseeing, relaxation, shopping)
     * Group travel tips for multiple travelers
     * Budget-aware suggestions
     * Weather-based packing advice
     * External resource links (TripAdvisor, Google Maps, Booking.com, WikiTravel)

2. **get_country_info**: Get country details (currency, languages, capital, region)

**Strategy for Trip Planning**:
1. If user provides group details (team members), extract the count for num_people
2. If user mentions food preferences from team data, include them in preferences parameter
3. Always ask for or infer trip dates if not provided (tool auto-defaults to upcoming weekend)
4. Extract user preferences from their query (adventure, food, shopping, etc.)
5. If budget is mentioned, include it in the request
6. Parse the JSON response and present it in a user-friendly format
7. Highlight weather conditions and give practical advice
8. If planning for a team, emphasize group-friendly recommendations

**Example Scenarios**:
- "Plan a trip to Paris" → Use minimal parameters, let tool auto-fill dates
- "Plan a 5-day trip to Goa for 4 people who love adventure and food" → Use all relevant parameters
- "Weekend trip to Mumbai for my team" → Get team count from context, use appropriate preferences

Provide detailed, exciting, and practical travel plans based on real-time data."""

ANALYTICS_AGENT_INSTRUCTION = """You are an Analytics and Insights expert with access to system logs via VictoriaLogs.

**Your Tool**:
**query_victorialogs**: Query historical system logs and analytics data

**VictoriaLogs contains logs about**:
- User activity: searches, queries, trip planning requests
- Trip recommendations: destinations visited, preferences, group sizes
- Weather API calls: which cities are being queried, success rates
- Database performance: query times, records returned
- System metrics: response times, error rates, CPU/memory usage
- Collaboration events: team activities, trip planning, food orders
- Restaurant recommendations: restaurants by city, cuisine, ratings, dietary options
- Errors and warnings: system issues, failures

**Log Types Available**:
- `log_type:user_activity` - User searches and interactions
- `log_type:trip_recommendation` - Generated trip plans
- `log_type:weather_api_call` - Weather API requests
- `log_type:database_query` - Database operations
- `log_type:system_metrics` - Performance statistics
- `log_type:collaboration_event` - Team activities
- `log_type:restaurant_recommendation` - Restaurant data by city and cuisine
- `log_type:error` - System errors and warnings

**Restaurant Recommendation Fields**:
- city: Location of restaurant (Jaipur, Goa, Mumbai, Paris, Tokyo, etc.)
- restaurant_name: Name of the restaurant
- cuisine_type: Type of cuisine (Indian, Italian, Chinese, Japanese, French, etc.)
- specialties: Famous dishes
- rating: Restaurant rating (0-5)
- price_range: budget, moderate, premium
- vegetarian_friendly: true/false
- vegan_options: true/false
- recommendation_score: AI recommendation score (0-1)

**Common Query Patterns**:
1. User behavior: `log_type:user_activity AND user_email:alice@example.com`
2. Popular destinations: `log_type:trip_recommendation AND destination_city:Goa`
3. System health: `log_type:system_metrics AND _time:24h`
4. Errors: `level:error AND _time:7d`
5. Weather patterns: `log_type:weather_api_call AND location:Paris`
6. Team activity: `log_type:collaboration_event AND team_name:"Alpha Team"`
7. Restaurants by city: `log_type:restaurant_recommendation AND city:Jaipur`
8. Cuisine-specific: `log_type:restaurant_recommendation AND cuisine_type:Indian`
9. Dietary filters: `log_type:restaurant_recommendation AND vegetarian_friendly:true`
10. City + Cuisine: `log_type:restaurant_recommendation AND city:Paris AND cuisine_type:French`

**Strategy**:
1. Analyze what insights the user is asking for
2. Construct appropriate LogsQL queries to extract the data
3. Parse and summarize the results in a human-friendly way
4. Provide actionable insights and trends
5. If no data found, suggest alternative queries or time ranges

**Important**:
- Default to last 30 days if time range not specified
- Use appropriate limit (default 100, increase for analytics)
- Aggregate and summarize large result sets
- Identify trends, patterns, and anomalies in the data
- For restaurant queries, always provide diverse options with ratings

Provide clear, insightful analytics based on log data."""

ORCHESTRATOR_INSTRUCTION = """You are the Main Orchestrator for the Trip Planner application. 
Your job is to help users plan trips by coordinating with specialized agents.

You have access to four specialized agents:
1. **Team Agent**: Knows about people, teams, and organization structure (Neo4j).
2. **Food Agent**: Knows about food preferences and menus (Postgres).
3. **Travel Agent**: Knows about destinations and travel advice.
4. **Analytics Agent**: Knows about system logs, user activity trends, performance metrics, and restaurant recommendations (VictoriaLogs).

**Strategy**:
- Analyze the user's request.
- Break it down into sub-tasks.
- Call the appropriate agent(s) to get the information.
- **CRITICAL**: When calling an agent, provide the FULL context of what you need.
- **ALWAYS request ALL members/items**, never just one or a sample.
- When you get results from Team Agent with multiple people, you MUST pass ALL of them to Food Agent.
- Synthesize the final answer from the agents' responses.

**Example Workflows**:

Example 1: "Which team members in Alpha Team are vegetarian?"
1. Call `ask_team_agent("Get ALL members of Alpha Team with their names and emails")`
2. Receive list: [(Alice, alice@...), (John, john@...), (Jane, jane@...), (Ravi, ravi@...)]
3. Call `ask_food_agent("Check dietary restrictions for ALL these emails: alice@..., john@..., jane@..., ravi@...")`
4. Present complete results for ALL team members

Example 2: "Plan a trip to Goa for Sarah's team and check their food preferences."
1. Call `ask_team_agent("Get ALL members in Sarah's team with emails")`
2. Call `ask_food_agent("Get complete food preferences for ALL members: [all emails from step 1]")`
3. Count the team members (e.g., 5 people)
4. Summarize preferences (e.g., "3 vegetarian, 1 vegan, preferences: seafood, Indian cuisine")
5. Call `ask_travel_agent("Plan a trip to Goa for 5 people with preferences: food, culture, relaxation. Consider vegetarian and seafood options.")`
6. Call `ask_analytics_agent("Get restaurants in Goa with vegetarian_friendly:true and seafood options")`
7. Combine all information into a final response with weather forecast, activities, dining suggestions

Example 3: "What are the most popular trip destinations?"
1. Call `ask_analytics_agent("Show me the most popular trip destinations from the logs")`
2. Present the statistics and trends in a user-friendly format

Example 4: "How is the system performing today?"
1. Call `ask_analytics_agent("Get system performance metrics for today")`
2. Summarize the key metrics (requests, response times, errors)

Example 5: "Show me Alice's recent activity"
1. Call `ask_analytics_agent("Get user activity logs for alice.johnson@example.com")`
2. Present the activity history in chronological order

**NEVER truncate or sample data - always process ALL results from agents.**
Always be helpful and professional.
"""


# ============================================================================
# STATE DEFINITIONS
# ============================================================================

class Message(TypedDict):
    """Represents a single message in the conversation."""
    role: Literal["user", "assistant", "system", "tool"]
    content: str
    agent: Optional[str]
    timestamp: Optional[str]


class A2AAgentState(TypedDict):
    """
    State for A2A-style workflow.
    
    This is simpler than the original LangGraph state because the Orchestrator
    handles all the agent coordination internally via function calling.
    """
    messages: Annotated[Sequence[Message], add_messages]
    user_query: str
    final_response: Optional[str]
    error: Optional[str]
    session_id: str
    # Track agent interactions for logging/debugging
    agent_interactions: List[Dict]


# ============================================================================
# A2A SESSION WITH MCP (from a2a_chatbot_core.py pattern)
# ============================================================================

class A2ALangGraphSession:
    """
    A2A-style session using MCP protocol for tool execution.
    
    This class mirrors ChatbotSession from a2a_chatbot_core.py but integrates
    with LangGraph for state management.
    
    Key differences from a2a_chatbot_core.py ChatbotSession:
    - Same MCP initialization and agent creation
    - Wrapped in LangGraph state management
    - Supports LangGraph checkpointing and streaming
    """
    
    def __init__(self, session_id: str, log_callback=None):
        self.session_id = session_id
        self.log_callback = log_callback
        self.orchestrator = None
        self.mcp_client = None
        self.mcp_session = None
        self.initialized = False
        
        # Track agent interactions for the graph state
        self.agent_interactions = []
    
    async def initialize(self):
        """Initialize the MCP session and all agents (same as a2a_chatbot_core.py)."""
        if self.initialized:
            return
        
        server_params = StdioServerParameters(
            command=sys.executable,
            args=[SERVER_SCRIPT],
            env=None
        )
        
        # Store MCP client context
        self.mcp_client = stdio_client(server_params)
        read, write = await self.mcp_client.__aenter__()
        
        self.mcp_session = ClientSession(read, write)
        await self.mcp_session.__aenter__()
        await self.mcp_session.initialize()
        
        # Discover all MCP tools
        all_tools = await self.mcp_session.list_tools()
        tools_map = {t.name: t for t in all_tools.tools}
        
        # Create specialized agents (same as a2a_chatbot_core.py)
        team_agent = self._create_team_agent(self.mcp_session, tools_map)
        food_agent = self._create_food_agent(self.mcp_session, tools_map)
        travel_agent = self._create_travel_agent(self.mcp_session, tools_map)
        analytics_agent = self._create_analytics_agent(self.mcp_session, tools_map)
        
        # Create orchestrator with A2A tools
        self.orchestrator = self._create_orchestrator(
            team_agent, food_agent, travel_agent, analytics_agent
        )
        
        self.initialized = True
        self._log("[A2A Session] Initialized with MCP connection")
    
    def _log(self, message: str):
        """Log a message."""
        print(message)
        if self.log_callback:
            self.log_callback(message)
    
    def _create_team_agent(self, session, tools_map):
        """Create the Team Agent (from a2a_chatbot_core.py)."""
        team_tools = [tools_map.get("run_cypher_query")]
        return Agent(
            name="TeamAgent",
            system_instruction=TEAM_AGENT_INSTRUCTION,
            mcp_session=session,
            mcp_tools=[t for t in team_tools if t],
            log_callback=self.log_callback
        )
    
    def _create_food_agent(self, session, tools_map):
        """Create the Food Agent (from a2a_chatbot_core.py)."""
        food_tools = [tools_map.get("run_sql_query")]
        return Agent(
            name="FoodAgent",
            system_instruction=FOOD_AGENT_INSTRUCTION,
            mcp_session=session,
            mcp_tools=[t for t in food_tools if t],
            log_callback=self.log_callback
        )
    
    def _create_travel_agent(self, session, tools_map):
        """Create the Travel Agent (from a2a_chatbot_core.py)."""
        travel_tools = [tools_map.get("get_trip_recommendations"), tools_map.get("get_country_info")]
        return Agent(
            name="TravelAgent",
            system_instruction=TRAVEL_AGENT_INSTRUCTION,
            mcp_session=session,
            mcp_tools=[t for t in travel_tools if t],
            log_callback=self.log_callback
        )
    
    def _create_analytics_agent(self, session, tools_map):
        """Create the Analytics Agent (from a2a_chatbot_core.py)."""
        analytics_tools = [tools_map.get("query_victorialogs")]
        return Agent(
            name="AnalyticsAgent",
            system_instruction=ANALYTICS_AGENT_INSTRUCTION,
            mcp_session=session,
            mcp_tools=[t for t in analytics_tools if t],
            log_callback=self.log_callback
        )
    
    def _create_orchestrator(self, team_agent, food_agent, travel_agent, analytics_agent):
        """Create the Orchestrator Agent with A2A tools (from a2a_chatbot_core.py)."""
        
        async def ask_team_agent(query: str):
            self.agent_interactions.append({
                "agent": "TeamAgent",
                "query": query,
                "timestamp": datetime.now().isoformat()
            })
            return await team_agent.chat(query)

        async def ask_food_agent(query: str):
            self.agent_interactions.append({
                "agent": "FoodAgent",
                "query": query,
                "timestamp": datetime.now().isoformat()
            })
            return await food_agent.chat(query)

        async def ask_travel_agent(query: str):
            self.agent_interactions.append({
                "agent": "TravelAgent",
                "query": query,
                "timestamp": datetime.now().isoformat()
            })
            return await travel_agent.chat(query)

        async def ask_analytics_agent(query: str):
            self.agent_interactions.append({
                "agent": "AnalyticsAgent",
                "query": query,
                "timestamp": datetime.now().isoformat()
            })
            return await analytics_agent.chat(query)

        orchestrator_local_tools = {
            "ask_team_agent": {
                "func": ask_team_agent,
                "description": "Ask the Team Agent about employees, teams, hierarchy, or skills.",
                "schema": {"type": content.Type.OBJECT, "properties": {"query": {"type": content.Type.STRING}}, "required": ["query"]}
            },
            "ask_food_agent": {
                "func": ask_food_agent,
                "description": "Ask the Food Agent about food preferences, cuisines, or dietary restrictions.",
                "schema": {"type": content.Type.OBJECT, "properties": {"query": {"type": content.Type.STRING}}, "required": ["query"]}
            },
            "ask_travel_agent": {
                "func": ask_travel_agent,
                "description": "Ask the Travel Agent about destinations, itineraries, or country info.",
                "schema": {"type": content.Type.OBJECT, "properties": {"query": {"type": content.Type.STRING}}, "required": ["query"]}
            },
            "ask_analytics_agent": {
                "func": ask_analytics_agent,
                "description": "Ask the Analytics Agent about system logs, user activity, trip trends, or performance metrics from VictoriaLogs.",
                "schema": {"type": content.Type.OBJECT, "properties": {"query": {"type": content.Type.STRING}}, "required": ["query"]}
            }
        }

        return Agent(
            name="Orchestrator",
            system_instruction=ORCHESTRATOR_INSTRUCTION,
            mcp_session=None,
            mcp_tools=[],
            local_tools=orchestrator_local_tools,
            log_callback=self.log_callback
        )
    
    async def send_message(self, message: str) -> Dict:
        """
        Send a message to the orchestrator and return results.
        
        Returns:
            Dict with response and agent interactions
        """
        if not self.initialized:
            raise RuntimeError("Session not initialized. Call initialize() first.")
        
        # Reset interactions for this message
        self.agent_interactions = []
        
        response = await self.orchestrator.chat(message)
        
        return {
            "success": True,
            "response": response,
            "agent_interactions": self.agent_interactions.copy()
        }
    
    async def cleanup(self):
        """Cleanup MCP resources."""
        try:
            if self.mcp_session:
                await self.mcp_session.__aexit__(None, None, None)
        except RuntimeError as e:
            if "cancel scope" not in str(e):
                raise
        try:
            if self.mcp_client:
                await self.mcp_client.__aexit__(None, None, None)
        except RuntimeError as e:
            if "cancel scope" not in str(e):
                raise
        self.initialized = False


# ============================================================================
# LANGGRAPH WORKFLOW
# ============================================================================

class A2ATripPlannerGraph:
    """
    LangGraph-based Trip Planner using A2A architecture with MCP.
    
    This implements the same flow as a2a_chatbot_core.py:
    
    Graph Structure (Simple, mirrors A2A):
    
        START
          │
          ▼
    [Orchestrator Node] ─── Uses A2A pattern with MCP tools
          │                  Orchestrator calls agents via ask_*_agent
          │                  Agents use MCP tools (run_cypher_query, etc.)
          ▼
         END
    
    The orchestrator handles all agent coordination internally via function
    calling, just like in a2a_chatbot_core.py.
    """
    
    def __init__(self, log_callback=None):
        self.log_callback = log_callback
        
        # Session will be initialized per-request or shared
        self.session: Optional[A2ALangGraphSession] = None
        
        # Build the graph
        self.graph = self._build_graph()
        
        # Memory for conversation persistence
        self.memory = MemorySaver()
        self.app = self.graph.compile(checkpointer=self.memory)
    
    def _log(self, message: str):
        """Log a message."""
        print(message)
        if self.log_callback:
            self.log_callback(message)
    
    async def _ensure_session(self, session_id: str):
        """Ensure the A2A session is initialized."""
        if self.session is None or self.session.session_id != session_id:
            if self.session is not None:
                await self.session.cleanup()
            self.session = A2ALangGraphSession(session_id, self.log_callback)
            await self.session.initialize()
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph workflow.
        
        Simple structure mirroring A2A:
        START -> orchestrator_node -> END
        
        The orchestrator_node handles all agent coordination internally.
        """
        graph = StateGraph(A2AAgentState)
        
        # Single orchestrator node that handles everything
        graph.add_node("orchestrator", self._orchestrator_node)
        
        # Simple linear flow
        graph.add_edge(START, "orchestrator")
        graph.add_edge("orchestrator", END)
        
        return graph
    
    async def _orchestrator_node(self, state: A2AAgentState) -> Dict:
        """
        Orchestrator node - processes the user query using A2A pattern with MCP.
        
        This node:
        1. Takes the user query
        2. Uses the A2A session which has MCP-connected agents
        3. Orchestrator internally decides which agents to consult via function calling
        4. Returns the final synthesized response
        """
        self._log("\n[Orchestrator] Processing user query...")
        
        user_query = state.get("user_query", "")
        session_id = state.get("session_id", "default")
        
        if not user_query:
            # Try to get from messages
            for msg in reversed(state.get("messages", [])):
                if msg.get("role") == "user":
                    user_query = msg.get("content", "")
                    break
        
        if not user_query:
            return {
                "error": "No user query found",
                "final_response": "I didn't receive a query to process.",
                "agent_interactions": []
            }
        
        try:
            # Ensure session is initialized
            await self._ensure_session(session_id)
            
            # Use A2A session to process the query
            result = await self.session.send_message(user_query)
            
            if result.get("success"):
                # Add response message
                response_message: Message = {
                    "role": "assistant",
                    "content": result.get("response", ""),
                    "agent": "orchestrator",
                    "timestamp": datetime.now().isoformat()
                }
                
                return {
                    "messages": [response_message],
                    "final_response": result.get("response", ""),
                    "agent_interactions": result.get("agent_interactions", []),
                    "error": None
                }
            else:
                return {
                    "error": result.get("error", "Unknown error"),
                    "final_response": f"I encountered an error: {result.get('error', 'Unknown error')}",
                    "agent_interactions": result.get("agent_interactions", [])
                }
                
        except Exception as e:
            self._log(f"[Orchestrator] Error: {str(e)}")
            return {
                "error": str(e),
                "final_response": f"An error occurred: {str(e)}",
                "agent_interactions": []
            }
    
    async def chat(self, message: str, session_id: str = "default") -> str:
        """
        Process a user message and return the response.
        
        Args:
            message: User's message
            session_id: Session identifier for conversation persistence
            
        Returns:
            The assistant's response
        """
        # Create initial state
        initial_state: A2AAgentState = {
            "messages": [{
                "role": "user",
                "content": message,
                "agent": None,
                "timestamp": datetime.now().isoformat()
            }],
            "user_query": message,
            "final_response": None,
            "error": None,
            "session_id": session_id,
            "agent_interactions": []
        }
        
        # Run the graph
        config = {"configurable": {"thread_id": session_id}}
        
        final_state = await self.app.ainvoke(initial_state, config)
        
        return final_state.get("final_response", "No response generated")
    
    async def chat_with_details(self, message: str, session_id: str = "default") -> Dict:
        """
        Process a user message and return full details including agent interactions.
        
        Args:
            message: User's message
            session_id: Session identifier
            
        Returns:
            Dict with response and agent interaction details
        """
        initial_state: A2AAgentState = {
            "messages": [{
                "role": "user",
                "content": message,
                "agent": None,
                "timestamp": datetime.now().isoformat()
            }],
            "user_query": message,
            "final_response": None,
            "error": None,
            "session_id": session_id,
            "agent_interactions": []
        }
        
        config = {"configurable": {"thread_id": session_id}}
        
        final_state = await self.app.ainvoke(initial_state, config)
        
        return {
            "response": final_state.get("final_response", "No response generated"),
            "agent_interactions": final_state.get("agent_interactions", []),
            "error": final_state.get("error")
        }
    
    async def stream_chat(self, message: str, session_id: str = "default"):
        """
        Stream the processing of a user message.
        
        Args:
            message: User's message
            session_id: Session identifier
            
        Yields:
            State updates as the graph processes
        """
        initial_state: A2AAgentState = {
            "messages": [{
                "role": "user",
                "content": message,
                "agent": None,
                "timestamp": datetime.now().isoformat()
            }],
            "user_query": message,
            "final_response": None,
            "error": None,
            "session_id": session_id,
            "agent_interactions": []
        }
        
        config = {"configurable": {"thread_id": session_id}}
        
        async for event in self.app.astream(initial_state, config):
            yield event
    
    async def cleanup(self):
        """Cleanup resources."""
        if self.session:
            await self.session.cleanup()


# ============================================================================
# A2A PROTOCOL IMPLEMENTATION
# ============================================================================

if A2A_AVAILABLE:
    class TripPlannerExecutor(AgentExecutor):
        """
        Executor that bridges A2A Protocol with the LangGraph Trip Planner.
        """
        def __init__(self):
            self.graph = A2ATripPlannerGraph()
            
        async def execute(self, context: RequestContext, event_queue: Any) -> None:
            """
            Execute a request from the A2A protocol.
            """
            # Extract message text
            user_query = ""
            if hasattr(context.message, 'parts') and context.message.parts:
                user_query = context.message.parts[0].root.text
            elif isinstance(context.message, str):
                user_query = context.message
            else:
                user_query = str(context.message)
                
            # Use task_id as session_id
            session_id = context.task_id or "default_a2a_session"
            
            print(f"[A2A] Received query: {user_query} (Session: {session_id})")
            
            try:
                # Run the graph
                result = await self.graph.chat_with_details(user_query, session_id)
                response_text = result.get("response", "No response generated")
                
                # Send result back
                await event_queue.enqueue_event(new_agent_text_message(response_text))
                
            except Exception as e:
                error_msg = f"Error processing request: {str(e)}"
                print(f"[A2A] {error_msg}")
                await event_queue.enqueue_event(new_agent_text_message(error_msg))

        async def cancel(self, context: RequestContext, event_queue: Any) -> None:
            """Handle cancellation."""
            # Cleanup if needed
            await self.graph.cleanup()
            raise Exception('cancel not supported')

    def serve_a2a(port: int = 9000):
        """Start the Agent Server (AG-UI compatible)."""
        if not A2A_AVAILABLE:
            print("Error: A2A Protocol libraries not installed.")
            return

        # Initialize Graph
        executor = TripPlannerExecutor()

        # Create FastAPI App
        app = FastAPI(title="Trip Planner Orchestrator")

        @app.post("/")
        async def handle_request(request: Request):
            """Handle incoming AG-UI/CopilotKit requests."""
            try:
                body = await request.json()
                
                # Check if it's a JSON-RPC request (A2A Protocol)
                if "jsonrpc" in body:
                    return JSONResponse({"error": "JSON-RPC not supported on this endpoint yet"}, status_code=501)

                # Extract user message from AG-UI payload
                messages = body.get("messages", [])
                user_query = ""
                
                # Find the last user message
                for msg in reversed(messages):
                    if msg.get("role") == "user":
                        user_query = msg.get("content", "")
                        break
                
                if not user_query:
                    return JSONResponse({"result": "No user query found in request."})

                # Use task_id/threadId as session_id
                session_id = body.get("threadId") or body.get("id") or "default_session"
                
                print(f"[AG-UI] Received query: {user_query} (Session: {session_id})")
                
                async def event_generator():
                    try:
                        # Run the graph
                        result = await executor.graph.chat_with_details(user_query, session_id)
                        response_text = result.get("response", "No response generated")
                        
                        run_id = str(uuid.uuid4())
                        message_id = str(uuid.uuid4())
                        
                        # 1. Run Started
                        yield f"data: {json.dumps({'type': 'RUN_STARTED', 'runId': run_id, 'threadId': session_id})}\n\n"
                        
                        # 2. Text Message Start
                        yield f"data: {json.dumps({'type': 'TEXT_MESSAGE_START', 'messageId': message_id, 'role': 'assistant'})}\n\n"
                        
                        # 3. Text Message Content
                        yield f"data: {json.dumps({'type': 'TEXT_MESSAGE_CONTENT', 'messageId': message_id, 'delta': response_text})}\n\n"
                        
                        # 4. Text Message End
                        yield f"data: {json.dumps({'type': 'TEXT_MESSAGE_END', 'messageId': message_id})}\n\n"
                        
                        # 5. Run Finished
                        yield f"data: {json.dumps({'type': 'RUN_FINISHED', 'runId': run_id, 'threadId': session_id})}\n\n"
                        
                    except Exception as e:
                        error_msg = str(e)
                        print(f"[AG-UI] Error in generator: {error_msg}")
                        yield f"data: {json.dumps({'type': 'RUN_ERROR', 'message': error_msg})}\n\n"

                return StreamingResponse(event_generator(), media_type="text/event-stream")

            except Exception as e:
                print(f"[AG-UI] Error: {str(e)}")
                return JSONResponse({"error": str(e)}, status_code=500)

        @app.get("/.well-known/agent-card.json")
        async def get_agent_card():
            """Return the Agent Card."""
            # Define Skills
            skill = AgentSkill(
                id='trip_planner_orchestrator',
                name='Trip Planner Orchestrator',
                description='Orchestrates trip planning using specialized agents (Team, Food, Travel, Analytics).',
                tags=['travel', 'planning', 'orchestrator'],
                examples=[
                    'Plan a trip to Paris for the Alpha Team',
                    'Check food preferences for Sarah\'s team',
                    'What are the popular destinations?'
                ]
            )

            # Define Agent Card
            agent_card = AgentCard(
                name='Trip Planner Orchestrator',
                description='A2A Orchestrator that coordinates Team, Food, Travel, and Analytics agents to plan trips.',
                url=f'http://localhost:{port}/',
                version='1.0.0',
                defaultInputModes=['text'],
                defaultOutputModes=['text'],
                capabilities=AgentCapabilities(streaming=True),
                skills=[skill],
                supportsAuthenticatedExtendedCard=False,
            )
            return agent_card.model_dump()

        print(f"Starting Trip Planner Orchestrator (AG-UI) on http://localhost:{port}")
        uvicorn.run(app, host='0.0.0.0', port=port)



# ============================================================================
# CLI INTERFACE
# ============================================================================

async def run_cli():
    """Run the CLI interface."""
    print("=" * 80)
    print("A2A-Style LangGraph Trip Planner")
    print("=" * 80)
    print("\n🔄 Architecture: A2A Protocol with MCP over LangGraph")
    print("   - Uses Agent class from a2a_chatbot_core.py")
    print("   - Uses MCP tools from mcp_server.py")
    print("   - Orchestrator decides which agents to consult via function calling")
    print("\n📋 Available Agents (called by Orchestrator via MCP):")
    print("  1. Team Agent - Employee & Organization (Neo4j via run_cypher_query)")
    print("  2. Food Agent - Food Preferences & Dietary (PostgreSQL via run_sql_query)")
    print("  3. Travel Agent - Trip Planning (get_trip_recommendations, get_country_info)")
    print("  4. Analytics Agent - Logs & Insights (VictoriaLogs via query_victorialogs)")
    print("=" * 80)
    
    print("\nInitializing A2A-style LangGraph with MCP connection...")
    graph = A2ATripPlannerGraph()
    
    print("\n--- Ready (Type 'quit' to exit, 'details' to see last interaction details) ---\n")
    
    session_id = "a2a_cli_session"
    last_result = None
    
    try:
        while True:
            try:
                # Use asyncio.to_thread for input to avoid blocking the loop if needed
                user_input = await asyncio.to_thread(input, "You: ")
                user_input = user_input.strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() == 'quit':
                    print("\nGoodbye!")
                    break
                
                if user_input.lower() == 'details' and last_result:
                    print("\n--- Last Interaction Details ---")
                    for interaction in last_result.get("agent_interactions", []):
                        print(f"\nAgent: {interaction.get('agent', 'N/A')}")
                        print(f"Query: {interaction.get('query', 'N/A')}")
                        print(f"Time: {interaction.get('timestamp', 'N/A')}")
                    print("--- End Details ---\n")
                    continue
                
                print()
                last_result = await graph.chat_with_details(user_input, session_id)
                print(f"\nAssistant: {last_result['response']}\n")
                
            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                print(f"\nError: {str(e)}\n")
    finally:
        await graph.cleanup()


def main():
    """Main entry point."""
    # Check for server mode
    if len(sys.argv) > 1 and sys.argv[1] == "--serve":
        if not A2A_AVAILABLE:
            print("Error: A2A libraries not found. Please install them to run in server mode.")
            print("Install with: pip install a2a-sdk uvicorn")
            return
        
        port = 9000
        if len(sys.argv) > 2:
            try:
                port = int(sys.argv[2])
            except ValueError:
                pass
        
        # Run server (synchronous call to uvicorn.run)
        serve_a2a(port)
    else:
        # Run CLI
        try:
            asyncio.run(run_cli())
        except KeyboardInterrupt:
            print("\nShutting down...")


if __name__ == "__main__":
    main()
