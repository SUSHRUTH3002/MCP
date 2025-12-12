import React from "react";
import { TeamData } from "./types";

export function TeamCard({ data }: { data: TeamData }) {
  if (!data || (!data.members && !data.teams)) return null;

  return (
    <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-md mb-4 border border-blue-200 dark:border-blue-900">
      <h3 className="text-lg font-semibold mb-2 text-blue-600 dark:text-blue-400">
        {data.teamName ? `${data.teamName} Team` : "Team Information"}
      </h3>
      
      {data.teams && data.teams.length > 0 && (
        <div className="space-y-2 mb-4">
           <h4 className="text-sm font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider">Teams</h4>
           {data.teams.map((team, idx) => (
             <div key={idx} className="border-b border-gray-100 dark:border-gray-700 pb-2 last:border-0">
               <div className="flex justify-between items-start">
                 <p className="font-medium text-gray-800 dark:text-gray-200">{team.name}</p>
                 {team.team_size !== undefined && (
                   <span className="text-xs bg-gray-100 dark:bg-gray-700 px-2 py-0.5 rounded text-gray-600 dark:text-gray-300">
                     {team.team_size} members
                   </span>
                 )}
               </div>
               {team.description && <p className="text-xs text-gray-500 mt-1">{team.description}</p>}
             </div>
           ))}
        </div>
      )}

      {data.members && data.members.length > 0 && (
        <div className="space-y-2">
          {data.teams && <h4 className="text-sm font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider">Members</h4>}
          {data.members.map((member, idx) => (
            <div key={idx} className="flex justify-between items-center border-b border-gray-100 dark:border-gray-700 pb-1 last:border-0">
              <div>
                <p className="font-medium">{member.name}</p>
                <p className="text-xs text-gray-500">{member.email}</p>
              </div>
              {member.role && (
                <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded-full">
                  {member.role}
                </span>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
