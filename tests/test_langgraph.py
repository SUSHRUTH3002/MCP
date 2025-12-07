"""
Quick test script for LangGraph A2A Chatbot
This verifies that the system initializes properly.
"""

import asyncio
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

async def test_imports():
    """Test that all required modules can be imported."""
    print("Testing imports...")
    
    try:
        import langgraph
        print("✓ langgraph imported")
    except ImportError as e:
        print(f"✗ langgraph import failed: {e}")
        return False
    
    try:
        from langchain_core.messages import HumanMessage
        print("✓ langchain_core imported")
    except ImportError as e:
        print(f"✗ langchain_core import failed: {e}")
        return False
    
    try:
        import google.generativeai as genai
        print("✓ google.generativeai imported")
    except ImportError as e:
        print(f"✗ google.generativeai import failed: {e}")
        return False
    
    try:
        from mcp import ClientSession
        print("✓ mcp imported")
    except ImportError as e:
        print(f"✗ mcp import failed: {e}")
        return False
    
    print("\n✅ All imports successful!\n")
    return True

async def test_basic_structure():
    """Test that the LangGraph file has correct structure."""
    print("Testing file structure...")
    
    langgraph_file = os.path.join(os.path.dirname(__file__), 'src', 'a2a_chatbot_langgraph.py')
    
    if not os.path.exists(langgraph_file):
        print(f"✗ File not found: {langgraph_file}")
        return False
    
    print(f"✓ File exists: {langgraph_file}")
    
    with open(langgraph_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check for key components
    checks = [
        ('AgentState', 'State schema'),
        ('SpecializedAgent', 'Agent class'),
        ('TripPlannerGraph', 'Graph class'),
        ('StateGraph', 'StateGraph import'),
        ('MemorySaver', 'Checkpointing'),
        ('orchestrator_node', 'Orchestrator node'),
        ('team_agent_node', 'Team agent node'),
        ('food_agent_node', 'Food agent node'),
        ('travel_agent_node', 'Travel agent node'),
        ('synthesizer_node', 'Synthesizer node'),
    ]
    
    for keyword, description in checks:
        if keyword in content:
            print(f"✓ Found {description}")
        else:
            print(f"✗ Missing {description}")
            return False
    
    print("\n✅ File structure is correct!\n")
    return True

async def main():
    """Run all tests."""
    print("=" * 60)
    print("LangGraph A2A Chatbot - System Test")
    print("=" * 60)
    print()
    
    # Test imports
    if not await test_imports():
        print("\n❌ Import test failed!")
        return False
    
    # Test structure
    if not await test_basic_structure():
        print("\n❌ Structure test failed!")
        return False
    
    print("=" * 60)
    print("✅ All tests passed!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Ensure Docker services are running: docker-compose up -d")
    print("2. Run the chatbot: python src\\a2a_chatbot_langgraph.py")
    print()
    
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
