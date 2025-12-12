
import asyncio
import os
from google.adk.agents.llm_agent import LlmAgent

async def test():
    agent = LlmAgent(name="test", model="gemini-2.0-flash")
    # Mocking the model to avoid API calls if possible, or just checking signature
    print(f"run_async type: {type(agent.run_async)}")
    
    # We can't easily run it without credentials, but we can inspect it
    import inspect
    print(inspect.signature(agent.run_async))

if __name__ == "__main__":
    asyncio.run(test())
