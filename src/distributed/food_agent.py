import uvicorn
import os
import sys
from dotenv import load_dotenv
from google.adk.agents.llm_agent import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.artifacts import InMemoryArtifactService

# Add parent directory to path to import mcp_server
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mcp_server import run_sql_query

load_dotenv()

# Define the agent
def build_agent():
    model_name = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash')
    
    agent = LlmAgent(
        model=model_name,
        name='food_agent',
        description='An agent that manages food preferences, menus, and dietary restrictions using PostgreSQL.',
        instruction="""
        You are a Food & Catering expert. 
        You have access to the food preferences database (Postgres) via the `run_sql_query` tool.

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
        - ALWAYS return the final answer as a JSON object with a 'preferences' key. Example: {"preferences": [{"email": "...", "preferences": ["..."], "restrictions": ["..."], "allergies": ["..."]}]}

        Use 'run_sql_query' for questions about cuisines, menu items, food preferences, dietary restrictions, allergies, venues, and trip planning.
        """,
        tools=[run_sql_query]
    )
    
    return agent

# Create the app
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentCapabilities
from google.adk.a2a.executor.a2a_agent_executor import A2aAgentExecutor

agent = build_agent()
runner = Runner(
    app_name=agent.name,
    agent=agent,
    artifact_service=InMemoryArtifactService(),
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
)

executor = A2aAgentExecutor(runner=runner)

port = 8002
public_agent_card = AgentCard(
    name=agent.name,
    description=agent.description,
    url=f"http://localhost:{port}",
    version='1.0.0',
    defaultInputModes=['text'],
    defaultOutputModes=['text'],
    capabilities=AgentCapabilities(streaming=True),
    skills=[],
    supportsAuthenticatedExtendedCard=False,
)

task_store = InMemoryTaskStore()
request_handler = DefaultRequestHandler(
    agent_executor=executor,
    task_store=task_store,
)

app = A2AStarletteApplication(
    agent_card=public_agent_card,
    http_handler=request_handler,
    extended_agent_card=public_agent_card,
)

if __name__ == "__main__":
    uvicorn.run(app.build(), host="0.0.0.0", port=port)
