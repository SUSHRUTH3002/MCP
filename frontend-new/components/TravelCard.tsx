import React from "react";
import { TripData } from "./types";

export function TravelCard({ data }: { data: TripData }) {
  if (!data || !data.trip_details) return null;

  return (
    <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-md mb-4 border border-purple-200 dark:border-purple-900">
      <div className="flex justify-between items-start mb-3">
        <div>
          <h3 className="text-xl font-bold text-purple-600 dark:text-purple-400">
            Trip to {data.location}
          </h3>
          <p className="text-sm text-gray-500">
            {data.trip_details.duration_days} days • {data.trip_details.num_people} people
          </p>
        </div>
        {data.weather_forecast && (
          <div className="text-right">
            <p className="text-sm font-medium">{data.weather_forecast.summary}</p>
          </div>
        )}
      </div>

      <div className="space-y-4">
        {data.recommendations.map((rec, idx) => (
          <div key={idx}>
            <h4 className="font-semibold text-sm text-gray-700 dark:text-gray-300 mb-1">
              {rec.category}
            </h4>
            <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 pl-2">
              {rec.suggestions.map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      {data.tips.length > 0 && (
        <div className="mt-4 bg-yellow-50 dark:bg-yellow-900/20 p-3 rounded border border-yellow-100 dark:border-yellow-800">
          <h4 className="font-semibold text-sm text-yellow-800 dark:text-yellow-500 mb-1">
            Travel Tips
          </h4>
          <ul className="list-disc list-inside text-xs text-yellow-700 dark:text-yellow-400">
            {data.tips.map((tip, i) => (
              <li key={i}>{tip}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
