"""
A2A Chatbot - Command Line Interface
This is the CLI version of the A2A chatbot system.
For web application, use web_chatbot.py
"""

import asyncio
from a2a_chatbot_core import ChatbotManager

async def main():
    """Main CLI loop for the A2A chatbot."""
    print("=" * 80)
    print("Starting A2A Chatbot System (CLI Mode)")
    print("=" * 80)
    print("\n📋 Available Agents:")
    print("  1. Team Agent - Employee & Organization Management (Neo4j)")
    print("  2. Food Agent - Food Preferences & Dietary Restrictions (PostgreSQL)")
    print("  3. Travel Agent - Trip Planning & Recommendations")
    print("  4. Analytics Agent - System Logs & Insights (VictoriaLogs)")
    print("\n" + "=" * 80)
    
    # Initialize chatbot manager
    manager = ChatbotManager()
    session_id = "cli_session"
    
    print("\nInitializing chatbot agents...")
    await manager.initialize_chatbot(session_id)
    
    print("\n--- A2A Chatbot Ready (Type 'quit' to exit) ---\n")
    
    while True:
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ['quit', 'exit']:
                break
            
            if not user_input:
                continue
            
            print("\nOrchestrator is thinking...")
            response = await manager.send_message(session_id, user_input)
            print(f"\nOrchestrator: {response}\n")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {str(e)}\n")
    
    # Cleanup
    await manager.reset_session(session_id)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nGoodbye!")
    except Exception as e:
        print(f"\nError: {str(e)}")
        import traceback
        traceback.print_exc()
