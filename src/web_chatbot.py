from flask import Flask, render_template, request, jsonify, session, Response
from flask_cors import CORS
import asyncio
import sys
import os
from dotenv import load_dotenv
import secrets
from datetime import datetime
import threading
from concurrent.futures import ThreadPoolExecutor
import json
import time
import re

# Add parent directory to path to import a2a_chatbot
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from a2a_chatbot_core import ChatbotManager

# Load environment variables
load_dotenv()

app = Flask(__name__, template_folder='../templates', static_folder='../static')
app.secret_key = secrets.token_hex(32)
CORS(app)

# Global chatbot manager and event loop
chatbot_manager = None
event_loop = None
loop_thread = None

# Global thinking process storage and streaming queues
thinking_logs = {}
streaming_queues = {}

# Store conversation context for interactive forms
conversation_context = {}

def start_background_loop(loop):
    """Start the event loop in a background thread."""
    asyncio.set_event_loop(loop)
    loop.run_forever()

def get_or_create_eventloop():
    """Get or create the background event loop."""
    global event_loop, loop_thread
    if event_loop is None:
        event_loop = asyncio.new_event_loop()
        loop_thread = threading.Thread(target=start_background_loop, args=(event_loop,), daemon=True)
        loop_thread.start()
    return event_loop

def run_async(coro):
    """Run a coroutine in the background event loop."""
    loop = get_or_create_eventloop()
    return asyncio.run_coroutine_threadsafe(coro, loop).result()

def get_chatbot_manager():
    """Get or initialize the chatbot manager."""
    global chatbot_manager
    if chatbot_manager is None:
        chatbot_manager = ChatbotManager()
    return chatbot_manager

def log_thinking(session_id, message):
    """Log thinking process for a session."""
    if session_id not in thinking_logs:
        thinking_logs[session_id] = []
    log_entry = {
        'message': message,
        'timestamp': datetime.now().isoformat()
    }
    thinking_logs[session_id].append(log_entry)
    
    # Also send to streaming queue if exists
    if session_id in streaming_queues:
        streaming_queues[session_id].put(log_entry)

def detect_missing_parameters(response_text, query):
    """
    Detect if the response is asking for missing parameters and generate form.
    Returns: (needs_input, form_data) where form_data contains field specifications
    """
    response_lower = response_text.lower()
    query_lower = query.lower()
    
    # Trip planning parameter detection
    trip_keywords = ['trip', 'travel', 'plan', 'visit', 'vacation', 'tour']
    is_trip_query = any(keyword in query_lower for keyword in trip_keywords)
    
    if is_trip_query:
        missing_params = []
        
        # Check for location - only if NOT in query and agent is asking
        location_in_query = any(loc in query_lower for loc in ['paris', 'london', 'tokyo', 'goa', 'mumbai', 'delhi', 'bangalore', 'new york', 'dubai', 'singapore', 'rome', 'venice', 'amsterdam', 'barcelona', 'thailand', 'bali', 'maldives'])
        location_patterns = ['where', 'which location', 'which city', 'which destination', 'what place']
        if not location_in_query and any(pattern in response_lower for pattern in location_patterns):
            missing_params.append({
                'type': 'text',
                'name': 'location',
                'label': 'Destination',
                'required': True,
                'placeholder': 'e.g., Paris, Tokyo, Goa'
            })
        
        # Check for date requests - only if NOT in query
        has_dates_in_query = any(date_word in query_lower for date_word in ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december', '2025', '2026', 'next week', 'next month'])
        if not has_dates_in_query and any(phrase in response_lower for phrase in ['when', 'date', 'what dates', 'which dates', 'when would you like', 'travel dates']):
            if 'start' in response_lower or 'begin' in response_lower or 'departure' in response_lower:
                missing_params.append({
                    'type': 'date',
                    'name': 'start_date',
                    'label': 'Start Date',
                    'required': True
                })
            if 'end' in response_lower or 'return' in response_lower:
                missing_params.append({
                    'type': 'date',
                    'name': 'end_date',
                    'label': 'End Date',
                    'required': True
                })
            if not missing_params:  # Generic date request
                missing_params.append({
                    'type': 'date',
                    'name': 'start_date',
                    'label': 'Start Date',
                    'required': True
                })
                missing_params.append({
                    'type': 'date',
                    'name': 'end_date',
                    'label': 'End Date',
                    'required': True
                })
        
        # Check for number of people - only if NOT in query
        has_people_in_query = any(num in query_lower for num in ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'one', 'two', 'three', 'four', 'five', 'people', 'person'])
        if not has_people_in_query and any(phrase in response_lower for phrase in ['how many people', 'number of people', 'how many travelers', 'group size']):
            missing_params.append({
                'type': 'number',
                'name': 'num_people',
                'label': 'Number of People',
                'min': 1,
                'max': 50,
                'default': 1,
                'required': True
            })
        
        # Check for budget - only if NOT in query
        has_budget_in_query = any(budget_word in query_lower for budget_word in ['$', 'dollar', 'budget', 'cheap', 'expensive', 'affordable'])
        if not has_budget_in_query and any(phrase in response_lower for phrase in ['budget', 'how much', 'cost', 'spend', 'price']):
            missing_params.append({
                'type': 'number',
                'name': 'budget_per_person',
                'label': 'Budget per Person ($)',
                'min': 0,
                'step': 100,
                'default': 1000,
                'required': False
            })
        
        # Check for preferences - only if NOT in query
        has_preferences_in_query = any(pref in query_lower for pref in ['adventure', 'food', 'culture', 'beach', 'relaxation', 'shopping', 'nightlife', 'nature'])
        if not has_preferences_in_query and any(phrase in response_lower for phrase in ['preferences', 'interests', 'what would you like', 'what do you enjoy', 'activities', 'type of experience']):
            missing_params.append({
                'type': 'multiselect',
                'name': 'preferences',
                'label': 'Travel Preferences',
                'options': [
                    {'value': 'adventure', 'label': '🏔️ Adventure'},
                    {'value': 'food', 'label': '🍽️ Food & Dining'},
                    {'value': 'culture', 'label': '🏛️ Culture & Heritage'},
                    {'value': 'relaxation', 'label': '🧘 Relaxation'},
                    {'value': 'shopping', 'label': '🛍️ Shopping'},
                    {'value': 'nature', 'label': '🌳 Nature & Wildlife'},
                    {'value': 'nightlife', 'label': '🎉 Nightlife'},
                    {'value': 'sports', 'label': '⚽ Sports & Activities'},
                    {'value': 'photography', 'label': '📸 Photography'},
                    {'value': 'history', 'label': '📚 Historical Sites'}
                ],
                'required': False
            })
        
        if missing_params:
            return True, {
                'type': 'form',
                'title': '✈️ Trip Planning Details',
                'description': 'Please provide the following details to help me plan your perfect trip:',
                'fields': missing_params,
                'original_query': query
            }
    
    # Check for selection requests (e.g., "which option would you prefer?")
    if any(phrase in response_lower for phrase in ['which', 'choose', 'select', 'pick', 'option']):
        # Try to extract options from bullet points or numbered lists
        lines = response_text.split('\n')
        options = []
        for line in lines:
            # Match numbered lists: "1. Option" or "1) Option"
            match = re.match(r'^(\d+)[.)]\s+(.+)$', line.strip())
            if match:
                options.append({
                    'value': match.group(1),
                    'label': match.group(2).strip()
                })
            # Match bullet points: "- Option" or "• Option"
            elif line.strip().startswith(('-', '•', '*')):
                option_text = line.strip()[1:].strip()
                if option_text:
                    options.append({
                        'value': str(len(options) + 1),
                        'label': option_text
                    })
        
        if len(options) >= 2:
            return True, {
                'type': 'selection',
                'title': '🎯 Make Your Selection',
                'description': 'Please choose one of the following options:',
                'options': options,
                'field_name': 'user_selection',
                'original_query': query
            }
    
    return False, None

@app.route('/')
def index():
    """Render the main chat interface."""
    # Initialize a new session ID if not exists
    if 'session_id' not in session:
        session['session_id'] = secrets.token_hex(16)
    return render_template('chatbot.html')

@app.route('/health')
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'chatbot_initialized': chatbot_manager is not None
    })

@app.route('/chat', methods=['POST'])
def chat():
    """Handle chat messages from the user."""
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({'error': 'Message cannot be empty'}), 400
        
        # Get session ID
        session_id = session.get('session_id', 'default')
        
        # Clear previous thinking logs for this session
        thinking_logs[session_id] = []
        
        # Get chatbot manager
        manager = get_chatbot_manager()
        
        # Create log callback for this session
        def session_log_callback(msg):
            log_thinking(session_id, msg)
        
        # Log initialization
        log_thinking(session_id, "🔍 Analyzing your request...")
        
        # Initialize chatbot for this session if needed
        is_initialized = run_async(manager.is_initialized(session_id))
        if not is_initialized:
            log_thinking(session_id, "⚙️ Initializing AI agents...")
            run_async(manager.initialize_chatbot(session_id, log_callback=session_log_callback))
            log_thinking(session_id, "✅ All agents ready")
        else:
            # Update the log callback for existing session
            if session_id in manager.sessions:
                manager.sessions[session_id].log_callback = session_log_callback
        
        # Log orchestration start
        log_thinking(session_id, "🤖 Orchestrator deciding which agents to consult...")
        
        # Get response from orchestrator
        response = run_async(manager.send_message(session_id, user_message))
        
        log_thinking(session_id, "✨ Response generated successfully")
        
        return jsonify({
            'response': response,
            'thinking': thinking_logs.get(session_id, []),
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"Error in chat endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': f'An error occurred: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/chat_stream', methods=['POST'])
def chat_stream():
    """Handle chat messages with real-time streaming of agent activity."""
    data = request.get_json()
    user_message = data.get('message', '').strip()
    
    if not user_message:
        return jsonify({'error': 'Message cannot be empty'}), 400
    
    # Get session ID
    session_id = session.get('session_id', 'default')
    
    def generate():
        import queue
        
        try:
            # Create a queue for this session's streaming
            streaming_queues[session_id] = queue.Queue()
            
            # Clear previous thinking logs
            thinking_logs[session_id] = []
            
            # Get chatbot manager
            manager = get_chatbot_manager()
            
            # Create log callback for this session
            def session_log_callback(msg):
                log_thinking(session_id, msg)
            
            # Log initialization
            log_thinking(session_id, "🔍 Analyzing your request...")
            yield f"data: {json.dumps({'type': 'log', 'message': '🔍 Analyzing your request...'})}\n\n"
            
            # Initialize chatbot for this session if needed
            is_initialized = run_async(manager.is_initialized(session_id))
            if not is_initialized:
                log_thinking(session_id, "⚙️ Initializing AI agents...")
                yield f"data: {json.dumps({'type': 'log', 'message': '⚙️ Initializing AI agents...'})}\n\n"
                
                run_async(manager.initialize_chatbot(session_id, log_callback=session_log_callback))
                
                log_thinking(session_id, "✅ All agents ready")
                yield f"data: {json.dumps({'type': 'log', 'message': '✅ All agents ready'})}\n\n"
            else:
                # Update the log callback for existing session
                if session_id in manager.sessions:
                    manager.sessions[session_id].log_callback = session_log_callback
            
            # Log orchestration start
            log_thinking(session_id, "🤖 Orchestrator deciding which agents to consult...")
            yield f"data: {json.dumps({'type': 'log', 'message': '🤖 Orchestrator deciding which agents to consult...'})}\n\n"
            
            # Start async task in background thread
            import concurrent.futures
            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            
            def process_message():
                return run_async(manager.send_message(session_id, user_message))
            
            future = executor.submit(process_message)
            
            # Stream logs as they come in
            while not future.done():
                try:
                    log_entry = streaming_queues[session_id].get(timeout=0.1)
                    yield f"data: {json.dumps({'type': 'log', 'message': log_entry['message']})}\n\n"
                except queue.Empty:
                    continue
            
            # Drain any remaining logs
            while not streaming_queues[session_id].empty():
                try:
                    log_entry = streaming_queues[session_id].get_nowait()
                    yield f"data: {json.dumps({'type': 'log', 'message': log_entry['message']})}\n\n"
                except queue.Empty:
                    break
            
            # Get the final response
            response = future.result()
            
            log_thinking(session_id, "✨ Response generated successfully")
            yield f"data: {json.dumps({'type': 'log', 'message': '✨ Response generated successfully'})}\n\n"
            
            # Check if response needs user input (interactive form)
            needs_input, form_data = detect_missing_parameters(response, user_message)
            
            if needs_input:
                # Store context for when user submits the form
                conversation_context[session_id] = {
                    'original_query': user_message,
                    'partial_response': response,
                    'form_data': form_data,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Send form request instead of final response
                yield f"data: {json.dumps({'type': 'form', 'form_data': form_data, 'message': response})}\n\n"
            else:
                # Send the final response
                yield f"data: {json.dumps({'type': 'response', 'message': response})}\n\n"
            
            yield "data: {\"type\": \"done\"}\n\n"
            
        except Exception as e:
            print(f"Error in chat_stream endpoint: {str(e)}")
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
        
        finally:
            # Clean up the queue
            if session_id in streaming_queues:
                del streaming_queues[session_id]
    
    return Response(generate(), mimetype='text/event-stream', headers={
        'Cache-Control': 'no-cache',
        'X-Accel-Buffering': 'no'
    })

@app.route('/submit_form', methods=['POST'])
def submit_form():
    """Handle form submission and continue the conversation with provided parameters."""
    try:
        data = request.get_json()
        form_data = data.get('form_data', {})
        
        # Get session ID
        session_id = session.get('session_id', 'default')
        
        # Get stored context
        if session_id not in conversation_context:
            return jsonify({'error': 'Session context not found'}), 400
        
        context = conversation_context[session_id]
        original_query = context['original_query']
        
        # Build enhanced query with form data
        enhanced_query = original_query + "\n\nUser provided the following details:\n"
        
        for key, value in form_data.items():
            # Handle preferences (comes as comma-separated string from frontend)
            if key == 'preferences':
                if isinstance(value, str) and value:
                    enhanced_query += f"- Preferences: {value}\n"
                elif isinstance(value, list):
                    enhanced_query += f"- Preferences: {', '.join(value)}\n"
            elif key == 'location':
                enhanced_query += f"- Destination: {value}\n"
            elif key == 'start_date':
                enhanced_query += f"- Start Date: {value}\n"
            elif key == 'end_date':
                enhanced_query += f"- End Date: {value}\n"
            elif key == 'num_people':
                enhanced_query += f"- Number of People: {value}\n"
            elif key == 'budget_per_person':
                enhanced_query += f"- Budget per Person: ${value}\n"
            elif key == 'user_selection':
                enhanced_query += f"- Selected Option: {value}\n"
        
        # Clear the context
        del conversation_context[session_id]
        
        # Return the enhanced query for streaming
        return jsonify({
            'status': 'success',
            'enhanced_query': enhanced_query
        })
        
    except Exception as e:
        print(f"Error in submit_form endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': f'An error occurred: {str(e)}'
        }), 500

@app.route('/reset', methods=['POST'])
def reset():
    """Reset the chat session."""
    try:
        session_id = session.get('session_id', 'default')
        manager = get_chatbot_manager()
        
        # Clear thinking logs for this session
        if session_id in thinking_logs:
            del thinking_logs[session_id]
        
        # Reset session
        run_async(manager.reset_session(session_id))
        
        # Create new session ID
        new_session_id = secrets.token_hex(16)
        session['session_id'] = new_session_id
        
        return jsonify({
            'status': 'success',
            'message': 'Chat session reset successfully',
            'new_session_id': new_session_id,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"Error in reset endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': f'An error occurred: {str(e)}',
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/info')
def info():
    """Get information about available agents."""
    return jsonify({
        'agents': [
            {
                'name': 'Team Agent',
                'description': 'Manages employee, team, and organizational structure queries using Neo4j graph database.',
                'capabilities': ['Employee lookup', 'Team structure', 'Skills management', 'Project assignments']
            },
            {
                'name': 'Food Agent',
                'description': 'Handles food preferences, dietary restrictions, and venue recommendations using PostgreSQL.',
                'capabilities': ['Food preferences', 'Dietary restrictions', 'Menu recommendations', 'Venue search']
            },
            {
                'name': 'Travel Agent',
                'description': 'Provides travel planning, destination recommendations, and weather forecasts.',
                'capabilities': ['Trip planning', 'Weather forecasts', 'Destination recommendations', 'Country information']
            },
            {
                'name': 'Analytics Agent',
                'description': 'Analyzes system logs, user activity, and provides insights using VictoriaLogs.',
                'capabilities': ['User activity tracking', 'System metrics', 'Restaurant recommendations', 'Trend analysis']
            }
        ],
        'model': 'gemini-2.0-flash',
        'architecture': 'Agent-to-Agent (A2A) with MCP tools'
    })

if __name__ == '__main__':
    print("=" * 80)
    print("🚀 A2A Chatbot Web Application")
    print("=" * 80)
    print("\n📋 Available Agents:")
    print("  1. Team Agent - Employee & Organization Management (Neo4j)")
    print("  2. Food Agent - Food Preferences & Dietary Restrictions (PostgreSQL)")
    print("  3. Travel Agent - Trip Planning & Recommendations")
    print("  4. Analytics Agent - System Logs & Insights (VictoriaLogs)")
    print("\n🌐 Server starting at: http://localhost:5001")
    print("=" * 80)
    print()
    
    app.run(host='0.0.0.0', port=5001, debug=True)
