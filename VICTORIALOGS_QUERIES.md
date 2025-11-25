# VictoriaLogs Query Examples - Quick Reference

## Basic User Queries (Natural Language)

These are what you type in the chatbot. The Analytics Agent will translate them to LogsQL.

### User Activity
```
Show me Alice Johnson's recent activity
What has John Doe searched for this week?
Who are the most active users?
Show me searches in the last 24 hours
```

### Trip Planning Trends
```
What are the most popular trip destinations?
Show me trips planned to Goa
What trip preferences are most common?
How many people are planning trips this month?
What's the average group size for trips?
```

### System Performance
```
How is the system performing today?
Show me system metrics for the last hour
What's the average response time?
How many requests were handled today?
Show me CPU and memory usage
```

### Error Analysis
```
Show me recent errors in the system
What are the most common errors?
Show me weather API failures
Are there any database connection issues?
Show me warnings from the last week
```

### Weather API Usage
```
Which cities have we checked weather for?
Show me weather API calls to Paris
What's the weather API success rate?
How many weather forecasts were fetched today?
```

### Team Collaboration
```
What team activities happened this week?
Show me team events for Alpha Team
What trips has Sarah's team planned?
Show me food orders this month
```

### Database Performance
```
How are our database queries performing?
Show me slow queries (>500ms)
What's the average query time?
Show me Neo4j vs Postgres performance
```

---

## LogsQL Queries (For Advanced Users)

If you want to query VictoriaLogs directly or understand what the Analytics Agent is doing.

### Basic Syntax
```
field:value                    # Exact match
field:*substring*              # Contains
_time:5m                       # Last 5 minutes
_time:24h                      # Last 24 hours
_time:7d                       # Last 7 days
field1:value AND field2:value  # Multiple conditions
field:value1 OR field:value2   # Either condition
```

### User Activity Queries
```sql
# All user activity in last 24 hours
log_type:user_activity AND _time:24h

# Specific user's activity
log_type:user_activity AND user_email:alice.johnson@example.com

# Successful searches only
log_type:user_activity AND success:true

# Trip planning requests
log_type:user_activity AND action:plan_trip

# Slow user requests (>500ms)
log_type:user_activity AND duration_ms:>500
```

### Trip Recommendation Queries
```sql
# All trip recommendations
log_type:trip_recommendation

# Trips to specific destination
log_type:trip_recommendation AND destination_city:Goa

# Group trips (>5 people)
log_type:trip_recommendation AND num_travelers:>5

# Adventure trips
log_type:trip_recommendation AND preferences:*adventure*

# Budget trips (<10000 per person)
log_type:trip_recommendation AND budget_per_person:<10000

# Trips in the last week
log_type:trip_recommendation AND _time:7d
```

### Weather API Queries
```sql
# All weather API calls
log_type:weather_api_call

# Weather for specific city
log_type:weather_api_call AND location:Paris

# Failed weather requests
log_type:weather_api_call AND success:false

# Slow weather API (>400ms)
log_type:weather_api_call AND response_time_ms:>400

# Weather calls in last hour
log_type:weather_api_call AND _time:1h
```

### Database Query Performance
```sql
# All database queries
log_type:database_query

# Neo4j queries only
log_type:database_query AND database:neo4j

# Postgres queries only
log_type:database_query AND database:postgres

# Slow queries (>100ms)
log_type:database_query AND duration_ms:>100

# Queries from Team Agent
log_type:database_query AND service:trip_planner_team_agent
```

### System Metrics Queries
```sql
# System performance metrics
log_type:system_metrics

# High error rate (>2%)
log_type:system_metrics AND error_rate_percent:>2

# High CPU usage (>70%)
log_type:system_metrics AND cpu_usage_percent:>70

# Many active sessions (>20)
log_type:system_metrics AND active_sessions:>20

# Performance in last 6 hours
log_type:system_metrics AND _time:6h
```

### Collaboration Events
```sql
# All collaboration events
log_type:collaboration_event

# Specific team's events
log_type:collaboration_event AND team_name:"Alpha Team"

# Trip planning events
log_type:collaboration_event AND event_type:trip_planned

# Large group events (>10 people)
log_type:collaboration_event AND participants:>10

# Events by specific organizer
log_type:collaboration_event AND organizer:alice.johnson@example.com
```

### Error and Warning Queries
```sql
# All errors
level:error

# All warnings
level:warning

# Errors or warnings
level:error OR level:warning

# Errors in last hour
level:error AND _time:1h

# Errors from specific service
level:error AND service:trip_planner_travel_agent

# Database connection errors
level:error AND message:*connection*

# API timeout errors
level:error AND message:*timeout*
```

### Multi-Service Queries
```sql
# All Travel Agent activity
service:trip_planner_travel_agent

# All Team Agent activity
service:trip_planner_team_agent

# All Food Agent activity
service:trip_planner_food_agent

# All Orchestrator activity
service:trip_planner_orchestrator

# Orchestrator errors
service:trip_planner_orchestrator AND level:error
```

### Time-Based Analytics
```sql
# Activity in the last 5 minutes
_time:5m

# Activity in the last hour
_time:1h

# Activity in the last day
_time:24h

# Activity in the last week
_time:7d

# Activity in the last month
_time:30d
```

---

## Common Analysis Patterns

### 1. User Engagement Analysis
```sql
# Most active users (requires aggregation in Analytics Agent)
log_type:user_activity

# Query pattern analysis
log_type:user_activity AND action:search_team
log_type:user_activity AND action:search_food
log_type:user_activity AND action:plan_trip
```

### 2. Destination Popularity
```sql
# Get all destinations (Analytics Agent will count)
log_type:trip_recommendation

# Specific country
log_type:trip_recommendation AND destination_country:India

# International destinations
log_type:trip_recommendation AND NOT destination_country:India
```

### 3. System Health Check
```sql
# Recent errors
level:error AND _time:1h

# Performance metrics
log_type:system_metrics AND _time:1h

# API health
log_type:weather_api_call AND _time:1h

# Database health
log_type:database_query AND _time:1h
```

### 4. Service-Specific Analysis
```sql
# Travel Agent performance
service:trip_planner_travel_agent AND _time:24h

# Team Agent queries
service:trip_planner_team_agent AND log_type:database_query

# Food Agent operations
service:trip_planner_food_agent AND _time:24h
```

### 5. User Journey Tracking
```sql
# Track specific user's journey
user_email:alice.johnson@example.com AND _time:7d

# Team's activity
team_name:"Alpha Team" AND _time:7d

# Organizer's trips
organizer:alice.johnson@example.com AND log_type:trip_recommendation
```

---

## Example Chatbot Conversations

### Conversation 1: Destination Analysis
```
You: What are the most popular trip destinations?

Orchestrator → Analytics Agent:
  "Get popular destinations from trip logs"

Analytics Agent → query_victorialogs:
  query: "log_type:trip_recommendation AND _time:30d"
  limit: 1000

Analytics Agent analyzes results and returns:
  "Top destinations in the last 30 days:
   1. Goa (45 trips) - mostly adventure & relaxation
   2. Paris (32 trips) - culture & food preferences
   3. Mumbai (28 trips) - business & food
   ..."
```

### Conversation 2: User Activity
```
You: Show me Alice's recent searches

Orchestrator → Analytics Agent:
  "Get Alice Johnson's user activity logs"

Analytics Agent → query_victorialogs:
  query: "log_type:user_activity AND user_email:alice.johnson@example.com AND _time:7d"
  limit: 100

Analytics Agent returns:
  "Alice's activity in the last 7 days:
   - 12 searches performed
   - 3 trip planning requests
   - Most searched: team member queries
   - Average query time: 245ms
   ..."
```

### Conversation 3: System Health
```
You: How is the system performing?

Orchestrator → Analytics Agent:
  "Get current system performance metrics"

Analytics Agent → query_victorialogs:
  query: "log_type:system_metrics AND _time:1h"
  limit: 100

Analytics Agent returns:
  "System Performance (Last Hour):
   - Requests handled: 145
   - Avg response time: 425ms
   - Error rate: 1.2%
   - CPU usage: 45%
   - Memory: 1024MB
   Status: Healthy ✓"
```

---

## Tips for Effective Queries

1. **Start Broad, Then Narrow**: Begin with general log_type, then add filters
2. **Use Time Ranges**: Always specify _time for better performance
3. **Service-Specific**: Filter by service for focused analysis
4. **Combine Conditions**: Use AND/OR for complex queries
5. **Limit Results**: Use appropriate limits (100-1000) based on analysis needs

## Common Fields Reference

| Field | Type | Description | Example Values |
|-------|------|-------------|----------------|
| _time | timestamp | Log timestamp | 2024-01-15T10:30:00Z |
| level | string | Log level | info, warning, error |
| service | string | Service name | trip_planner_travel_agent |
| log_type | string | Log category | user_activity, trip_recommendation |
| user_email | string | User identifier | alice.johnson@example.com |
| destination_city | string | Trip destination | Goa, Paris, Mumbai |
| duration_ms | number | Operation duration | 150, 420, 850 |
| success | boolean | Operation success | true, false |
| action | string | User action | search_team, plan_trip |

---

## Need Help?

See the full guide: `VICTORIALOGS_GUIDE.md`

Or ask in the chatbot:
- "How do I query VictoriaLogs?"
- "What log types are available?"
- "Show me example analytics queries"
