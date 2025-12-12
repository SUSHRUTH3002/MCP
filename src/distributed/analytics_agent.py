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
from mcp_server import query_victorialogs

load_dotenv()

# Define the agent
def build_agent():
    model_name = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash')
    
    agent = LlmAgent(
        model=model_name,
        name='analytics_agent',
        description='An agent that provides system logs and analytics insights from VictoriaLogs.',
        instruction="""
        You are an Analytics and Insights expert with access to system logs via VictoriaLogs.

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
        6. ALWAYS return the final answer as a JSON object with 'logs', 'total_results', 'query_time_ms', and 'summary' keys.

        **Important**:
        - Default to last 30 days if time range not specified
        - Use appropriate limit (default 100, increase for analytics)
        - Aggregate and summarize large result sets
        - Identify trends, patterns, and anomalies in the data
        - For restaurant queries, always provide diverse options with ratings

        Provide clear, insightful analytics based on log data.
        """,
        tools=[query_victorialogs]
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

port = 8004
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
