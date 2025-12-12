
import sys
import os
sys.path.append(os.getcwd())

try:
    from src.distributed import travel_agent
    print(f"Executor type: {type(travel_agent.executor)}")
    print(f"Handler executor type: {type(travel_agent.request_handler.agent_executor)}")
    
    if hasattr(travel_agent.executor, 'execute'):
        print("Executor has execute method")
    else:
        print("Executor MISSING execute method")
        
except Exception as e:
    print(f"Error importing travel_agent: {e}")
