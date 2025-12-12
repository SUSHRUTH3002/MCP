"use client";

import React, { useState, useEffect } from "react";
import { CopilotKit, useCopilotChat, useCopilotAction } from "@copilotkit/react-core";
import { CopilotChat } from "@copilotkit/react-ui";
import "@copilotkit/react-ui/styles.css";

import { TeamCard } from "./TeamCard";
import { FoodCard } from "./FoodCard";
import { TravelCard } from "./TravelCard";
import { AnalyticsCard } from "./AnalyticsCard";
import { TripForm } from "./TripForm";
import { 
  TeamData, 
  FoodData, 
  TripData, 
  AnalyticsData, 
  MessageActionRenderProps 
} from "./types";

// Component to visualize A2A messages
const MessageToA2A = ({ args, status }: MessageActionRenderProps) => {
  return (
    <div className="my-2 p-3 rounded-lg bg-blue-50 dark:bg-blue-900/20 border border-blue-100 dark:border-blue-800 text-sm">
      <div className="flex items-center gap-2 mb-1">
        <span className="font-semibold text-blue-700 dark:text-blue-300">
          Orchestrator → {args.agentName}
        </span>
        {status === "inProgress" && (
          <span className="animate-pulse text-blue-500">●</span>
        )}
      </div>
      <div className="text-gray-600 dark:text-gray-300 font-mono text-xs">
        {args.task}
      </div>
    </div>
  );
};

const MessageFromA2A = ({ args, status }: MessageActionRenderProps) => {
  if (status !== "complete") return null;
  
  return (
    <div className="my-2 p-3 rounded-lg bg-green-50 dark:bg-green-900/20 border border-green-100 dark:border-green-800 text-sm">
      <div className="flex items-center gap-2 mb-1">
        <span className="font-semibold text-green-700 dark:text-green-300">
          {args.agentName} → Orchestrator
        </span>
        <span className="text-green-500">✓</span>
      </div>
      <div className="text-gray-600 dark:text-gray-300 text-xs">
        Response received
      </div>
    </div>
  );
};

const ChatInner = () => {
  const { visibleMessages } = useCopilotChat();
  
  const [teamData, setTeamData] = useState<TeamData | null>(null);
  const [foodData, setFoodData] = useState<FoodData | null>(null);
  const [tripData, setTripData] = useState<TripData | null>(null);
  const [analyticsData, setAnalyticsData] = useState<AnalyticsData | null>(null);
  const [lastProcessedMessageId, setLastProcessedMessageId] = useState<string | null>(null);
  const [comms, setComms] = useState<Array<any>>([]);

  // Extract structured data from A2A agent responses
  useEffect(() => {
    const extractDataFromMessages = () => {
      for (let i = 0; i < visibleMessages.length; i++) {
        const msg = visibleMessages[i] as any;

        // Capture outgoing A2A requests (when the action is invoked)
        try {
          if (msg.actionName === "send_message_to_a2a_agent" && msg.args) {
            console.log('🔍 Captured A2A request:', {
              actionName: msg.actionName,
              args: msg.args,
              msgId: msg.id,
              fullMsg: msg
            });
            const agentName = msg.args.agentName || msg.args?.agent || msg.args?.to || '';
            const taskText = msg.args.task || msg.args.taskText || msg.args.message || msg.args.prompt || msg.args.input || msg.args.query || '';
            console.log('🎯 Extracted:', { agentName, taskText });
            if (agentName) {
              setComms((existing) => {
                // avoid duplicates: if an existing open entry for same agent & task, skip
                const exists = existing.find((e) => e.agent === agentName && e.task === taskText && e.status !== 'complete');
                if (exists) return existing;
                return [...existing, { id: msg.id || `${Date.now()}-${Math.random()}`, agent: agentName, from: 'Orchestrator', to: agentName, task: taskText || 'No task provided', status: 'pending', ts: Date.now() }];
              });
            }
          }
        } catch (e) {
          console.error('❌ Error capturing A2A request:', e);
        }

        // Check TextMessage from assistant that might contain JSON
        if (msg.type === "TextMessage" && msg.role === "assistant" && msg.content) {
          try {
            const jsonMatch = msg.content.match(/\{[\s\S]*\}|\[[\s\S]*\]/);
            if (jsonMatch) {
              try {
                const parsed = JSON.parse(jsonMatch[0]);
                // Route based on structure
                if (parsed.members || parsed.teams) {
                  setTeamData(parsed as TeamData);
                } else if (parsed.preferences) {
                  setFoodData(parsed as FoodData);
                } else if (parsed.trip_details || parsed.recommendations) {
                  setTripData(parsed as TripData);
                } else if (parsed.logs || parsed.total_results !== undefined) {
                  setAnalyticsData(parsed as AnalyticsData);
                }
              } catch (e) {
                // Invalid JSON — ignore
              }
            }
          } catch (e) {
            // ignore
          }
        }

        // Check A2A ResultMessage
        if (msg.type === "ResultMessage" && msg.actionName === "send_message_to_a2a_agent") {
          try {
            console.log('📥 Captured A2A result:', {
              actionName: msg.actionName,
              args: msg.args,
              result: msg.result,
              msgId: msg.id,
              fullMsg: msg
            });
            const agentName = msg.args?.agentName || "";
            console.log('🎯 Result agent name:', agentName);
            let parsed: any;

            // Try to parse the result
            if (typeof msg.result === "string") {
              try {
                parsed = JSON.parse(msg.result);
              } catch (e) {
                const jsonMatch = msg.result.match(/(\{[\s\S]*\}|\[[\s\S]*\])/);
                if (jsonMatch) {
                  try { parsed = JSON.parse(jsonMatch[0]); } catch (e2) { /* ignore */ }
                }
              }
            } else if (typeof msg.result === "object") {
              parsed = msg.result;
            }

            if (parsed) {
              // mark the matching pending comm as complete (match by agent and pending status)
              // Try to extract task text from the response args first
              let taskText = msg.args?.task || msg.args?.taskText || msg.args?.message || msg.args?.prompt || msg.args?.input || msg.args?.query || (typeof msg.args === 'string' ? msg.args : '') || '';

              // If not found, search backward in visibleMessages for the original action invocation
              if (!taskText) {
                const actionVerbRe = /\b(Get|Plan|Create|Find|Check|List|Return|Give|Provide|Fetch|Which|Show)\b[\s\S]{5,200}/i; // original regex
                for (let j = i - 1; j >= 0; j--) {
                  try {
                    const prev = visibleMessages[j] as any;
                    if (!prev) continue;
                    if (prev.actionName === 'send_message_to_a2a_agent' && prev.args) {
                      const candidate = prev.args.task || prev.args.taskText || prev.args.message || prev.args.prompt || prev.args.input || prev.args.query || '';
                      if (candidate) { taskText = candidate; break; }
                    }

                    // Check previous TextMessage or assistant result text for an action-like sentence
                    const textFields: string[] = [];
                    if (prev.content) textFields.push(String(prev.content));
                    if (prev.result && typeof prev.result === 'string') textFields.push(prev.result);
                    if (prev.result && prev.result.artifacts) {
                      try {
                        const parts = prev.result.artifacts.flatMap((a: any) => a.parts || []);
                        for (const p of parts) if (p.text) textFields.push(String(p.text));
                      } catch (e) { /* ignore */ }
                    }

                    for (const txt of textFields) {
                      const m = txt.match(actionVerbRe);
                      if (m) {
                        // take up to first line or sentence
                        const candidate = m[0].split(/\n|\.|\!|\?/)[0].trim();
                        if (candidate.length > 5) { taskText = candidate; break; }
                      }
                    }

                    if (taskText) break;
                  } catch (e) { /* ignore */ }
                }
              }

              setComms((existing) => {
                const idx = existing.findIndex((e) => e.agent === agentName && e.status === 'pending');
                console.log('🔄 Updating comms:', { agentName, idx, existing, taskText });
                if (idx >= 0) {
                  const updated = [...existing];
                  updated[idx] = { ...updated[idx], status: 'complete', task: updated[idx].task || taskText || 'No task provided', ts: Date.now() };
                  console.log('✅ Updated comms:', updated);
                  return updated;
                }
                // fallback: add a completed entry with task if available
                const newComm = { id: msg.id, agent: agentName, from: agentName, to: 'Orchestrator', task: taskText || 'No task provided', status: 'complete', ts: Date.now() };
                console.log('➕ Adding new completed comm:', newComm);
                return [...existing, newComm];
              });

              if (agentName === "team_agent") {
                setTeamData(parsed as TeamData);
              } else if (agentName === "food_agent") {
                setFoodData(parsed as FoodData);
              } else if (agentName === "travel_agent") {
                setTripData(parsed as TripData);
              } else if (agentName === "analytics_agent") {
                setAnalyticsData(parsed as AnalyticsData);
              }
            }
          } catch (e) {
            // ignore parsing errors
          }
        }
      }
    };

    extractDataFromMessages();
  }, [visibleMessages]);

  useCopilotAction({
    name: "gather_trip_details",
    description: "Gather trip details from the user (location, travelers, budget, preferences)",
    parameters: [
      {
        name: "location",
        type: "string",
        description: "The destination city",
        required: false,
      },
      {
        name: "numPeople",
        type: "number",
        description: "Number of travelers",
        required: false,
      },
      {
        name: "budget",
        type: "string",
        description: "Budget per person",
        required: false,
      },
      {
        name: "preferences",
        type: "string",
        description: "Trip preferences",
        required: false,
      },
    ],
    renderAndWaitForResponse: ({ args, respond }) => {
      return <TripForm args={args} respond={respond} />;
    },
  });

  useCopilotAction({
    name: "send_message_to_a2a_agent",
    description: "Sends a message to an A2A agent",
    available: "frontend",
    parameters: [
      {
        name: "agentName",
        type: "string",
        description: "The name of the A2A agent to send the message to",
      },
      {
        name: "task",
        type: "string",
        description: "The message to send to the A2A agent",
      },
    ],
    render: (props) => {
      return (
        <>
          <MessageToA2A {...props} />
          <MessageFromA2A {...props} />
        </>
      );
    },
  });

  return (
    <div className="flex h-full gap-4">
      <div className="flex-1 h-full overflow-hidden rounded-lg border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 shadow-sm">
        <CopilotChat
          className="h-full"
          labels={{
            initial: "👋 Hi! I'm your Distributed Trip Planner.\n\nI can help you plan trips for your team, checking food preferences and analyzing logs.",
          }}
          instructions="You are a helpful assistant that coordinates Team, Food, Travel, and Analytics agents."
        />
      </div>

      <div className="w-[400px] h-full overflow-y-auto space-y-4 p-1">
        
        {teamData && <TeamCard data={teamData} />}
        {foodData && <FoodCard data={foodData} />}
        {tripData && <TravelCard data={tripData} />}
        {analyticsData && <AnalyticsCard data={analyticsData} />}

        {/* Communications timeline */}
        {comms.length > 0 && (
          <div className="space-y-4">
            {comms.slice().reverse().map((c, idx) => (
              <div key={`${c.id}-${idx}`} className="space-y-3">
                {/* Request card - green background */}
                <div className="rounded-xl border border-green-200 bg-green-50 p-4">
                  <div className="flex items-center gap-3 mb-3">
                    <div className="px-4 py-2 rounded-full bg-gray-700 text-white text-sm font-medium">Orchestrator</div>
                    <div className="text-gray-400 text-lg">→</div>
                    <div className={`px-4 py-2 rounded-full text-white text-sm font-medium ${c.status === 'complete' ? 'bg-green-500' : 'bg-blue-500'}`}>
                      {c.agent || 'Unknown Agent'}
                    </div>
                  </div>
                  <div className="text-gray-700 text-base">{c.task || 'No task provided'}</div>
                  <div className="text-xs text-gray-500 mt-2">ADK → LangGraph</div>
                </div>

                {/* Response card - light blue/purple background */}
                {c.status === 'complete' && (
                  <div className="rounded-xl border border-blue-200 bg-blue-50 p-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="px-4 py-2 rounded-full bg-green-500 text-white text-sm font-medium">{c.agent || 'Unknown Agent'}</div>
                        <div className="text-gray-400 text-lg">→</div>
                        <div className="px-4 py-2 rounded-full bg-gray-700 text-white text-sm font-medium">Orchestrator</div>
                      </div>
                      <div className="text-gray-500 text-sm flex items-center gap-2">
                        <span>✓</span>
                        <span>Response received</span>
                      </div>
                    </div>
                    <div className="text-xs text-gray-500 mt-2">LangGraph → ADK</div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default function Chat() {
  return (
    <CopilotKit runtimeUrl="/api/copilotkit" showDevConsole={false} agent="a2a_chat">
      <ChatInner />
    </CopilotKit>
  );
}
