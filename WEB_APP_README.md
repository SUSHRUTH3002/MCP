# A2A Chatbot Web Application

A web-based interface for the Agent-to-Agent (A2A) Trip Planner chatbot system.

## Overview

This web application provides a modern, interactive chat interface for the A2A chatbot system that coordinates multiple specialized AI agents:

- **Team Agent**: Manages employee, team, and organizational structure queries (Neo4j)
- **Food Agent**: Handles food preferences, dietary restrictions, and venue recommendations (PostgreSQL)
- **Travel Agent**: Provides trip planning, destination recommendations, and weather forecasts
- **Analytics Agent**: Analyzes system logs, user activity, and provides insights (VictoriaLogs)

## Architecture

### Files Structure

```
MCP/
├── src/
│   ├── a2a_chatbot.py          # CLI version (original)
│   ├── a2a_chatbot_core.py     # Core chatbot logic (shared)
│   ├── web_chatbot.py          # Flask web application
│   └── mcp_server.py           # MCP server with tools
├── templates/
│   └── chatbot.html            # Chat interface UI
└── requirements.txt            # Python dependencies
```

### Components

1. **a2a_chatbot_core.py**: Contains the core chatbot logic
   - `Agent`: Individual AI agent with specialized capabilities
   - `ChatbotSession`: Manages a single chat session with all agents
   - `ChatbotManager`: Manages multiple concurrent chat sessions

2. **web_chatbot.py**: Flask web application
   - `/`: Main chat interface
   - `/chat`: POST endpoint for sending messages
   - `/reset`: POST endpoint for resetting chat session
   - `/health`: Health check endpoint
   - `/info`: Agent information endpoint

3. **chatbot.html**: Modern chat UI
   - Responsive design with gradient theme
   - Real-time message display
   - Typing indicators
   - Session reset functionality

## Installation

1. Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

2. Set up environment variables in `.env`:
```bash
GOOGLE_API_KEY=your_gemini_api_key
OPENWEATHER_API_KEY=your_weather_api_key  # Optional
```

3. Make sure Docker services are running:
```bash
docker-compose up -d
```

## Usage

### Web Application

1. Start the web server:
```bash
python src/web_chatbot.py
```

2. Open your browser and navigate to:
```
http://localhost:5001
```

3. Start chatting! Try these example queries:
   - "Who is in Alpha Team?"
   - "What are the dietary restrictions of Sarah's team?"
   - "Plan a trip to Paris for 4 people"
   - "What are the most popular destinations?"
   - "Show me vegetarian restaurants in Goa"

### CLI Version

To use the command-line version:
```bash
python src/a2a_chatbot.py
```

## Features

### Web Interface
- ✨ Modern, responsive UI with gradient design
- 💬 Real-time chat with typing indicators
- 🔄 Session management with reset functionality
- 📱 Mobile-friendly responsive layout
- 🎨 Smooth animations and transitions
- 🚀 Fast and efficient message handling

### Agent Capabilities
- **Team Management**: Query employee data, team structure, skills, and projects
- **Food Preferences**: Dietary restrictions, allergens, cuisine preferences
- **Trip Planning**: Destination recommendations with real-time weather
- **Analytics**: System logs, user activity, restaurant recommendations

### Technical Features
- Asynchronous processing with `asyncio`
- Session-based chat management
- Multiple concurrent user support
- Error handling and recovery
- Health monitoring endpoints

## API Endpoints

### GET /
Returns the main chat interface HTML page.

### POST /chat
Send a message to the chatbot.

**Request:**
```json
{
  "message": "Plan a trip to Paris"
}
```

**Response:**
```json
{
  "response": "Here's a comprehensive trip plan for Paris...",
  "timestamp": "2025-11-25T10:30:00"
}
```

### POST /reset
Reset the current chat session.

**Response:**
```json
{
  "status": "success",
  "message": "Chat session reset successfully",
  "timestamp": "2025-11-25T10:30:00"
}
```

### GET /health
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-25T10:30:00",
  "chatbot_initialized": true
}
```

### GET /info
Get information about available agents.

**Response:**
```json
{
  "agents": [
    {
      "name": "Team Agent",
      "description": "Manages employee, team, and organizational structure...",
      "capabilities": ["Employee lookup", "Team structure", ...]
    },
    ...
  ],
  "model": "gemini-2.0-flash",
  "architecture": "Agent-to-Agent (A2A) with MCP tools"
}
```

## Configuration

### Port Configuration
The web server runs on port 5001 by default. To change the port, modify `web_chatbot.py`:
```python
app.run(host='0.0.0.0', port=YOUR_PORT, debug=True)
```

### Session Management
Sessions are managed using Flask's session system with secure tokens. Each user gets a unique session ID stored in a secure cookie.

## Troubleshooting

### Common Issues

1. **Port already in use**
   - Change the port in `web_chatbot.py`
   - Or stop the process using the port: `lsof -ti:5001 | xargs kill -9`

2. **GOOGLE_API_KEY not found**
   - Ensure `.env` file exists with `GOOGLE_API_KEY=your_key`
   - Restart the application after setting the key

3. **Database connection errors**
   - Ensure Docker containers are running: `docker-compose ps`
   - Restart containers: `docker-compose restart`

4. **Import errors**
   - Ensure all dependencies are installed: `pip install -r requirements.txt`
   - Check Python version (3.8+ required)

## Development

### Adding New Features

1. **Add new agent capabilities**: Modify agent system instructions in `a2a_chatbot_core.py`
2. **Add new endpoints**: Add routes in `web_chatbot.py`
3. **Modify UI**: Update `templates/chatbot.html`

### Running in Production

For production deployment:

1. Disable debug mode:
```python
app.run(host='0.0.0.0', port=5001, debug=False)
```

2. Use a production WSGI server (e.g., Gunicorn):
```bash
gunicorn -w 4 -b 0.0.0.0:5001 src.web_chatbot:app
```

3. Set up proper logging and monitoring
4. Use environment variables for sensitive data
5. Set up HTTPS with proper SSL certificates

## License

This project is part of the MCP (Model Context Protocol) demonstration system.

## Support

For issues or questions, please refer to the main project documentation or open an issue in the repository.
