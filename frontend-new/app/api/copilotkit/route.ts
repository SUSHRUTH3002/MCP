/**
 * CopilotKit API Route with A2A Middleware
 *
 * Sets up the connection between:
 * - Frontend (CopilotKit) → A2A Middleware → Orchestrator → A2A Agents
 *
 * KEY CONCEPTS:
 * - AG-UI Protocol: Agent-UI communication (CopilotKit ↔ Orchestrator)
 * - A2A Protocol: Agent-to-agent communication (Orchestrator ↔ Specialized Agents)
 * - A2A Middleware: Injects send_message_to_a2a_agent tool to bridge AG-UI and A2A
 */

import {
  CopilotRuntime,
  ExperimentalEmptyAdapter,
  copilotRuntimeNextJSAppRouterEndpoint,
} from "@copilotkit/runtime";
import { HttpAgent } from "@ag-ui/client";
import { A2AMiddlewareAgent } from "@ag-ui/a2a-middleware";
import { NextRequest } from "next/server";

export async function POST(request: NextRequest) {
  // STEP 1: Define A2A agent URLs
  const teamAgentUrl = process.env.TEAM_AGENT_URL || "http://localhost:8001";
  const foodAgentUrl = process.env.FOOD_AGENT_URL || "http://localhost:8002";
  const travelAgentUrl = process.env.TRAVEL_AGENT_URL || "http://localhost:8003";
  const analyticsAgentUrl = process.env.ANALYTICS_AGENT_URL || "http://localhost:8004";

  // STEP 2: Define orchestrator URL (speaks AG-UI Protocol)
  // The orchestrator is serving at /api/copilotkit
  const orchestratorUrl = process.env.ORCHESTRATOR_URL || "http://localhost:8000/api/copilotkit";

  // STEP 3: Wrap orchestrator with HttpAgent (AG-UI client)
  const orchestrationAgent = new HttpAgent({
    url: orchestratorUrl,
  });

  // STEP 4: Create A2A Middleware Agent
  const a2aMiddlewareAgent = new A2AMiddlewareAgent({
    description:
      "Distributed Chatbot with 4 specialized agents: Team, Food, Travel, and Analytics",

    agentUrls: [
      teamAgentUrl,
      foodAgentUrl,
      travelAgentUrl,
      analyticsAgentUrl,
    ],

    orchestrationAgent,

    // Workflow instructions (middleware auto-adds routing info)
    instructions: `
      You are the Main Orchestrator for the Trip Planner application. 
      Your job is to help users plan trips by coordinating with specialized agents.

      AVAILABLE AGENTS:
      - team_agent: Knows about people, teams, and organization structure (Neo4j).
      - food_agent: Knows about food preferences and menus (Postgres).
      - travel_agent: Knows about destinations and travel advice.
      - analytics_agent: Knows about system logs, user activity trends, performance metrics, and restaurant recommendations (VictoriaLogs).

      WORKFLOW STRATEGY:
      - Analyze the user's request.
      - Break it down into sub-tasks.
      - Call the appropriate agent(s) to get the information.
      - **CRITICAL**: When calling an agent, provide the FULL context of what you need.
      - **ALWAYS request ALL members/items**, never just one or a sample.
      - When you get results from Team Agent with multiple people, you MUST pass ALL of them to Food Agent.
      - Synthesize the final answer from the agents' responses.

      Example Workflows:

      Example 1: "Which team members in Alpha Team are vegetarian?"
      1. Call team_agent: "Get ALL members of Alpha Team with their names and emails"
      2. Receive list
      3. Call food_agent: "Check dietary restrictions for ALL these emails: ..."
      4. Present complete results for ALL team members

      Example 2: "Plan a trip to Goa for Sarah's team and check their food preferences."
      1. Call team_agent: "Get ALL members in Sarah's team with emails"
      2. Call food_agent: "Get complete food preferences for ALL members: ..."
      3. Call travel_agent: "Plan a trip to Goa for X people with preferences: ..."
      4. Call analytics_agent: "Get restaurants in Goa with vegetarian_friendly:true and seafood options"
      5. Combine all information into a final response

      **NEVER truncate or sample data - always process ALL results from agents.**
      Always be helpful and professional.
    `,
  });

  // STEP 5: Create CopilotKit Runtime
  const runtime = new CopilotRuntime({
    agents: {
      a2a_chat: a2aMiddlewareAgent, // Must match frontend: <CopilotKit agent="a2a_chat">
    },
  });

  // STEP 6: Set up Next.js endpoint handler
  const { handleRequest } = copilotRuntimeNextJSAppRouterEndpoint({
    runtime,
    serviceAdapter: new ExperimentalEmptyAdapter(),
    endpoint: "/api/copilotkit",
  });

  return handleRequest(request);
}
