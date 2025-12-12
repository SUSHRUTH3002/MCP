import { ActionRenderProps } from "@copilotkit/react-core";

export type MessageActionRenderProps = ActionRenderProps<
  [
    {
      readonly name: "agentName";
      readonly type: "string";
      readonly description: "The name of the A2A agent to send the message to";
    },
    {
      readonly name: "task";
      readonly type: "string";
      readonly description: "The message to send to the A2A agent";
    }
  ]
>;

export interface Employee {
  name: string;
  email: string;
  role?: string;
  team?: string;
}

export interface Team {
  name: string;
  description?: string;
  team_size?: number;
}

export interface TeamData {
  teamName?: string;
  members?: Employee[];
  teams?: Team[];
}

export interface FoodPreference {
  email: string;
  preferences: string[];
  restrictions: string[];
  allergies: string[];
}

export interface FoodData {
  preferences: FoodPreference[];
  summary?: string;
}

export interface TripRecommendation {
  category: string;
  suggestions: string[];
}

export interface TripData {
  location: string;
  trip_details: {
    start_date: string;
    end_date: string;
    duration_days: number;
    num_people: number;
    preferences: string[];
    budget_per_person?: number;
  };
  weather_forecast?: {
    summary: string;
    forecasts: any[];
  };
  recommendations: TripRecommendation[];
  tips: string[];
}

export interface AnalyticsData {
  query: string;
  total_results: number;
  logs: any[];
}
