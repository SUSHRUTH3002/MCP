# VictoriaLogs Integration Summary

## Overview
VictoriaLogs has been successfully integrated into the Trip Planner MCP system to provide analytics and insights through time-series log data. This complements the existing PostgreSQL (food data) and Neo4j (employee data) databases.

## What Was Created

### 1. Database Configuration
**File**: `docker-compose.yml`
- Added `victorialogs` service using `victoriametrics/victoria-logs:latest` image
- Exposed port 9428 for HTTP API
- Created persistent volume `victorialogs_data` for log storage
- Connected to existing `trip_network`

### 2. Data Initialization Script
**File**: `data/victorialogs_init.py`
- Python script to populate VictoriaLogs with 30 days of realistic data
- Generates ~2,000+ log entries across multiple categories:
  - **User Activity Logs**: User searches, queries, and interactions
  - **Trip Recommendation Logs**: Destinations, preferences, traveler counts, budgets
  - **Weather API Logs**: API calls, response times, success/failure rates
  - **Database Query Logs**: Neo4j and Postgres query performance
  - **System Performance Metrics**: Hourly metrics (CPU, memory, requests, errors)
  - **Collaboration Events**: Team activities, trip planning, food orders
  - **Error Logs**: System errors and warnings with stack traces

### 3. MCP Server Tool
**File**: `src/mcp_server.py`
- Added `query_victorialogs` tool for querying log data
- Supports LogsQL query language
- Parameters:
  - `query`: LogsQL query string (e.g., `log_type:user_activity`)
  - `start_time`: Optional start timestamp
  - `end_time`: Optional end timestamp
  - `limit`: Maximum results (default: 100)
- Returns JSON with matching log entries

### 4. Analytics Agent
**File**: `src/a2a_chatbot.py`
- Added **Analytics Agent** as the 4th specialized agent
- Has access to `query_victorialogs` tool
- Responsibilities:
  - Construct LogsQL queries based on user requests
  - Parse and analyze log data
  - Provide insights on user behavior, system performance, and trends
  - Identify patterns and anomalies
- System instruction includes:
  - Log types available
  - Common query patterns
  - Strategy for analyzing data
  - How to present insights

### 5. Orchestrator Updates
**File**: `src/a2a_chatbot.py`
- Updated Orchestrator to include `ask_analytics_agent` tool
- Added example workflows for analytics queries
- Integrated analytics with other agents for comprehensive responses

### 6. Documentation
**Files**:
- `VICTORIALOGS_GUIDE.md`: Complete guide (2,500+ words) covering:
  - What data is stored
  - Setup instructions
  - Usage examples
  - LogsQL query syntax
  - Architecture and data flow
  - Use cases
  - Troubleshooting
  - Future enhancements

- `README.md`: Updated to mention:
  - VictoriaLogs in setup instructions
  - Analytics Agent in architecture
  - Analytics query examples
  - Link to VictoriaLogs guide

### 7. Dependencies
**File**: `requirements.txt`
- Added `requests` library for HTTP calls to VictoriaLogs API

## Data Schema in VictoriaLogs

Each log entry contains:
- `_time`: ISO timestamp
- `level`: info, warning, error
- `service`: Which agent/component generated the log
- `log_type`: Category of log (user_activity, trip_recommendation, etc.)
- Additional fields specific to log type

### Log Types

1. **user_activity**
   - user_email, user_name
   - action (search_team, search_food, search_trip, plan_trip)
   - query, duration_ms, success

2. **trip_recommendation**
   - destination_city, destination_country
   - num_travelers, preferences
   - trip_duration_days, budget_per_person
   - weather_fetched, recommendations_generated
   - processing_time_ms

3. **weather_api_call**
   - location, api_endpoint
   - response_time_ms, status_code
   - success, forecasts_returned
   - error_message (if failed)

4. **database_query**
   - database (neo4j/postgres)
   - query_type (cypher/sql)
   - query, duration_ms
   - records_returned, success

5. **system_metrics**
   - metric_type: performance
   - requests_handled, avg_response_time_ms
   - error_rate_percent, cpu_usage_percent
   - memory_usage_mb, active_sessions

6. **collaboration_event**
   - event_type, description
   - team_name, participants, organizer

7. **error**
   - message, stack_trace

## How It Works

### Data Flow
```
User Query → Orchestrator → Analytics Agent → query_victorialogs tool → VictoriaLogs API → Log Data
```

### Example Workflow
User: "What are the most popular trip destinations?"

1. Orchestrator receives query
2. Orchestrator calls `ask_analytics_agent("Show most popular destinations")`
3. Analytics Agent constructs LogsQL query: `log_type:trip_recommendation`
4. Analytics Agent calls `query_victorialogs` tool
5. Tool queries VictoriaLogs HTTP API
6. Returns JSON with all trip logs
7. Analytics Agent analyzes destination_city field frequency
8. Analytics Agent presents results: "Top destinations: Goa (45), Paris (32), Mumbai (28)..."
9. Orchestrator returns final response to user

## Use Cases

### 1. User Behavior Analysis
"Show me Alice's recent searches"
- Track individual user activity
- Understand search patterns
- Identify user preferences

### 2. System Performance Monitoring
"How is the system performing today?"
- Monitor response times
- Track error rates
- Identify bottlenecks

### 3. Trip Planning Trends
"What destinations are trending?"
- Analyze popular destinations
- Identify preference patterns
- Guide corporate trip planning

### 4. Error Tracking
"Show me recent system errors"
- Monitor failures
- Debug issues
- Proactive maintenance

### 5. API Usage Analytics
"Which cities do we check weather for most?"
- Track API usage
- Optimize API calls
- Cost management

### 6. Team Collaboration Insights
"What team events were planned this month?"
- Track team activities
- Measure collaboration
- Planning insights

## Benefits

1. **Historical Context**: 30+ days of activity and trends
2. **Performance Insights**: Monitor and optimize system
3. **User Analytics**: Understand behavior patterns
4. **Debugging**: Full error context and stack traces
5. **Business Intelligence**: Data-driven decision making
6. **Audit Trail**: Complete activity history
7. **Scalability**: Handles millions of logs efficiently

## Integration with Existing Data

VictoriaLogs complements the existing databases:

- **PostgreSQL**: Structured food/trip data → Referenced in logs
- **Neo4j**: Employee relationships → Referenced in logs via email
- **VictoriaLogs**: Time-series activity logs → Links to both via email/IDs

Example combined query:
"Get Sarah's team members, their food preferences, and their recent trip searches"
1. Team Agent → Neo4j: Get team members
2. Food Agent → Postgres: Get food preferences
3. Analytics Agent → VictoriaLogs: Get search history
4. Orchestrator combines all data for comprehensive response

## Setup Steps (Quick Start)

1. Start VictoriaLogs:
   ```bash
   docker-compose up -d victorialogs
   ```

2. Initialize data:
   ```bash
   python data/victorialogs_init.py
   ```

3. Run chatbot:
   ```bash
   python src/a2a_chatbot.py
   ```

4. Try analytics queries:
   - "What are the most popular destinations?"
   - "Show me Alice's activity"
   - "How is the system performing?"

## Technical Details

### VictoriaLogs Configuration
- **Image**: victoriametrics/victoria-logs:latest
- **Port**: 9428
- **Storage**: /victoria-logs-data (persistent volume)
- **API**: HTTP REST API with LogsQL support

### Query API Endpoint
```
GET http://localhost:9428/select/logsql/query
Parameters:
  - query: LogsQL query string
  - limit: Max results
  - start: Start timestamp (optional)
  - end: End timestamp (optional)
```

### Insert API Endpoint
```
POST http://localhost:9428/insert/jsonline
Content-Type: application/x-ndjson
Body: Newline-delimited JSON logs
```

## Future Enhancements

1. **Real-time Logging**: Automatically log all agent interactions
2. **Dashboard**: Web-based analytics interface
3. **Alerts**: Configure alerts for errors and anomalies
4. **ML Analytics**: Predictive insights using machine learning
5. **Export**: Export capabilities for reports
6. **Retention**: Configure log retention policies

## Summary

VictoriaLogs successfully integrated as the third data store in the Trip Planner system:
- ✅ Docker container configured and ready
- ✅ 2,000+ sample logs covering 30 days
- ✅ MCP tool for querying logs
- ✅ Analytics Agent with LogsQL expertise
- ✅ Orchestrator integration
- ✅ Comprehensive documentation
- ✅ Example queries and use cases

The system now provides complete data coverage:
- **Neo4j**: WHO (employees, teams, skills)
- **Postgres**: WHAT (food, preferences, trips)
- **VictoriaLogs**: WHEN & HOW (activity, performance, trends)
