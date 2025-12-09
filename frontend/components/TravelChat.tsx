"use client";

import { CopilotKit } from "@copilotkit/react-core";
import { CopilotChat } from "@copilotkit/react-ui";
import "@copilotkit/react-ui/styles.css";

export default function TravelChat() {
  return (
    <CopilotKit
      runtimeUrl="/api/copilotkit"
      showDevConsole={false}
      agent="a2a_chat"
    >
      <div className="h-screen w-full flex flex-col">
        <header className="bg-blue-600 text-white p-4 shadow-md">
          <h1 className="text-xl font-bold">Trip Planner A2A Chatbot</h1>
        </header>
        <main className="flex-1 overflow-hidden bg-gray-100 p-4">
          <div className="h-full max-w-4xl mx-auto bg-white rounded-lg shadow-lg overflow-hidden">
            <CopilotChat
              className="h-full"
              labels={{
                initial: "👋 Hi! I'm your Trip Planner Orchestrator.\n\nI can help you plan trips by coordinating with Team, Food, Travel, and Analytics agents.",
              }}
              instructions="You are a helpful travel planning assistant. Help users plan their trips by coordinating with specialized agents."
            />
          </div>
        </main>
      </div>
    </CopilotKit>
  );
}
