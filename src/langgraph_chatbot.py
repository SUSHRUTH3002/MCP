"""
LangGraph-based Trip Planner Chatbot
Converted from MCP/A2A protocol to LangGraph framework for better
state management, conditional routing, and enhanced agent orchestration.

Features:
- State-based conversation flow with TypedDict
- Conditional routing between specialized agents
- Tool integration with Gemini LLM
- Parallel agent execution where applicable
- Human-in-the-loop support
- Streaming capabilities
"""

import asyncio
import os
import sys
import json
from typing import Dict, List, Optional, Any, Annotated, Literal, TypedDict, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from dotenv import load_dotenv

import google.generativeai as genai
from google.ai.generativelanguage_v1beta.types import content
import httpx

from langgraph.graph import StateGraph, END, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

from db_utils import get_postgres_connection, get_neo4j_driver
import psycopg2.extras

# Load environment variables
load_dotenv()

# Configuration
MODEL_NAME = "gemini-2.0-flash"


# ============================================================================
# STATE DEFINITIONS
# ============================================================================

class AgentType(str, Enum):
    """Types of specialized agents in the system."""
    ORCHESTRATOR = "orchestrator"
    TEAM = "team"
    FOOD = "food"
    TRAVEL = "travel"
    ANALYTICS = "analytics"


class Message(TypedDict):
    """Represents a single message in the conversation."""
    role: Literal["user", "assistant", "system", "tool"]
    content: str
    agent: Optional[str]
    timestamp: Optional[str]
    tool_calls: Optional[List[Dict]]
    tool_results: Optional[List[Dict]]


class AgentState(TypedDict):
    """
    Main state object that flows through the LangGraph.
    
    Attributes:
        messages: Conversation history with annotations for message accumulation
        current_agent: The agent currently processing the request
        pending_tasks: Tasks that need to be completed
        completed_tasks: Tasks that have been completed
        context: Shared context data between agents
        team_data: Data about team members from Team Agent
        food_data: Food preferences from Food Agent  
        travel_data: Travel recommendations from Travel Agent
        analytics_data: Analytics insights from Analytics Agent
        final_response: The synthesized final response
        error: Any error that occurred during processing
        requires_human_input: Flag for human-in-the-loop
        session_id: Unique session identifier
    """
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


# ============================================================================
# TOOL DEFINITIONS
# ============================================================================

class MCPTools:
    """
    MCP-equivalent tools for LangGraph.
    These are the same database and API tools from mcp_server.py
    adapted for LangGraph's tool pattern.
    """
    
    @staticmethod
    def run_cypher_query(query: str) -> str:
        """
        Execute a Cypher query against Neo4j database.
        
        Args:
            query: Cypher query string
            
        Returns:
            JSON string with query results
        """
        driver = get_neo4j_driver()
        try:
            with driver.session() as session:
                result = session.run(query)
                records = [dict(record) for record in result]
                return json.dumps(records, default=str)
        except Exception as e:
            return json.dumps([{"error": f"Error executing Cypher: {str(e)}"}])
        finally:
            driver.close()
    
    @staticmethod
    def run_sql_query(query: str) -> str:
        """
        Execute a SQL query against Postgres database.
        
        Args:
            query: SQL query string
            
        Returns:
            JSON string with query results
        """
        conn = get_postgres_connection()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(query)
                if cur.description:
                    results = [dict(row) for row in cur.fetchall()]
                    return json.dumps(results, default=str)
                else:
                    conn.commit()
                    return json.dumps([{"status": "success"}])
        except Exception as e:
            return json.dumps([{"error": f"Error executing SQL: {str(e)}"}])
        finally:
            conn.close()
    
    @staticmethod
    def get_trip_recommendations(
        location: str,
        start_date: str = None,
        end_date: str = None,
        num_people: int = 1,
        preferences: str = None,
        budget_per_person: float = None
    ) -> str:
        """
        Get comprehensive travel recommendations with real-time weather data.
        
        Args:
            location: City name (e.g., "Paris", "Mumbai")
            start_date: Trip start date in YYYY-MM-DD format
            end_date: Trip end date in YYYY-MM-DD format
            num_people: Number of travelers
            preferences: Comma-separated preferences
            budget_per_person: Budget per person
            
        Returns:
            JSON string with trip recommendations
        """
        if not preferences:
            preferences = "sightseeing, culture, food"
        
        if not start_date:
            today = datetime.now()
            days_until_friday = (4 - today.weekday()) % 7
            start_date = (today + timedelta(days=days_until_friday)).strftime("%Y-%m-%d")
        
        if not end_date:
            end_date = (datetime.strptime(start_date, "%Y-%m-%d") + timedelta(days=2)).strftime("%Y-%m-%d")
        
        result = {
            "location": location,
            "trip_details": {
                "start_date": start_date,
                "end_date": end_date,
                "duration_days": (datetime.strptime(end_date, "%Y-%m-%d") - datetime.strptime(start_date, "%Y-%m-%d")).days + 1,
                "num_people": num_people,
                "preferences": preferences.split(",") if isinstance(preferences, str) else preferences,
                "budget_per_person": budget_per_person
            },
            "weather_forecast": None,
            "recommendations": [],
            "tips": []
        }
        
        # Get weather data
        try:
            api_key = os.getenv("OPENWEATHER_API_KEY")
            if api_key:
                with httpx.Client(timeout=10.0) as client:
                    weather_url = f"http://api.openweathermap.org/data/2.5/forecast?q={location}&appid={api_key}&units=metric"
                    weather_response = client.get(weather_url)
                    
                    if weather_response.status_code == 200:
                        weather_data = weather_response.json()
                        city_info = weather_data.get("city", {})
                        
                        forecasts = []
                        for item in weather_data.get("list", [])[:8]:
                            forecasts.append({
                                "datetime": item.get("dt_txt"),
                                "temp": f"{item['main']['temp']}°C",
                                "feels_like": f"{item['main']['feels_like']}°C",
                                "weather": item['weather'][0]['description'],
                                "humidity": f"{item['main']['humidity']}%",
                                "wind_speed": f"{item['wind']['speed']} m/s"
                            })
                        
                        result["weather_forecast"] = {
                            "location": f"{city_info.get('name', location)}, {city_info.get('country', '')}",
                            "forecasts": forecasts,
                            "summary": f"Weather in {city_info.get('name', location)}: {forecasts[0]['weather']}, {forecasts[0]['temp']}"
                        }
                    else:
                        result["weather_forecast"] = {"error": f"Weather API error: {weather_response.status_code}"}
            else:
                result["weather_forecast"] = {"note": "Weather data unavailable. Set OPENWEATHER_API_KEY."}
        except Exception as e:
            result["weather_forecast"] = {"error": f"Failed to fetch weather: {str(e)}"}
        
        # Generate recommendations based on preferences
        pref_list = [p.strip().lower() for p in preferences.split(",")] if isinstance(preferences, str) else []
        recommendations = []
        
        recommendations.append({
            "category": "Getting Started",
            "suggestions": [
                f"Research local customs and etiquette for {location}",
                "Book accommodations in advance for better rates",
                "Check visa requirements and travel insurance",
                "Download offline maps and translation apps"
            ]
        })
        
        if "adventure" in pref_list or "nature" in pref_list:
            recommendations.append({
                "category": "Adventure & Nature",
                "suggestions": [
                    "Look for hiking trails and outdoor activities",
                    "Book adventure sports in advance",
                    "Check weather conditions for outdoor activities",
                    "Bring appropriate gear"
                ]
            })
        
        if "food" in pref_list or "culture" in pref_list:
            recommendations.append({
                "category": "Food & Culture",
                "suggestions": [
                    "Try local street food and traditional restaurants",
                    "Join food walking tours",
                    "Visit local markets and food halls",
                    "Check reviews for top-rated restaurants"
                ]
            })
        
        if "sightseeing" in pref_list:
            recommendations.append({
                "category": "Sightseeing",
                "suggestions": [
                    "Book skip-the-line tickets for popular attractions",
                    "Consider guided tours for historical context",
                    "Visit main attractions early morning"
                ]
            })
        
        result["recommendations"] = recommendations
        
        # Add tips
        if budget_per_person:
            result["tips"].append(f"With budget of {budget_per_person} per person, prioritize free attractions")
        
        if num_people > 1:
            result["tips"].extend([
                f"Traveling with {num_people} people - consider group discounts",
                "Book group accommodations for better value"
            ])
        
        # External resources
        result["useful_resources"] = {
            "tripadvisor": f"https://www.tripadvisor.com/Search?q={location.replace(' ', '+')}",
            "google_maps": f"https://www.google.com/maps/search/?api=1&query={location.replace(' ', '+')}",
            "booking": f"https://www.booking.com/searchresults.html?ss={location.replace(' ', '+')}"
        }
        
        return json.dumps(result, indent=2, default=str)
    
    @staticmethod
    def get_country_info(country_name: str) -> str:
        """
        Get country information from RestCountries API.
        
        Args:
            country_name: Name of the country
            
        Returns:
            JSON string with country details
        """
        url = f"https://restcountries.com/v3.1/name/{country_name}"
        try:
            with httpx.Client() as client:
                response = client.get(url)
                if response.status_code == 404:
                    return json.dumps({"error": "Country not found"})
                response.raise_for_status()
                data = response.json()[0]
                return json.dumps({
                    "name": data.get("name", {}).get("common"),
                    "capital": data.get("capital", ["N/A"])[0],
                    "region": data.get("region"),
                    "currencies": list(data.get("currencies", {}).keys()),
                    "languages": list(data.get("languages", {}).values())
                })
        except Exception as e:
            return json.dumps({"error": f"Failed to fetch country info: {str(e)}"})
    
    @staticmethod
    def query_victorialogs(
        query: str,
        start_time: str = None,
        end_time: str = None,
        limit: int = 100
    ) -> str:
        """
        Query VictoriaLogs for system logs and analytics.
        
        Args:
            query: LogsQL query string
            start_time: ISO timestamp for start of time range
            end_time: ISO timestamp for end of time range
            limit: Maximum number of log entries
            
        Returns:
            JSON string with log entries
        """
        try:
            base_url = "http://localhost:9428/select/logsql/query"
            params = {"query": query, "limit": limit}
            
            if start_time:
                params["start"] = start_time
            if end_time:
                params["end"] = end_time
            
            with httpx.Client(timeout=10.0) as client:
                response = client.get(base_url, params=params)
                
                if response.status_code == 200:
                    logs = []
                    for line in response.text.strip().split('\n'):
                        if line:
                            try:
                                logs.append(json.loads(line))
                            except json.JSONDecodeError:
                                continue
                    
                    return json.dumps({
                        "success": True,
                        "total_results": len(logs),
                        "logs": logs,
                        "query": query
                    }, indent=2)
                else:
                    return json.dumps({
                        "success": False,
                        "error": f"VictoriaLogs query failed: {response.status_code}",
                        "query": query
                    }, indent=2)
                    
        except Exception as e:
            return json.dumps({
                "success": False,
                "error": f"Failed to query VictoriaLogs: {str(e)}",
                "query": query
            }, indent=2)


# ============================================================================
# AGENT DEFINITIONS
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


class BaseAgent:
    """Base class for all specialized agents."""
    
    def __init__(self, name: str, system_instruction: str, tools: List[Dict], log_callback=None):
        self.name = name
        self.log_callback = log_callback
        
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")
        
        genai.configure(api_key=api_key)
        
        # Convert tools to Gemini format
        gemini_tools = []
        for tool in tools:
            gemini_tools.append(content.FunctionDeclaration(
                name=tool['name'],
                description=tool['description'],
                parameters=transform_schema_to_gemini(tool['schema'])
            ))
        
        self.model = genai.GenerativeModel(
            model_name=MODEL_NAME,
            tools=[content.Tool(function_declarations=gemini_tools)] if gemini_tools else None,
            system_instruction=system_instruction
        )
        self.tools = tools
        self.chat_session = None
    
    def _get_tool_func(self, tool_name: str):
        """Get the function for a tool by name."""
        for tool in self.tools:
            if tool['name'] == tool_name:
                return tool['func']
        return None
    
    async def process(self, query: str, context: Dict = None) -> Dict:
        """
        Process a query and return structured results.
        
        Args:
            query: The query to process
            context: Optional context from other agents
            
        Returns:
            Dict with response, tool_calls, and any extracted data
        """
        # Start fresh chat session for each request
        self.chat_session = self.model.start_chat(enable_automatic_function_calling=False)
        
        # Add context to query if provided
        full_query = query
        if context:
            context_str = json.dumps(context, indent=2, default=str)
            full_query = f"Context from previous agents:\n{context_str}\n\nQuery: {query}"
        
        response = await self.chat_session.send_message_async(full_query)
        
        tool_calls = []
        tool_results = []
        
        # Process tool calls iteratively
        while True:
            if not response.candidates:
                return {
                    "success": False,
                    "error": "No response from model",
                    "response": None,
                    "tool_calls": tool_calls,
                    "tool_results": tool_results
                }
            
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
                    
                    # Log tool call
                    log_msg = f"  [{self.name} -> Tool] {tool_name}({json.dumps(tool_args)[:100]}...)"
                    print(log_msg)
                    if self.log_callback:
                        self.log_callback(log_msg)
                    
                    tool_calls.append({"name": tool_name, "args": tool_args})
                    
                    # Execute tool
                    tool_func = self._get_tool_func(tool_name)
                    if tool_func:
                        try:
                            result = tool_func(**tool_args)
                            tool_output = str(result)
                        except Exception as e:
                            tool_output = f"Error executing {tool_name}: {str(e)}"
                    else:
                        tool_output = f"Tool {tool_name} not found"
                    
                    tool_results.append({"name": tool_name, "result": tool_output[:500]})
                    
                    # Log result
                    result_msg = f"  [{self.name} <- Result] {tool_output[:200]}..."
                    print(result_msg)
                    if self.log_callback:
                        self.log_callback(result_msg)
                    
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
                # Got final text response
                return {
                    "success": True,
                    "response": response.text,
                    "tool_calls": tool_calls,
                    "tool_results": tool_results
                }
        
        return {
            "success": False,
            "error": "Unexpected end of processing",
            "response": None,
            "tool_calls": tool_calls,
            "tool_results": tool_results
        }


class TeamAgent(BaseAgent):
    """Agent specialized in team and organizational data from Neo4j."""
    
    SYSTEM_INSTRUCTION = """You are a Team Management expert. 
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
    4. Example: MATCH (e:Employee)-[:WORKS_IN]->(t:Team {name: 'Alpha Team'}) RETURN e.name, e.email
    5. Format results as complete lists with all names and emails
    
    Use 'run_cypher_query' for all questions about employees, teams, skills, projects, or organizational structures."""
    
    def __init__(self, log_callback=None):
        tools = [{
            'name': 'run_cypher_query',
            'description': 'Execute Cypher query against Neo4j database',
            'schema': {
                'type': 'object',
                'properties': {
                    'query': {'type': 'string', 'description': 'Cypher query to execute'}
                },
                'required': ['query']
            },
            'func': MCPTools.run_cypher_query
        }]
        super().__init__("TeamAgent", self.SYSTEM_INSTRUCTION, tools, log_callback)


class FoodAgent(BaseAgent):
    """Agent specialized in food preferences and dietary data from PostgreSQL."""
    
    SYSTEM_INSTRUCTION = """You are a Food & Catering expert. 
    You have access to the food preferences database (Postgres). 
    
    **Schema - Tables**:
    - cuisines (cuisine_id, cuisine_name, origin_country, description, is_popular)
    - menu_items (item_id, item_name, cuisine_id, course_type, is_vegetarian, is_vegan, spice_level, calories, price_range)
    - employee_food_preferences (preference_id, employee_email, item_id, preference_type, preference_level, notes)
    - dietary_restrictions (restriction_id, employee_email, restriction_type, severity, notes)
    - food_allergies (allergy_id, employee_email, allergen, severity, diagnosed_date)
    - venues (venue_id, venue_name, venue_type, city, country, address, average_rating, price_range)
    - trip_bookings (booking_id, trip_name, destination_city, destination_country, start_date, end_date, total_participants)
    - trip_activities (activity_id, booking_id, activity_date, activity_type, venue_id, activity_name)

    **IMPORTANT**:
    - Employee data is linked via 'employee_email' which corresponds to Employee.email in Neo4j
    - Use ILIKE for case-insensitive matching: WHERE employee_email ILIKE 'email@example.com'
    - Never use LIMIT unless explicitly asked
    
    Use 'run_sql_query' for questions about cuisines, menu items, food preferences, dietary restrictions, and allergies."""
    
    def __init__(self, log_callback=None):
        tools = [{
            'name': 'run_sql_query',
            'description': 'Execute SQL query against Postgres database',
            'schema': {
                'type': 'object',
                'properties': {
                    'query': {'type': 'string', 'description': 'SQL query to execute'}
                },
                'required': ['query']
            },
            'func': MCPTools.run_sql_query
        }]
        super().__init__("FoodAgent", self.SYSTEM_INSTRUCTION, tools, log_callback)


class TravelAgent(BaseAgent):
    """Agent specialized in travel planning and recommendations."""
    
    SYSTEM_INSTRUCTION = """You are a Travel Planning expert with access to real-time data.
    
    **Your Tools**:
    1. **get_trip_recommendations**: Comprehensive trip planning with real-time weather data
       - Parameters: location (required), start_date, end_date, num_people, preferences, budget_per_person
       - Preferences: "adventure, food, culture, relaxation, shopping, nature"
       - Returns: Weather forecast, recommendations, tips, external resource links
    
    2. **get_country_info**: Get country details (currency, languages, capital)
    
    **Strategy**:
    1. Extract trip parameters from the query
    2. For team trips, use the team count from context
    3. Incorporate dietary needs into preferences
    4. Present results in a user-friendly format with weather conditions
    5. Give practical packing tips based on weather
    
    Provide detailed, exciting, and practical travel plans based on real-time data."""
    
    def __init__(self, log_callback=None):
        tools = [
            {
                'name': 'get_trip_recommendations',
                'description': 'Get comprehensive travel recommendations with weather data',
                'schema': {
                    'type': 'object',
                    'properties': {
                        'location': {'type': 'string', 'description': 'City name'},
                        'start_date': {'type': 'string', 'description': 'Trip start date YYYY-MM-DD'},
                        'end_date': {'type': 'string', 'description': 'Trip end date YYYY-MM-DD'},
                        'num_people': {'type': 'integer', 'description': 'Number of travelers'},
                        'preferences': {'type': 'string', 'description': 'Comma-separated preferences'},
                        'budget_per_person': {'type': 'number', 'description': 'Budget per person'}
                    },
                    'required': ['location']
                },
                'func': MCPTools.get_trip_recommendations
            },
            {
                'name': 'get_country_info',
                'description': 'Get country information (currency, languages, capital)',
                'schema': {
                    'type': 'object',
                    'properties': {
                        'country_name': {'type': 'string', 'description': 'Name of the country'}
                    },
                    'required': ['country_name']
                },
                'func': MCPTools.get_country_info
            }
        ]
        super().__init__("TravelAgent", self.SYSTEM_INSTRUCTION, tools, log_callback)


class AnalyticsAgent(BaseAgent):
    """Agent specialized in analytics and log queries via VictoriaLogs."""
    
    SYSTEM_INSTRUCTION = """You are an Analytics and Insights expert with access to system logs via VictoriaLogs.
    
    **Your Tool**: query_victorialogs
    
    **VictoriaLogs contains logs about**:
    - User activity: searches, queries, trip planning requests
    - Trip recommendations: destinations, preferences, group sizes
    - Weather API calls: cities queried, success rates
    - Database performance: query times, records returned
    - System metrics: response times, error rates
    - Restaurant recommendations: by city, cuisine, ratings, dietary options
    - Errors and warnings
    
    **Log Types**:
    - log_type:user_activity
    - log_type:trip_recommendation
    - log_type:weather_api_call
    - log_type:database_query
    - log_type:system_metrics
    - log_type:restaurant_recommendation
    - log_type:error
    
    **Common Query Patterns**:
    1. User behavior: `log_type:user_activity AND user_email:alice@example.com`
    2. Popular destinations: `log_type:trip_recommendation AND destination_city:Goa`
    3. Restaurants by city: `log_type:restaurant_recommendation AND city:Jaipur`
    
    Provide clear, insightful analytics based on log data."""
    
    def __init__(self, log_callback=None):
        tools = [{
            'name': 'query_victorialogs',
            'description': 'Query VictoriaLogs for system logs and analytics',
            'schema': {
                'type': 'object',
                'properties': {
                    'query': {'type': 'string', 'description': 'LogsQL query string'},
                    'start_time': {'type': 'string', 'description': 'ISO timestamp for start'},
                    'end_time': {'type': 'string', 'description': 'ISO timestamp for end'},
                    'limit': {'type': 'integer', 'description': 'Max log entries to return'}
                },
                'required': ['query']
            },
            'func': MCPTools.query_victorialogs
        }]
        super().__init__("AnalyticsAgent", self.SYSTEM_INSTRUCTION, tools, log_callback)


# ============================================================================
# LANGGRAPH NODES
# ============================================================================

class TripPlannerGraph:
    """
    LangGraph-based Trip Planner with multi-agent orchestration.
    
    The graph flow:
    1. START -> orchestrator_node (analyzes query, determines which agents to call)
    2. orchestrator_node -> router (conditional routing based on analysis)
    3. router -> [team_node, food_node, travel_node, analytics_node] (parallel or sequential)
    4. agent_nodes -> synthesizer_node (combines all agent responses)
    5. synthesizer_node -> END
    """
    
    def __init__(self, log_callback=None):
        self.log_callback = log_callback
        
        # Initialize specialized agents
        self.team_agent = TeamAgent(log_callback)
        self.food_agent = FoodAgent(log_callback)
        self.travel_agent = TravelAgent(log_callback)
        self.analytics_agent = AnalyticsAgent(log_callback)
        
        # Initialize orchestrator model
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found")
        genai.configure(api_key=api_key)
        
        self.orchestrator_model = genai.GenerativeModel(
            model_name=MODEL_NAME,
            system_instruction=self._get_orchestrator_instruction()
        )
        
        # Build the graph
        self.graph = self._build_graph()
        
        # Memory checkpoint for conversation persistence
        self.memory = MemorySaver()
        self.app = self.graph.compile(checkpointer=self.memory)
    
    def _get_orchestrator_instruction(self) -> str:
        return """You are the Main Orchestrator for the Trip Planner application.
        Your job is to analyze user queries and determine which specialized agents to consult.
        
        You coordinate four specialized agents:
        1. **Team Agent**: Organizational data - employees, teams, skills, projects (Neo4j)
        2. **Food Agent**: Food preferences, dietary restrictions, venues (PostgreSQL)
        3. **Travel Agent**: Trip planning, destinations, weather, country info
        4. **Analytics Agent**: System logs, trends, restaurant recommendations (VictoriaLogs)
        
        **Your Task**: Given a user query, return a JSON object with:
        {
            "analysis": "Your understanding of the query",
            "agents_needed": ["team", "food", "travel", "analytics"],  // Which agents to consult
            "agent_queries": {
                "team": "Specific question for Team Agent",
                "food": "Specific question for Food Agent",
                "travel": "Specific question for Travel Agent",
                "analytics": "Specific question for Analytics Agent"
            },
            "execution_order": "parallel" or "sequential",  // How to execute
            "dependencies": {  // If sequential, specify dependencies
                "food": ["team"],  // Food agent needs team data first
                "travel": ["team", "food"]  // Travel needs team and food data
            }
        }
        
        **Examples**:
        
        Query: "Plan a trip to Goa for Alpha Team"
        Response: {
            "analysis": "User wants a trip plan for a specific team. Need team members, their food preferences, and travel recommendations.",
            "agents_needed": ["team", "food", "travel"],
            "agent_queries": {
                "team": "Get all members of Alpha Team with their names and emails",
                "food": "Get food preferences and dietary restrictions for the team members",
                "travel": "Plan a trip to Goa based on team size and preferences"
            },
            "execution_order": "sequential",
            "dependencies": {"food": ["team"], "travel": ["team", "food"]}
        }
        
        Query: "What are the most popular destinations?"
        Response: {
            "analysis": "User wants analytics about trip destinations",
            "agents_needed": ["analytics"],
            "agent_queries": {
                "analytics": "Show the most popular trip destinations from logs"
            },
            "execution_order": "parallel",
            "dependencies": {}
        }
        
        Always respond with valid JSON only."""
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        
        # Create the graph with our state schema
        graph = StateGraph(AgentState)
        
        # Add nodes
        graph.add_node("orchestrator", self._orchestrator_node)
        graph.add_node("team_agent", self._team_agent_node)
        graph.add_node("food_agent", self._food_agent_node)
        graph.add_node("travel_agent", self._travel_agent_node)
        graph.add_node("analytics_agent", self._analytics_agent_node)
        graph.add_node("synthesizer", self._synthesizer_node)
        
        # Add edges
        graph.add_edge(START, "orchestrator")
        
        # Conditional routing from orchestrator
        graph.add_conditional_edges(
            "orchestrator",
            self._route_to_agents,
            {
                "team": "team_agent",
                "food": "food_agent",
                "travel": "travel_agent",
                "analytics": "analytics_agent",
                "synthesize": "synthesizer",
                "error": "synthesizer"
            }
        )
        
        # Agent outputs go back to orchestrator for next routing decision
        for agent in ["team_agent", "food_agent", "travel_agent", "analytics_agent"]:
            graph.add_conditional_edges(
                agent,
                self._check_pending_tasks,
                {
                    "continue": "orchestrator",
                    "synthesize": "synthesizer"
                }
            )
        
        # Synthesizer ends the flow
        graph.add_edge("synthesizer", END)
        
        return graph
    
    async def _orchestrator_node(self, state: AgentState) -> AgentState:
        """
        Orchestrator node - analyzes query and plans agent execution.
        """
        print("\n[Orchestrator] Analyzing query...")
        if self.log_callback:
            self.log_callback("[Orchestrator] Analyzing query...")
        
        # Get the last user message
        user_message = None
        for msg in reversed(state["messages"]):
            if msg.get("role") == "user":
                user_message = msg.get("content")
                break
        
        if not user_message:
            return {
                **state,
                "error": "No user message found",
                "pending_tasks": []
            }
        
        # If this is a continuation, check what's already done
        completed = state.get("completed_tasks", [])
        pending = state.get("pending_tasks", [])
        
        if not pending and not completed:
            # First time - analyze the query
            try:
                chat = self.orchestrator_model.start_chat()
                response = await chat.send_message_async(user_message)
                
                # Parse the orchestrator's response
                response_text = response.text.strip()
                # Remove markdown code blocks if present
                if response_text.startswith("```"):
                    response_text = response_text.split("\n", 1)[1]
                if response_text.endswith("```"):
                    response_text = response_text.rsplit("\n", 1)[0]
                if response_text.startswith("json"):
                    response_text = response_text[4:].strip()
                
                plan = json.loads(response_text)
                
                print(f"[Orchestrator] Analysis: {plan.get('analysis', 'N/A')}")
                print(f"[Orchestrator] Agents needed: {plan.get('agents_needed', [])}")
                if self.log_callback:
                    self.log_callback(f"[Orchestrator] Analysis: {plan.get('analysis', 'N/A')}")
                    self.log_callback(f"[Orchestrator] Agents needed: {plan.get('agents_needed', [])}")
                
                # Store the plan in context
                context = state.get("context", {})
                context["plan"] = plan
                context["agent_queries"] = plan.get("agent_queries", {})
                context["dependencies"] = plan.get("dependencies", {})
                
                # Set up pending tasks based on execution order
                agents_needed = plan.get("agents_needed", [])
                dependencies = plan.get("dependencies", {})
                
                # Find agents with no dependencies to start with
                if plan.get("execution_order") == "parallel":
                    pending = agents_needed.copy()
                else:
                    # Sequential - find agents with no dependencies
                    pending = [a for a in agents_needed if a not in dependencies or not dependencies[a]]
                
                return {
                    **state,
                    "context": context,
                    "pending_tasks": pending,
                    "completed_tasks": []
                }
                
            except json.JSONDecodeError as e:
                print(f"[Orchestrator] Failed to parse response: {e}")
                # Default to calling all agents
                return {
                    **state,
                    "context": {"agent_queries": {"travel": user_message}},
                    "pending_tasks": ["travel"],
                    "completed_tasks": []
                }
            except Exception as e:
                return {
                    **state,
                    "error": f"Orchestrator error: {str(e)}",
                    "pending_tasks": []
                }
        
        # Continuation - check dependencies and add newly unblocked tasks
        context = state.get("context", {})
        dependencies = context.get("dependencies", {})
        agents_needed = context.get("plan", {}).get("agents_needed", [])
        
        # Find agents whose dependencies are now satisfied
        newly_available = []
        for agent in agents_needed:
            if agent in completed:
                continue
            if agent in pending:
                continue
            
            agent_deps = dependencies.get(agent, [])
            if all(dep in completed for dep in agent_deps):
                newly_available.append(agent)
        
        pending = list(pending) + newly_available
        
        return {
            **state,
            "pending_tasks": pending
        }
    
    def _route_to_agents(self, state: AgentState) -> str:
        """
        Router function - determines which agent to execute next.
        """
        if state.get("error"):
            return "error"
        
        pending = state.get("pending_tasks", [])
        
        if not pending:
            return "synthesize"
        
        # Return the first pending agent
        next_agent = pending[0]
        return next_agent
    
    def _check_pending_tasks(self, state: AgentState) -> str:
        """
        Check if there are more tasks to execute.
        """
        pending = state.get("pending_tasks", [])
        
        if pending:
            return "continue"
        return "synthesize"
    
    async def _team_agent_node(self, state: AgentState) -> AgentState:
        """Team Agent node - handles organizational queries."""
        print("\n[TeamAgent] Processing...")
        if self.log_callback:
            self.log_callback("[TeamAgent] Processing...")
        
        context = state.get("context", {})
        agent_queries = context.get("agent_queries", {})
        query = agent_queries.get("team", "Get team information")
        
        result = await self.team_agent.process(query, context)
        
        # Update state
        pending = list(state.get("pending_tasks", []))
        if "team" in pending:
            pending.remove("team")
        
        completed = list(state.get("completed_tasks", []))
        completed.append("team")
        
        # Store result in context for other agents
        context["team_result"] = result
        
        return {
            **state,
            "team_data": result,
            "pending_tasks": pending,
            "completed_tasks": completed,
            "context": context,
            "current_agent": "team"
        }
    
    async def _food_agent_node(self, state: AgentState) -> AgentState:
        """Food Agent node - handles food preference queries."""
        print("\n[FoodAgent] Processing...")
        if self.log_callback:
            self.log_callback("[FoodAgent] Processing...")
        
        context = state.get("context", {})
        agent_queries = context.get("agent_queries", {})
        
        # Enrich query with team data if available
        query = agent_queries.get("food", "Get food preferences")
        if context.get("team_result"):
            team_response = context["team_result"].get("response", "")
            query = f"Based on team data: {team_response[:500]}\n\n{query}"
        
        result = await self.food_agent.process(query, context)
        
        # Update state
        pending = list(state.get("pending_tasks", []))
        if "food" in pending:
            pending.remove("food")
        
        completed = list(state.get("completed_tasks", []))
        completed.append("food")
        
        context["food_result"] = result
        
        return {
            **state,
            "food_data": result,
            "pending_tasks": pending,
            "completed_tasks": completed,
            "context": context,
            "current_agent": "food"
        }
    
    async def _travel_agent_node(self, state: AgentState) -> AgentState:
        """Travel Agent node - handles travel planning queries."""
        print("\n[TravelAgent] Processing...")
        if self.log_callback:
            self.log_callback("[TravelAgent] Processing...")
        
        context = state.get("context", {})
        agent_queries = context.get("agent_queries", {})
        
        # Enrich query with team and food data
        query = agent_queries.get("travel", "Plan a trip")
        
        enriched_context = {}
        if context.get("team_result"):
            enriched_context["team_info"] = context["team_result"].get("response", "")[:500]
        if context.get("food_result"):
            enriched_context["food_preferences"] = context["food_result"].get("response", "")[:500]
        
        result = await self.travel_agent.process(query, enriched_context if enriched_context else None)
        
        # Update state
        pending = list(state.get("pending_tasks", []))
        if "travel" in pending:
            pending.remove("travel")
        
        completed = list(state.get("completed_tasks", []))
        completed.append("travel")
        
        context["travel_result"] = result
        
        return {
            **state,
            "travel_data": result,
            "pending_tasks": pending,
            "completed_tasks": completed,
            "context": context,
            "current_agent": "travel"
        }
    
    async def _analytics_agent_node(self, state: AgentState) -> AgentState:
        """Analytics Agent node - handles log and analytics queries."""
        print("\n[AnalyticsAgent] Processing...")
        if self.log_callback:
            self.log_callback("[AnalyticsAgent] Processing...")
        
        context = state.get("context", {})
        agent_queries = context.get("agent_queries", {})
        query = agent_queries.get("analytics", "Get analytics data")
        
        result = await self.analytics_agent.process(query, context)
        
        # Update state
        pending = list(state.get("pending_tasks", []))
        if "analytics" in pending:
            pending.remove("analytics")
        
        completed = list(state.get("completed_tasks", []))
        completed.append("analytics")
        
        context["analytics_result"] = result
        
        return {
            **state,
            "analytics_data": result,
            "pending_tasks": pending,
            "completed_tasks": completed,
            "context": context,
            "current_agent": "analytics"
        }
    
    async def _synthesizer_node(self, state: AgentState) -> AgentState:
        """
        Synthesizer node - combines all agent responses into a final answer.
        """
        print("\n[Synthesizer] Generating final response...")
        if self.log_callback:
            self.log_callback("[Synthesizer] Generating final response...")
        
        if state.get("error"):
            return {
                **state,
                "final_response": f"I encountered an error: {state['error']}"
            }
        
        # Collect all agent responses
        responses = []
        
        if state.get("team_data") and state["team_data"].get("response"):
            responses.append(f"**Team Information:**\n{state['team_data']['response']}")
        
        if state.get("food_data") and state["food_data"].get("response"):
            responses.append(f"**Food Preferences:**\n{state['food_data']['response']}")
        
        if state.get("travel_data") and state["travel_data"].get("response"):
            responses.append(f"**Travel Recommendations:**\n{state['travel_data']['response']}")
        
        if state.get("analytics_data") and state["analytics_data"].get("response"):
            responses.append(f"**Analytics Insights:**\n{state['analytics_data']['response']}")
        
        if responses:
            final_response = "\n\n---\n\n".join(responses)
        else:
            final_response = "I couldn't gather enough information to answer your query. Please try rephrasing."
        
        # Add final message to conversation
        new_message: Message = {
            "role": "assistant",
            "content": final_response,
            "agent": "synthesizer",
            "timestamp": datetime.now().isoformat(),
            "tool_calls": None,
            "tool_results": None
        }
        
        return {
            **state,
            "final_response": final_response,
            "messages": [new_message]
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
        initial_state: AgentState = {
            "messages": [{
                "role": "user",
                "content": message,
                "agent": None,
                "timestamp": datetime.now().isoformat(),
                "tool_calls": None,
                "tool_results": None
            }],
            "current_agent": None,
            "pending_tasks": [],
            "completed_tasks": [],
            "context": {},
            "team_data": None,
            "food_data": None,
            "travel_data": None,
            "analytics_data": None,
            "final_response": None,
            "error": None,
            "requires_human_input": False,
            "session_id": session_id
        }
        
        # Run the graph
        config = {"configurable": {"thread_id": session_id}}
        
        final_state = await self.app.ainvoke(initial_state, config)
        
        return final_state.get("final_response", "No response generated")
    
    async def stream_chat(self, message: str, session_id: str = "default"):
        """
        Stream the processing of a user message.
        
        Args:
            message: User's message
            session_id: Session identifier
            
        Yields:
            State updates as the graph processes
        """
        initial_state: AgentState = {
            "messages": [{
                "role": "user",
                "content": message,
                "agent": None,
                "timestamp": datetime.now().isoformat(),
                "tool_calls": None,
                "tool_results": None
            }],
            "current_agent": None,
            "pending_tasks": [],
            "completed_tasks": [],
            "context": {},
            "team_data": None,
            "food_data": None,
            "travel_data": None,
            "analytics_data": None,
            "final_response": None,
            "error": None,
            "requires_human_input": False,
            "session_id": session_id
        }
        
        config = {"configurable": {"thread_id": session_id}}
        
        async for event in self.app.astream(initial_state, config):
            yield event


# ============================================================================
# CLI INTERFACE
# ============================================================================

async def main():
    """Main CLI loop for the LangGraph chatbot."""
    print("=" * 80)
    print("Starting LangGraph Trip Planner Chatbot")
    print("=" * 80)
    print("\n📋 Available Agents:")
    print("  1. Team Agent - Employee & Organization Management (Neo4j)")
    print("  2. Food Agent - Food Preferences & Dietary Restrictions (PostgreSQL)")
    print("  3. Travel Agent - Trip Planning & Recommendations")
    print("  4. Analytics Agent - System Logs & Insights (VictoriaLogs)")
    print("\n🔄 Powered by LangGraph for enhanced orchestration")
    print("=" * 80)
    
    # Initialize the graph
    print("\nInitializing LangGraph agents...")
    graph = TripPlannerGraph()
    
    print("\n--- LangGraph Chatbot Ready (Type 'quit' to exit) ---\n")
    
    session_id = "cli_session"
    
    while True:
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ['quit', 'exit']:
                break
            
            if not user_input:
                continue
            
            print("\n🤔 Processing your request...")
            response = await graph.chat(user_input, session_id)
            print(f"\n🤖 Assistant:\n{response}\n")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {str(e)}\n")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nGoodbye!")
