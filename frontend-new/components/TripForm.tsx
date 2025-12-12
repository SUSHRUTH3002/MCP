import React, { useState } from "react";
import { ActionRenderProps } from "@copilotkit/react-core";

export function TripForm({ args, respond }: ActionRenderProps<any>) {
  const [formData, setFormData] = useState({
    location: args.location || "",
    numPeople: args.numPeople || 1,
    preferences: args.preferences || "",
    budget: args.budget || "",
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    respond?.(formData);
  };

  return (
    <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-md border border-gray-200 dark:border-gray-700 my-4">
      <h3 className="text-lg font-semibold mb-4">Trip Details</h3>
      <form onSubmit={handleSubmit} className="space-y-3">
        <div>
          <label className="block text-sm font-medium mb-1">Destination</label>
          <input
            type="text"
            value={formData.location}
            onChange={(e) => setFormData({ ...formData, location: e.target.value })}
            className="w-full p-2 border rounded dark:bg-gray-700 dark:border-gray-600"
            placeholder="e.g. Paris, Tokyo"
            required
          />
        </div>
        
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-medium mb-1">Travelers</label>
            <input
              type="number"
              value={formData.numPeople}
              onChange={(e) => setFormData({ ...formData, numPeople: parseInt(e.target.value) })}
              className="w-full p-2 border rounded dark:bg-gray-700 dark:border-gray-600"
              min="1"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Budget (per person)</label>
            <input
              type="text"
              value={formData.budget}
              onChange={(e) => setFormData({ ...formData, budget: e.target.value })}
              className="w-full p-2 border rounded dark:bg-gray-700 dark:border-gray-600"
              placeholder="e.g. $1000"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Preferences</label>
          <input
            type="text"
            value={formData.preferences}
            onChange={(e) => setFormData({ ...formData, preferences: e.target.value })}
            className="w-full p-2 border rounded dark:bg-gray-700 dark:border-gray-600"
            placeholder="e.g. food, culture, adventure"
          />
        </div>

        <button
          type="submit"
          className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700 transition-colors"
        >
          Submit Trip Details
        </button>
      </form>
    </div>
  );
}
