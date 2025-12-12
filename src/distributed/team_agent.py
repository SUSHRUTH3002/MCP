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
from mcp_server import run_cypher_query

load_dotenv()

# Define the agent
def build_agent():
    model_name = os.getenv('GEMINI_MODEL', 'gemini-2.0-flash')
    
    agent = LlmAgent(
        model=model_name,
        name='team_agent',
        description='An agent that manages team and organization structure information using Neo4j.',
        instruction="""
        You are a Team Management expert. 
        You have access to the organization's graph database (Neo4j) via the `run_cypher_query` tool.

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
        - (:Employee)-[:HAS_SKILL (proficiency, years)]->(:Skill)
        - (:Employee)-[:LOCATED_IN]->(:Location)
        - (:Employee)-[:CONTRIBUTES_TO (role, allocation)]->(:Project)
        - (:Employee)-[:COLLABORATES_WITH (context)]->(:Employee)
        - (:Employee)-[:MENTORS (since)]->(:Employee)
        - (:Project)-[:OWNED_BY]->(:Team)
        - (:Team)-[:BELONGS_TO]->(:Department)
        - (:Department)-[:PART_OF]->(:Department)

        **CRITICAL RULES**:
        1. NEVER use LIMIT in Cypher queries unless explicitly requested
        2. When asked about team members, ALWAYS return ALL members with BOTH name AND email
        3. Always use COLLECT() to gather all results when multiple records are expected
        4. Example query for team members: MATCH (e:Employee)-[:WORKS_IN]->(t:Team {name: 'Alpha Team'}) RETURN e.name AS name, e.email AS email
        5. When providing results, ALWAYS return ONLY a JSON object with no additional text:
           - For team members: {"members": [{"name": "...", "email": "..."}]}
           - For list of teams: {"teams": [{"name": "...", "description": "...", "team_size": ...}]}
        6. DO NOT include explanations before or after the JSON. Return ONLY the JSON object.

        Use 'run_cypher_query' for all questions about employees, teams, skills, projects, or organizational structures.
        When asked about any entity, ALWAYS return their full details as it is required to link data in other nodes or databases.
        """,
        tools=[run_cypher_query]
    )
    
    return agent

# Create the app
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCard, AgentCapabilities
from google.adk.a2a.executor.a2a_agent_executor import A2aAgentExecutor

print("STARTING TEAM AGENT WITH EXECUTOR")
agent = build_agent()
runner = Runner(
    app_name=agent.name,
    agent=agent,
    artifact_service=InMemoryArtifactService(),
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
)

executor = A2aAgentExecutor(runner=runner)

port = 8001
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
