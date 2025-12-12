import React from "react";
import { FoodData } from "./types";

export function FoodCard({ data }: { data: FoodData }) {
  if (!data || !data.preferences) return null;

  return (
    <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-md mb-4 border border-green-200 dark:border-green-900">
      <h3 className="text-lg font-semibold mb-2 text-green-600 dark:text-green-400">
        Food Preferences
      </h3>
      {data.summary && (
        <p className="text-sm text-gray-600 dark:text-gray-300 mb-3 italic">
          {data.summary}
        </p>
      )}
      <div className="space-y-3">
        {data.preferences.map((pref, idx) => (
          <div key={idx} className="bg-gray-50 dark:bg-gray-700 p-2 rounded">
            <p className="font-medium text-sm mb-1">{pref.email}</p>
            <div className="flex flex-wrap gap-1">
              {pref.restrictions.map((r, i) => (
                <span key={i} className="text-xs bg-red-100 text-red-800 px-1.5 py-0.5 rounded">
                  ⚠️ {r}
                </span>
              ))}
              {pref.allergies.map((a, i) => (
                <span key={i} className="text-xs bg-orange-100 text-orange-800 px-1.5 py-0.5 rounded">
                  🚫 {a}
                </span>
              ))}
              {pref.preferences.map((p, i) => (
                <span key={i} className="text-xs bg-green-100 text-green-800 px-1.5 py-0.5 rounded">
                  💚 {p}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
