
from google.adk.runners import Runner
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from google.adk.agents.llm_agent import LlmAgent
from google.adk.sessions import InMemorySessionService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.artifacts import InMemoryArtifactService

agent = LlmAgent(name="test", model="test")
runner = Runner(
    app_name="test",
    agent=agent,
    session_service=InMemorySessionService(),
    memory_service=InMemoryMemoryService(),
    artifact_service=InMemoryArtifactService()
)

try:
    # This should fail if we pass runner as agent_executor
    handler = DefaultRequestHandler(
        agent_executor=runner,
        task_store=InMemoryTaskStore()
    )
    print("Handler created with runner")
    # Simulate a request
    # handler.handle_request(...) -> calls agent_executor.execute()
    # But we can just check if handler.agent_executor has execute
    if hasattr(handler.agent_executor, 'execute'):
        print("agent_executor has execute")
    else:
        print("agent_executor does NOT have execute")
        
except Exception as e:
    print(f"Error: {e}")
