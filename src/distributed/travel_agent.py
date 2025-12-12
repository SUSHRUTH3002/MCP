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
from mcp_server import get_trip_recommendations, get_country_info

load_dotenv()

# Define the agent
def build_agent():
    model_name = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash')
    
    agent = LlmAgent(
        model=model_name,
        name='travel_agent',
        description='An agent that provides travel recommendations and country information.',
        instruction="""
        You are a Travel Planning expert with access to real-time data.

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
        6. Return the trip plan as a JSON object matching the structure: { "location": "...", "trip_details": {...}, "weather_forecast": [...], "recommendations": [...], "itinerary": [...] }
        7. Highlight weather conditions and give practical advice
        8. If planning for a team, emphasize group-friendly recommendations

        **Example Scenarios**:
        - "Plan a trip to Paris" → Use minimal parameters, let tool auto-fill dates
        - "Plan a 5-day trip to Goa for 4 people who love adventure and food" → Use all relevant parameters
        - "Weekend trip to Mumbai for my team" → Get team count from context, use appropriate preferences

        Provide detailed, exciting, and practical travel plans based on real-time data.
        """,
        tools=[get_trip_recommendations, get_country_info]
    )
    
    return agent

# Create the app
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentCapabilities
from google.adk.a2a.executor.a2a_agent_executor import A2aAgentExecutor

print("STARTING TRAVEL AGENT WITH EXECUTOR")
agent = build_agent()
runner = Runner(
    app_name=agent.name,
    agent=agent,
    artifact_service=InMemoryArtifactService(),
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
)

executor = A2aAgentExecutor(runner=runner)

port = 8003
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
