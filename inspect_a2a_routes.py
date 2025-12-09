import sys
import uvicorn
from a2a.types import AgentCapabilities, AgentCard, AgentSkill
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.agent_execution import AgentExecutor

# Mock Executor
class MockExecutor(AgentExecutor):
    async def execute(self, context, event_queue): pass
    async def cancel(self, context, event_queue): pass

def inspect_app():
    skill = AgentSkill(id='test', name='Test', description='Test', tags=[], examples=[])
    agent_card = AgentCard(
        name='Test Agent',
        description='Test',
        url='http://localhost:9000/',
        version='1.0.0',
        defaultInputModes=['text'],
        defaultOutputModes=['text'],
        capabilities=AgentCapabilities(streaming=True),
        skills=[skill],
        supportsAuthenticatedExtendedCard=False,
    )
    
    request_handler = DefaultRequestHandler(
        agent_executor=MockExecutor(),
        task_store=InMemoryTaskStore(),
    )
    
    server = A2AStarletteApplication(
        agent_card=agent_card,
        http_handler=request_handler,
        extended_agent_card=agent_card,
    )
    
    app = server.build()
    print("Routes:")
    for route in app.routes:
        print(f"Path: {route.path}, Methods: {route.methods}")

if __name__ == "__main__":
    inspect_app()
