# Trip Planner MCP PoC

This is a Proof of Concept for a Trip Planner application using the Model Context Protocol (MCP), Postgres, and Neo4j. It demonstrates how an Orchestrator Agent can coordinate with specialized agents (Team, Food, Travel) to answer complex queries.

## Prerequisites

1.  **Docker Desktop**: Ensure Docker is installed and running.
2.  **Python 3.10+**: Ensure Python is installed.

## Setup

1.  **Start the Databases**:
    Open a terminal in this folder and run:
    ```bash
    docker-compose up -d
    ```
    This will start:
    - Postgres (port 5432) - Food preferences and trip data
    - Neo4j (ports 7474, 7687) - Employee organizational graph
    - VictoriaLogs (port 9428) - System logs and analytics

2.  **Create Virtual Environment**:
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # Mac/Linux
    # source venv/bin/activate
    ```

3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment Variables**:
    Copy `.env.example` to `.env` and add your API keys:
    ```bash
    # Windows
    copy .env.example .env
    # Mac/Linux
    # cp .env.example .env
    ```
    Edit `.env` and add:
    - `GOOGLE_API_KEY`: Get from https://makersuite.google.com/app/apikey
    - `OPENWEATHER_API_KEY`: Get from https://openweathermap.org/api (free tier)

5.  **Seed Neo4j Data**:
    The Postgres data is seeded automatically. For Neo4j, run this script once:
    ```bash
    python src/db_utils.py
    ```

6.  **Seed VictoriaLogs Data (Optional)**:
    Populate VictoriaLogs with 30 days of historical system logs:
    ```bash
    python data/victorialogs_init.py
    ```

## Running the Application

### Option 1: Test Trip Recommendations Tool
Test the new trip recommendations tool with real-time weather data:
```bash
python test_trip_recommendations.py
```

### Option 2: Orchestrator (Simulated)
Run the hardcoded orchestrator to see the agent workflow without an API key:
```bash
python src/orchestrator.py
```

### Option 3: Chatbot (Single Agent)
Run the interactive chatbot (requires Google API Key):

1.  Create a `.env` file in the root folder:
    ```
    GOOGLE_API_KEY=your-gemini-api-key
    OPENWEATHER_API_KEY=your-openweather-api-key
    ```
    Get free OpenWeather API key from: https://openweathermap.org/api (1000 calls/day free)
    
2.  Run the chatbot:
    ```bash
    python src/chatbot.py
    ```

### Option 4: A2A Chatbot (Multi-Agent System) ✨ **RECOMMENDED**
Run the advanced multi-agent system where an Orchestrator coordinates with specialized Team, Food, and Travel agents:

1.  Ensure `.env` has your `GOOGLE_API_KEY` and `OPENWEATHER_API_KEY`.
2.  Run the A2A chatbot:
    ```bash
    python src/a2a_chatbot.py
    ```
    
**Features:**
- 🤖 **Intelligent Agent Orchestration**: Automatically routes queries to specialized agents (Team, Food, Travel)
- 💬 **Conversational Context**: Maintains chat history across sessions (`chat_history.json`)
- 🔄 **Parallel Processing**: Multiple agents work together to provide comprehensive responses
- 🎯 **Smart Query Understanding**: Uses Gemini AI to analyze and decompose complex travel planning requests
- 🌐 **Full MCP Integration**: Seamless access to Neo4j, Postgres, Weather API, and Country Info API

The A2A chatbot is **fully functional** and provides the most advanced trip planning experience with multi-agent collaboration.

### Option 5: Web Application 🌐 **NEW & INTERACTIVE**
Run the beautiful web interface with real-time agent visualization:

1.  Ensure all services are running: `docker-compose up -d`
2.  Ensure `.env` has your API keys
3.  Start the web server:
    ```bash
    python src/web_app.py
    ```
4.  Open browser to: `http://localhost:5000`

**Features:**
- 🎨 **Modern UI**: Beautiful dark-themed chat interface
- ⚡ **Real-time Updates**: Watch agents work and see tool calls live
- 📊 **Progress Visualization**: See decision-making process unfold
- 💡 **Quick Suggestions**: Pre-built queries to get started
- 📱 **Responsive Design**: Works on desktop, tablet, and mobile
- 🔄 **Message History**: All conversations persist in the session

See `WEB_APP_GUIDE.md` for detailed documentation.

### Option 6: A2A Web Chatbot 💬 **NEWEST & BEST**
Beautiful web interface for the multi-agent A2A chatbot system:

1.  Ensure all services are running: `docker-compose up -d`
2.  Ensure `.env` has your API keys
3.  Start the web server (easy way):
    ```bash
    ./start_web_app.sh
    ```
    Or manually:
    ```bash
    python src/web_chatbot.py
    ```
4.  Open browser to: `http://localhost:5001`

**Features:**
- 🎨 **Beautiful Gradient UI**: Modern purple-themed chat interface
- 👥 **Agent Badges**: See all 4 agents (Team, Food, Travel, Analytics) in action
- 💬 **Real-time Chat**: Smooth message flow with typing indicators
- 🔄 **Session Management**: Reset conversations anytime
- 📱 **Fully Responsive**: Perfect on any device
- ⚡ **Fast & Async**: Handles multiple users simultaneously
- 🔒 **Secure Sessions**: Each user gets their own isolated chat session
- 🎯 **Example Queries**: Built-in suggestions to get started

**What's Different from Option 5?**
- Lighter, faster, more focused on chat experience
- Based on the advanced A2A multi-agent system
- Cleaner, more intuitive interface
- Better for actual trip planning conversations

See `WEB_APP_README.md` and `WEB_APP_IMPLEMENTATION.md` for complete documentation.

## How it Works

### Core Components

1.  **`src/mcp_server.py`**: The MCP Server exposing multiple tools:
    *   `run_cypher_query`: Execute raw Cypher queries against Neo4j (employee org graph).
    *   `run_sql_query`: Execute raw SQL queries against Postgres (food preferences, trip data).
    *   `get_trip_recommendations`: Get comprehensive travel recommendations with real-time weather data, customizable preferences, dates, group size, and budget.
    *   `get_country_info`: Get country information (currency, languages) from RestCountries API.
    *   `query_victorialogs`: Query system logs and analytics from VictoriaLogs.

2.  **`src/orchestrator.py`**: Basic orchestrator with simulated agent workflow (no API key needed).

3.  **`src/a2a_chatbot.py`**: **Advanced Multi-Agent System** ✨
    *   **Orchestrator Agent**: Analyzes user queries and coordinates specialized agents
    *   **Team Agent**: Handles employee data queries using Neo4j graph database
    *   **Food Agent**: Manages food preferences and dietary requirements from Postgres
    *   **Travel Agent**: Provides comprehensive trip planning with weather and location data
    *   **Analytics Agent**: Queries system logs and provides insights from VictoriaLogs
    *   **Intelligent Routing**: Uses Gemini AI to determine which agents are needed for each query
    *   **Context Aware**: Maintains conversation history and builds on previous interactions
    *   **Parallel Execution**: Multiple agents can work simultaneously for complex queries

4.  **`src/chatbot.py`**: Single-agent chatbot for basic interactions.

## Project Structure

*   `docker-compose.yml`: Database configuration.
*   `data/`: Initialization scripts for databases.
*   `src/`: Source code.
    *   `mcp_server.py`: The MCP tool provider with database query tools.
    *   `orchestrator.py`: Basic orchestrator with simulated workflow.
    *   `db_utils.py`: Database connection helpers.
    *   **`a2a_chatbot.py`**: **Advanced multi-agent chatbot system** ✨ (Fully functional)
    *   **`web_app.py`**: **Web application with interactive UI** 🌐 (NEW!)
    *   `chatbot.py`: Single-agent chatbot for basic use.
*   `test_trip_recommendations.py`: Test script for trip recommendations tool.
*   `TRIP_RECOMMENDATIONS_GUIDE.md`: Comprehensive guide for using trip recommendations.
*   `VICTORIALOGS_GUIDE.md`: Complete guide for VictoriaLogs integration and analytics.
*   `WEB_APP_GUIDE.md`: Complete guide for the web application with screenshots and examples.
*   `ARCHITECTURE.md`: Detailed system architecture documentation.
*   `AGENT_UPDATES.md`: Agent implementation updates and changes.
*   `.env.example`: Template for environment variables.

## New Features

### 🌦️ Real-Time Weather Integration
The `get_trip_recommendations` tool now fetches live weather data from OpenWeatherMap API:
- Current conditions and 5-day forecast
- Temperature, humidity, wind speed
- Weather-based packing tips
- Automatic location geocoding

### 🎯 Smart Trip Planning
- **Customizable Preferences**: adventure, food, culture, relaxation, shopping, nature
- **Group Travel Support**: Tips for traveling with multiple people
- **Budget-Aware**: Recommendations based on budget constraints
- **Date Flexibility**: Auto-defaults to upcoming weekend if dates not specified
- **External Resources**: Links to TripAdvisor, Google Maps, Booking.com, WikiTravel

### 📊 Example Queries You Can Try (A2A Chatbot)

1. **Basic Trip**: "Plan a weekend trip to Paris"
2. **Detailed Planning**: "Plan a 5-day adventure trip to Udaipur from 2025-12-20 to 2025-12-25 for 4 people with preferences: adventure, nature, food. Budget is 5000 INR per person"
3. **Group Trip**: "We are 8 friends planning a relaxation and shopping trip to Bali"
4. **Team Outing**: "Get my team members and plan a 3-day team outing to Goa considering everyone's food preferences"
5. **Multi-Agent Query**: "Who are the employees under Bob Chen and what are their food preferences? Plan a team dinner in San Francisco"
6. **Complex Planning**: "I want to organize a corporate retreat to Jaipur for 15 people next month with cultural activities"
7. **Analytics**: "What are the most popular trip destinations in the last month?"
8. **User Activity**: "Show me Alice Johnson's recent activity"
9. **System Health**: "How is the system performing today?"
10. **Trends**: "What trip preferences are most common?"

### 🔧 Advanced Database Queries
- **`run_cypher_query`**: Execute raw Cypher queries for complex Neo4j graph traversals
- **`run_sql_query`**: Execute raw SQL queries for flexible Postgres data retrieval
- Full schema documentation in tool descriptions

For detailed usage instructions, see `TRIP_RECOMMENDATIONS_GUIDE.md`.
