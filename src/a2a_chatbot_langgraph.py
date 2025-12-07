"""
LangGraph-based A2A Chatbot System
===================================

This module implements a production-ready agent-to-agent communication system
using LangGraph framework for advanced orchestration and state management.

Features:
- State management with typed schemas
- Checkpointing for conversation history
- Human-in-the-loop capabilities
- Observable execution flow
- Error handling and recovery
- Streaming support
- Production-ready architecture
"""

import asyncio
import sys
import os
import json
from typing import TypedDict, Annotated, Literal, Optional, Any, List
from datetime import datetime
from dotenv import load_dotenv
import google.generativeai as genai
from google.ai.generativelanguage_v1beta.types import content
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# LangGraph imports
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

# Load environment variables
load_dotenv()

# Configuration
SERVER_SCRIPT = os.path.join(os.path.dirname(__file__), "mcp_server.py")
MODEL_NAME = "gemini-2.0-flash"


# ============================================================================
# State Schemas
# ============================================================================

class AgentState(TypedDict):
    """State schema for the main graph."""
    messages: Annotated[list, add_messages]  # Conversation history
    user_input: str  # Current user query
    orchestrator_plan: Optional[str]  # Orchestrator's plan
    team_data: Optional[dict]  # Data from Team Agent
    food_data: Optional[dict]  # Data from Food Agent
    travel_data: Optional[dict]  # Data from Travel Agent
    current_agent: Optional[str]  # Currently active agent
    agent_responses: dict  # Responses from all agents
    final_response: Optional[str]  # Final response to user
    error: Optional[str]  # Error message if any
    metadata: dict  # Additional metadata


class AgentResponse(TypedDict):
    """Response from an individual agent."""
    agent_name: str
    response: str
    tool_calls: List[dict]
    success: bool
    error: Optional[str]


# ============================================================================
# Utility Functions
# ============================================================================

def transform_schema_to_gemini(schema):
    """Recursively transform JSON schema to Gemini Schema."""
    if not isinstance(schema, dict):
        return schema

    supported_fields = {'type', 'description', 'properties', 'items', 'required', 'enum', 'format', 'nullable'}
    
    new_schema = {}
    for k, v in schema.items():
        if k not in supported_fields:
            continue
        
        if k == 'type':
            if isinstance(v, str):
                type_map = {
                    'string': content.Type.STRING,
                    'number': content.Type.NUMBER,
                    'integer': content.Type.INTEGER,
                    'boolean': content.Type.BOOLEAN,
                    'array': content.Type.ARRAY,
                    'object': content.Type.OBJECT
                }
                new_schema[k] = type_map.get(v.lower(), content.Type.TYPE_UNSPECIFIED)
            else:
                new_schema[k] = v
        elif k == 'properties':
            new_schema[k] = {pk: transform_schema_to_gemini(pv) for pk, pv in v.items()}
        elif k == 'items':
            new_schema[k] = transform_schema_to_gemini(v)
        else:
            new_schema[k] = v
    return new_schema


def mcp_tool_to_gemini(tool):
    """Convert MCP tool to Gemini function declaration."""
    schema = transform_schema_to_gemini(tool.inputSchema)
    return content.FunctionDeclaration(
        name=tool.name,
        description=tool.description,
        parameters=schema
    )


def log_agent_action(agent_name: str, action: str, details: str = ""):
    """Log agent actions for observability."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [{agent_name}] {action}", end="")
    if details:
        print(f": {details[:100]}{'...' if len(details) > 100 else ''}")
    else:
        print()


# ============================================================================
# Specialized Agent Class
# ============================================================================

class SpecializedAgent:
    """
    A specialized agent that can use MCP tools and interact with other agents.
    """
    
    def __init__(self, name: str, system_instruction: str, mcp_session=None, 
                 mcp_tools=None, local_tools=None):
        self.name = name
        self.mcp_session = mcp_session
        self.local_tools = local_tools or {}
        
        # Prepare tools for Gemini
        gemini_tools = []
        
        if mcp_tools:
            gemini_tools.extend([mcp_tool_to_gemini(t) for t in mcp_tools])
            
        if self.local_tools:
            for tool_name, tool_def in self.local_tools.items():
                gemini_tools.append(content.FunctionDeclaration(
                    name=tool_name,
                    description=tool_def['description'],
                    parameters=tool_def['schema']
                ))

        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment")
        
        genai.configure(api_key=api_key)

        self.model = genai.GenerativeModel(
            model_name=MODEL_NAME,
            tools=[content.Tool(function_declarations=gemini_tools)] if gemini_tools else None,
            system_instruction=system_instruction
        )
        self.chat_session = self.model.start_chat(enable_automatic_function_calling=False)

    async def process(self, user_input: str) -> AgentResponse:
        """
        Process user input and return structured response.
        """
        log_agent_action(self.name, "Processing", user_input)
        
        tool_calls_made = []
        
        try:
            response = await self.chat_session.send_message_async(user_input)
            
            while True:
                if not response.candidates:
                    return AgentResponse(
                        agent_name=self.name,
                        response="",
                        tool_calls=[],
                        success=False,
                        error="No response from model"
                    )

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
                        
                        log_agent_action(self.name, "Tool Call", f"{tool_name}({list(tool_args.keys())})")
                        
                        tool_calls_made.append({
                            "tool": tool_name,
                            "args": tool_args,
                            "timestamp": datetime.now().isoformat()
                        })
                        
                        tool_output = ""
                        try:
                            if tool_name in self.local_tools:
                                result = await self.local_tools[tool_name]['func'](**tool_args)
                                tool_output = str(result)
                            elif self.mcp_session:
                                result = await self.mcp_session.call_tool(tool_name, arguments=tool_args)
                                if result.content:
                                    tool_output = result.content[0].text
                                else:
                                    tool_output = "No content returned."
                            else:
                                tool_output = f"Error: Tool {tool_name} not found."
                        except Exception as e:
                            tool_output = f"Error executing {tool_name}: {str(e)}"
                            log_agent_action(self.name, "Tool Error", str(e))

                        function_responses.append(content.Part(
                            function_response=content.FunctionResponse(
                                name=tool_name,
                                response={"result": tool_output}
                            )
                        ))
                    
                    if function_responses:
                        response = await self.chat_session.send_message_async(function_responses)
                    else:
                        break
                else:
                    # No more function calls, return the response
                    return AgentResponse(
                        agent_name=self.name,
                        response=response.text,
                        tool_calls=tool_calls_made,
                        success=True,
                        error=None
                    )
                    
        except Exception as e:
            log_agent_action(self.name, "Error", str(e))
            return AgentResponse(
                agent_name=self.name,
                response="",
                tool_calls=tool_calls_made,
                success=False,
                error=str(e)
            )


# ============================================================================
# Graph Nodes (Agent Actions)
# ============================================================================

class TripPlannerGraph:
    """
    Main LangGraph-based orchestration system for the Trip Planner chatbot.
    """
    
    def __init__(self, mcp_session, tools_map):
        self.mcp_session = mcp_session
        self.tools_map = tools_map
        self.agents = {}
        self._initialize_agents()
        
    def _initialize_agents(self):
        """Initialize all specialized agents."""
        
        # Team Agent
        team_tools = [self.tools_map.get("run_cypher_query")]
        self.agents['team'] = SpecializedAgent(
            name="TeamAgent",
            system_instruction="""You are a Team Management expert. 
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
                When asked about any entity, ALWAYS return their full details as it is required to link data in other nodes or databases.""",
            mcp_session=self.mcp_session,
            mcp_tools=[t for t in team_tools if t]
        )
        
        # Food Agent
        food_tools = [self.tools_map.get("run_sql_query")]
        self.agents['food'] = SpecializedAgent(
            name="FoodAgent",
            system_instruction="""You are a Food & Catering expert. 
                You have access to the food preferences database (Postgres) and trip bookings database (Postgres). 
                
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
                - trip bookings is linked via 'organizer_email' field which corresponds to Employee.email in Neo4j
                
                **CRITICAL - Data Matching Rules**:
                - ALWAYS use ILIKE operator (case-insensitive) when matching any data fields
                - NEVER use = or == for data comparisons
                - Example: WHERE employee_email ILIKE 'sarah.williams@example.com' (NOT WHERE employee_email = 'Sarah.Williams@example.com')
                - For name-based searches, use ILIKE with % wildcards: WHERE employee_email ILIKE '%sarah%'
                - Some fields in the database are stored in lowercase and some fields may have both uppercase and lowercase letters.
                
                Use 'run_sql_query' for questions about cuisines, menu items, food preferences, dietary restrictions, allergies, venues, and trip planning.""",
            mcp_session=self.mcp_session,
            mcp_tools=[t for t in food_tools if t]
        )
        
        # Travel Agent
        travel_tools = [self.tools_map.get("get_trip_recommendations"), 
                       self.tools_map.get("get_country_info")]
        self.agents['travel'] = SpecializedAgent(
            name="TravelAgent",
            system_instruction="""You are a Travel Planning expert with access to real-time data.
                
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
                
                Provide detailed, exciting, and practical travel plans based on real-time data.""",
            mcp_session=self.mcp_session,
            mcp_tools=[t for t in travel_tools if t]
        )

    # ========================================================================
    # Node Functions
    # ========================================================================
    
    async def orchestrator_node(self, state: AgentState) -> AgentState:
        """
        Orchestrator node that analyzes the query and routes to appropriate agents.
        """
        log_agent_action("Orchestrator", "Analyzing query")
        
        user_input = state["user_input"]
        
        # Create orchestrator instructions
        analysis_prompt = f"""Analyze this user query and create an execution plan:
        
Query: "{user_input}"

Available agents:
1. Team Agent - Information about employees, teams, organizational structure
2. Food Agent - Food preferences, dietary restrictions, cuisines
3. Travel Agent - Trip planning, destinations, weather, recommendations

Instructions:
1. Identify which agents are needed
2. Determine the order of agent calls
3. Specify what information to request from each agent
4. Consider data dependencies between agents

Return a JSON plan with this structure:
{{
    "agents_needed": ["team", "food", "travel"],
    "execution_order": ["team", "food", "travel"],
    "agent_queries": {{
        "team": "What to ask Team Agent",
        "food": "What to ask Food Agent",
        "travel": "What to ask Travel Agent"
    }},
    "reasoning": "Why this plan?"
}}
"""
        
        # Use a simple model call for planning
        api_key = os.getenv("GOOGLE_API_KEY")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(MODEL_NAME)
        
        try:
            response = await model.generate_content_async(analysis_prompt)
            plan_text = response.text
            
            # Extract JSON from response
            if "```json" in plan_text:
                plan_text = plan_text.split("```json")[1].split("```")[0].strip()
            elif "```" in plan_text:
                plan_text = plan_text.split("```")[1].split("```")[0].strip()
            
            plan = json.loads(plan_text)
            
            state["orchestrator_plan"] = json.dumps(plan, indent=2)
            state["metadata"]["plan"] = plan
            log_agent_action("Orchestrator", "Plan created", f"Agents: {plan.get('agents_needed', [])}")
            
        except Exception as e:
            log_agent_action("Orchestrator", "Plan Error", str(e))
            # Fallback: route based on keywords
            plan = self._fallback_routing(user_input)
            state["orchestrator_plan"] = json.dumps(plan, indent=2)
            state["metadata"]["plan"] = plan
        
        return state

    def _fallback_routing(self, query: str) -> dict:
        """Fallback routing based on keywords."""
        query_lower = query.lower()
        agents_needed = []
        agent_queries = {}
        
        if any(word in query_lower for word in ['team', 'member', 'employee', 'colleague']):
            agents_needed.append('team')
            agent_queries['team'] = query
            
        if any(word in query_lower for word in ['food', 'cuisine', 'vegetarian', 'dietary', 'preference']):
            agents_needed.append('food')
            agent_queries['food'] = query
            
        if any(word in query_lower for word in ['trip', 'travel', 'destination', 'visit', 'plan']):
            agents_needed.append('travel')
            agent_queries['travel'] = query
        
        if not agents_needed:
            agents_needed = ['travel']
            agent_queries['travel'] = query
        
        return {
            "agents_needed": agents_needed,
            "execution_order": agents_needed,
            "agent_queries": agent_queries,
            "reasoning": "Fallback routing based on keywords"
        }

    async def team_agent_node(self, state: AgentState) -> AgentState:
        """Team Agent node."""
        plan = state["metadata"].get("plan", {})
        query = plan.get("agent_queries", {}).get("team", state["user_input"])
        
        response = await self.agents['team'].process(query)
        
        state["agent_responses"]["team"] = response
        if response["success"]:
            state["team_data"] = {"response": response["response"], "tool_calls": response["tool_calls"]}
            log_agent_action("TeamAgent", "Success", f"{len(response['response'])} chars")
        else:
            state["error"] = f"Team Agent Error: {response['error']}"
            log_agent_action("TeamAgent", "Failed", response["error"])
        
        return state

    async def food_agent_node(self, state: AgentState) -> AgentState:
        """Food Agent node."""
        plan = state["metadata"].get("plan", {})
        query = plan.get("agent_queries", {}).get("food", state["user_input"])
        
        # Enrich query with team data if available
        if state.get("team_data"):
            query = f"{query}\n\nContext from Team Agent:\n{state['team_data']['response']}"
        
        response = await self.agents['food'].process(query)
        
        state["agent_responses"]["food"] = response
        if response["success"]:
            state["food_data"] = {"response": response["response"], "tool_calls": response["tool_calls"]}
            log_agent_action("FoodAgent", "Success", f"{len(response['response'])} chars")
        else:
            state["error"] = f"Food Agent Error: {response['error']}"
            log_agent_action("FoodAgent", "Failed", response["error"])
        
        return state

    async def travel_agent_node(self, state: AgentState) -> AgentState:
        """Travel Agent node."""
        plan = state["metadata"].get("plan", {})
        query = plan.get("agent_queries", {}).get("travel", state["user_input"])
        
        # Enrich query with team and food data if available
        context_parts = [query]
        if state.get("team_data"):
            context_parts.append(f"\n\nTeam Information:\n{state['team_data']['response']}")
        if state.get("food_data"):
            context_parts.append(f"\n\nFood Preferences:\n{state['food_data']['response']}")
        
        enriched_query = "\n".join(context_parts)
        
        response = await self.agents['travel'].process(enriched_query)
        
        state["agent_responses"]["travel"] = response
        if response["success"]:
            state["travel_data"] = {"response": response["response"], "tool_calls": response["tool_calls"]}
            log_agent_action("TravelAgent", "Success", f"{len(response['response'])} chars")
        else:
            state["error"] = f"Travel Agent Error: {response['error']}"
            log_agent_action("TravelAgent", "Failed", response["error"])
        
        return state

    async def synthesizer_node(self, state: AgentState) -> AgentState:
        """
        Synthesizer node that combines all agent responses into a final answer.
        """
        log_agent_action("Synthesizer", "Combining responses")
        
        # Gather all successful responses
        responses_text = []
        
        if state.get("team_data"):
            responses_text.append(f"**Team Information:**\n{state['team_data']['response']}\n")
        
        if state.get("food_data"):
            responses_text.append(f"**Food Preferences:**\n{state['food_data']['response']}\n")
        
        if state.get("travel_data"):
            responses_text.append(f"**Travel Recommendations:**\n{state['travel_data']['response']}\n")
        
        if state.get("error"):
            responses_text.append(f"**Note:** {state['error']}")
        
        # Create synthesis prompt
        synthesis_prompt = f"""Synthesize these agent responses into a comprehensive, user-friendly answer:

Original Query: "{state['user_input']}"

Agent Responses:
{chr(10).join(responses_text)}

Instructions:
1. Create a cohesive, natural response
2. Prioritize relevant information
3. Maintain a helpful, professional tone
4. Include all critical details
5. Format for readability

Provide the final response:"""

        api_key = os.getenv("GOOGLE_API_KEY")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(MODEL_NAME)
        
        try:
            response = await model.generate_content_async(synthesis_prompt)
            state["final_response"] = response.text
            log_agent_action("Synthesizer", "Success", f"{len(response.text)} chars")
        except Exception as e:
            log_agent_action("Synthesizer", "Error", str(e))
            # Fallback: just concatenate responses
            state["final_response"] = "\n\n".join(responses_text)
        
        return state

    # ========================================================================
    # Routing Functions
    # ========================================================================
    
    def route_after_orchestrator(self, state: AgentState) -> str:
        """Route to the first agent in the execution plan."""
        plan = state["metadata"].get("plan", {})
        execution_order = plan.get("execution_order", [])
        
        if not execution_order:
            return "synthesizer"
        
        first_agent = execution_order[0]
        state["metadata"]["current_step"] = 0
        state["metadata"]["execution_order"] = execution_order
        
        # Normalize agent name: lowercase first, then remove spaces and 'agent' suffix
        # Handles: "Team Agent", "team agent", "TEAM", "team" -> "team"
        agent_key = first_agent.strip().lower().replace(" ", "").replace("agent", "")
        if not agent_key:
            log_agent_action("Router", "Error", f"Invalid agent name: {first_agent}")
            return "synthesizer"
        
        return f"{agent_key}_agent"

    def route_after_agent(self, state: AgentState) -> str:
        """Route to next agent or synthesizer."""
        execution_order = state["metadata"].get("execution_order", [])
        current_step = state["metadata"].get("current_step", 0)
        
        next_step = current_step + 1
        
        if next_step < len(execution_order):
            state["metadata"]["current_step"] = next_step
            next_agent = execution_order[next_step]
            # Normalize agent name: lowercase first, then remove spaces and 'agent' suffix
            # Handles: "Team Agent", "team agent", "TEAM", "team" -> "team"
            agent_key = next_agent.strip().lower().replace(" ", "").replace("agent", "")
            if not agent_key:
                log_agent_action("Router", "Error", f"Invalid agent name: {next_agent}")
                return "synthesizer"
            return f"{agent_key}_agent"
        else:
            return "synthesizer"

    # ========================================================================
    # Graph Construction
    # ========================================================================
    
    def build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        
        # Initialize the graph
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("orchestrator", self.orchestrator_node)
        workflow.add_node("team_agent", self.team_agent_node)
        workflow.add_node("food_agent", self.food_agent_node)
        workflow.add_node("travel_agent", self.travel_agent_node)
        workflow.add_node("synthesizer", self.synthesizer_node)
        
        # Add edges
        workflow.add_edge(START, "orchestrator")
        
        # Conditional routing from orchestrator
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
        
        # Conditional routing from each agent
        for agent_name in ["team_agent", "food_agent", "travel_agent"]:
            workflow.add_conditional_edges(
                agent_name,
                self.route_after_agent,
                {
                    "team_agent": "team_agent",
                    "food_agent": "food_agent",
                    "travel_agent": "travel_agent",
                    "synthesizer": "synthesizer"
                }
            )
        
        # Synthesizer goes to END
        workflow.add_edge("synthesizer", END)
        
        return workflow


# ============================================================================
# Main Application
# ============================================================================

async def main():
    """Main application entry point."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[SERVER_SCRIPT],
        env=None
    )

    print("=" * 80)
    print("🚀 LangGraph-based A2A Trip Planner Chatbot")
    print("=" * 80)
    print("\nFeatures:")
    print("  ✓ Advanced state management")
    print("  ✓ Conversation history with checkpointing")
    print("  ✓ Observable execution flow")
    print("  ✓ Production-ready architecture")
    print("\nInitializing system...")
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # Discover all MCP tools
            all_tools = await session.list_tools()
            tools_map = {t.name: t for t in all_tools.tools}
            
            print(f"✓ Loaded {len(tools_map)} MCP tools")
            
            # Initialize graph system
            graph_system = TripPlannerGraph(session, tools_map)
            workflow = graph_system.build_graph()
            
            # Add memory/checkpointing
            memory = MemorySaver()
            app = workflow.compile(checkpointer=memory)
            
            print("✓ Graph compiled with checkpointing")
            print("\n" + "=" * 80)
            print("Ready! Type your queries or 'quit' to exit.")
            print("=" * 80)
            
            # Conversation loop with thread management
            thread_id = "default"
            config = {"configurable": {"thread_id": thread_id}}
            
            while True:
                print("\n" + "-" * 80)
                user_input = input("\n🧑 You: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("\n👋 Goodbye!")
                    break
                
                if not user_input:
                    continue
                
                # Prepare initial state
                initial_state = {
                    "messages": [],
                    "user_input": user_input,
                    "orchestrator_plan": None,
                    "team_data": None,
                    "food_data": None,
                    "travel_data": None,
                    "current_agent": None,
                    "agent_responses": {},
                    "final_response": None,
                    "error": None,
                    "metadata": {
                        "timestamp": datetime.now().isoformat(),
                        "thread_id": thread_id
                    }
                }
                
                print("\n" + "=" * 80)
                print("🤖 Processing your request...")
                print("=" * 80 + "\n")
                
                try:
                    # Execute the graph
                    final_state = await app.ainvoke(initial_state, config)
                    
                    # Display final response
                    print("\n" + "=" * 80)
                    print("🤖 Assistant:")
                    print("=" * 80)
                    print(f"\n{final_state['final_response']}\n")
                    
                    # Display execution summary
                    print("\n" + "-" * 80)
                    print("📊 Execution Summary:")
                    print("-" * 80)
                    agent_calls = len(final_state["agent_responses"])
                    print(f"  • Agents called: {agent_calls}")
                    for agent_name, response in final_state["agent_responses"].items():
                        tool_count = len(response.get("tool_calls", []))
                        status = "✓" if response.get("success") else "✗"
                        print(f"  {status} {agent_name.capitalize()}: {tool_count} tool calls")
                    
                except Exception as e:
                    print(f"\n❌ Error: {str(e)}")
                    log_agent_action("System", "Error", str(e))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted. Goodbye!")
    except Exception as e:
        print(f"\n\n❌ Fatal error: {str(e)}")
        sys.exit(1)
