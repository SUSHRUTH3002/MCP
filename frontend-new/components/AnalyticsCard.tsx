import React from "react";
import { AnalyticsData } from "./types";

export function AnalyticsCard({ data }: { data: AnalyticsData }) {
  if (!data) return null;

  return (
    <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-md mb-4 border border-indigo-200 dark:border-indigo-900">
      <h3 className="text-lg font-semibold mb-2 text-indigo-600 dark:text-indigo-400">
        Analytics Insights
      </h3>
      <div className="mb-3">
        <p className="text-xs text-gray-500 font-mono bg-gray-100 dark:bg-gray-900 p-1 rounded">
          Query: {data.query}
        </p>
        <p className="text-xs text-gray-500 mt-1">
          Results: {data.total_results}
        </p>
      </div>
      
      <div className="max-h-60 overflow-y-auto text-xs font-mono bg-gray-900 text-green-400 p-2 rounded">
        {data.logs.map((log, idx) => (
          <div key={idx} className="mb-1 border-b border-gray-800 pb-1 last:border-0">
            {JSON.stringify(log, null, 2)}
          </div>
        ))}
      </div>
    </div>
  );
}
