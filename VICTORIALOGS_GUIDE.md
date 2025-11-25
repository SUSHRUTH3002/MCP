# VictoriaLogs Integration Guide

## Overview

VictoriaLogs has been integrated into the Trip Planner system to provide analytics and insights through historical log data. This complements the existing data stores:

- **PostgreSQL**: Food preferences, dietary restrictions, venues, and trip bookings
- **Neo4j**: Employee organizational structure, teams, skills, and projects
- **VictoriaLogs**: System logs, user activity, trip trends, and performance metrics

## What Data is Stored in VictoriaLogs?

VictoriaLogs contains time-series log data about the trip planning system:

### 1. User Activity Logs
- User searches and queries
- Trip planning requests
- Query durations and success rates
- User email and actions performed

### 2. Trip Recommendation Logs
- Destinations being planned
- Number of travelers
- User preferences (adventure, food, culture, etc.)
- Trip durations and budgets
- Weather data fetched
- Number of recommendations generated

### 3. Weather API Logs
- Weather API calls for different cities
- Response times and success rates
- API errors and failures
- Number of forecasts returned

### 4. Database Query Logs
- Neo4j Cypher queries executed
- PostgreSQL SQL queries executed
- Query performance metrics
- Number of records returned

### 5. System Performance Metrics
- Requests handled per hour
- Average response times
- Error rates
- CPU and memory usage
- Active user sessions

### 6. Team Collaboration Events
- Team trip planning activities
- Food orders and preferences updates
- Meeting scheduling
- Team building events

### 7. Error and Warning Logs
- System errors with stack traces
- Database connection issues
- API failures and timeouts
- Data validation warnings

## Setup Instructions

### 1. Start VictoriaLogs Container

The VictoriaLogs service is already configured in `docker-compose.yml`:

```bash
docker-compose up -d victorialogs
```

Verify it's running:
```bash
docker ps | grep victorialogs
```

VictoriaLogs will be accessible at:
- HTTP API: `http://localhost:9428`

### 2. Initialize Sample Data

Run the data initialization script to populate VictoriaLogs with 30 days of historical data:

```bash
# From the project root directory
python data/victorialogs_init.py
```

This will generate and insert:
- ~300 user activity logs
- ~100 trip recommendation logs
- ~150 weather API logs
- ~500 database query logs
- ~720 system performance metrics (hourly)
- ~60 collaboration events
- ~100 error/warning logs

**Total: ~2,000+ log entries covering 30 days**

### 3. Install Dependencies

If you haven't already:

```bash
pip install -r requirements.txt
```

The `requests` library is needed for the VictoriaLogs initialization script.

## Using VictoriaLogs in the Chatbot

The **Analytics Agent** has been added to the A2A chatbot system with access to VictoriaLogs via the `query_victorialogs` tool.

### Example Queries

Start the chatbot:
```bash
python src/a2a_chatbot.py
```

#### 1. User Activity Analysis
```
You: Show me Alice Johnson's recent activity
```
The Analytics Agent will query logs filtered by Alice's email and show her searches, trip plans, and interactions.

#### 2. Popular Destinations
```
You: What are the most popular trip destinations?
```
The Analytics Agent will analyze trip recommendation logs and show destination statistics.

#### 3. System Health
```
You: How is the system performing today?
```
The Analytics Agent will query system metrics logs and report on performance, errors, and resource usage.

#### 4. Trip Planning Trends
```
You: What trip preferences are most common?
```
The Analytics Agent will analyze trip recommendation logs to identify preference trends.

#### 5. Error Analysis
```
You: Show me recent errors in the system
```
The Analytics Agent will query error-level logs and summarize issues.

#### 6. Weather API Usage
```
You: Which cities have we checked weather for most?
```
The Analytics Agent will analyze weather API logs to show popular cities.

#### 7. Team Collaboration
```
You: What team activities happened this week?
```
The Analytics Agent will query collaboration event logs filtered by time.

#### 8. Database Performance
```
You: How are our database queries performing?
```
The Analytics Agent will analyze database query logs for performance metrics.

## LogsQL Query Syntax

The `query_victorialogs` tool uses LogsQL, VictoriaLogs' query language:

### Basic Filters
- `log_type:user_activity` - Filter by log type
- `level:error` - Filter by log level
- `user_email:alice@example.com` - Exact match
- `destination_city:Goa` - Field value match

### Time Ranges
- `_time:5m` - Last 5 minutes
- `_time:24h` - Last 24 hours
- `_time:7d` - Last 7 days
- `_time:30d` - Last 30 days

### Combining Filters
- `log_type:trip_recommendation AND destination_city:Goa`
- `service:trip_planner_travel_agent AND success:true`
- `level:error OR level:warning`

### Common Log Types
- `user_activity` - User interactions
- `trip_recommendation` - Trip planning
- `weather_api_call` - Weather API requests
- `database_query` - Database operations
- `system_metrics` - Performance data
- `collaboration_event` - Team activities
- `error` - Errors and warnings

## Architecture

### Data Flow

```
User Query
    ↓
Orchestrator Agent
    ↓
Analytics Agent
    ↓
query_victorialogs tool (MCP)
    ↓
VictoriaLogs HTTP API (port 9428)
    ↓
Time-series log data
```

### Agent Responsibilities

- **Orchestrator**: Routes analytics queries to the Analytics Agent
- **Analytics Agent**: Constructs LogsQL queries and interprets results
- **Travel Agent**: Logs trip recommendations to VictoriaLogs (future enhancement)
- **Team Agent**: Logs database queries to VictoriaLogs (future enhancement)
- **Food Agent**: Logs database queries to VictoriaLogs (future enhancement)

## Use Cases

### 1. User Behavior Analysis
Track what employees are searching for, which trips they plan, and their interaction patterns.

### 2. Destination Popularity
Identify trending destinations and plan team outings accordingly.

### 3. System Optimization
Monitor performance metrics to identify bottlenecks and optimize database queries.

### 4. Error Monitoring
Track system errors, API failures, and data issues for proactive maintenance.

### 5. Weather Patterns
Analyze which cities are being queried for weather and plan accordingly.

### 6. Team Insights
Understand team collaboration patterns and event planning trends.

### 7. Audit Trail
Maintain a complete history of user activities and system operations.

## Advanced Queries

### Complex Analytics Example

```python
# In the chatbot
You: Analyze system performance and user activity for the last week

# The Analytics Agent will:
# 1. Query system_metrics logs for the past 7 days
# 2. Query user_activity logs for the same period
# 3. Calculate statistics (avg response time, request volume, top users)
# 4. Present insights in a user-friendly format
```

### Multi-Agent Workflow Example

```python
You: Show me the most active user and plan a trip for their team

# The Orchestrator will:
# 1. Ask Analytics Agent: "Who is the most active user in the last month?"
# 2. Ask Team Agent: "Get team members for [most active user]"
# 3. Ask Food Agent: "Get food preferences for [team members]"
# 4. Ask Travel Agent: "Plan a trip with these preferences"
```

## Benefits of VictoriaLogs Integration

1. **Historical Context**: Access to 30+ days of activity and trends
2. **Performance Insights**: Monitor and optimize system performance
3. **User Analytics**: Understand user behavior and preferences
4. **Debugging**: Track errors and issues with full context
5. **Business Intelligence**: Identify trends for better decision-making
6. **Audit Compliance**: Complete activity trail for all operations
7. **Scalability**: Handles millions of logs efficiently

## Troubleshooting

### VictoriaLogs not accessible
```bash
# Check if container is running
docker ps | grep victorialogs

# Restart if needed
docker-compose restart victorialogs

# Check logs
docker logs trip_victorialogs
```

### No data returned
```bash
# Re-initialize data
python data/victorialogs_init.py

# Verify data was inserted
curl "http://localhost:9428/select/logsql/query?query=_time:30d&limit=10"
```

### Query errors
- Check LogsQL syntax in the Analytics Agent's system instruction
- Ensure time ranges are valid (e.g., `_time:24h` not `time:1d`)
- Verify field names match those in the logs

## Future Enhancements

1. **Real-time Logging**: Automatically log all agent interactions
2. **Dashboard**: Web-based analytics dashboard
3. **Alerts**: Configure alerts for errors and performance issues
4. **Retention Policies**: Archive old logs for compliance
5. **Advanced Analytics**: Machine learning for predictive insights
6. **Export**: Export logs to CSV or other formats

## References

- [VictoriaLogs Documentation](https://docs.victoriametrics.com/VictoriaLogs/)
- [LogsQL Query Language](https://docs.victoriametrics.com/VictoriaLogs/LogsQL.html)
- [VictoriaLogs API](https://docs.victoriametrics.com/VictoriaLogs/#http-api)

## Summary

VictoriaLogs adds a powerful analytics layer to the Trip Planner system, enabling:
- Deep insights into user behavior
- System performance monitoring
- Historical trend analysis
- Error tracking and debugging
- Business intelligence for trip planning

Combined with Neo4j (organizational data) and PostgreSQL (food/trip data), VictoriaLogs completes the data ecosystem for comprehensive trip planning and analytics.
