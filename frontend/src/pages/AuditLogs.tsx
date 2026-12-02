import React, { useState, useEffect } from 'react';
import { api } from '@/services/api';
import { Filter } from 'lucide-react';

export const AuditLogs: React.FC = () => {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [actionFilter, setActionFilter] = useState<string>('All');

  useEffect(() => {
    setLoading(true);
    api.getAuditLogs(actionFilter === 'All' ? undefined : actionFilter, 100)
      .then((data) => {
        setLogs(data || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [actionFilter]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-end gap-2 text-xs text-slate-600">
        <Filter className="w-3.5 h-3.5 text-slate-400" />
        <select
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
          className="font-medium bg-white border border-slate-200 rounded-md px-2.5 py-1.5 cursor-pointer"
        >
          <option value="All">All Events</option>
          <option value="LOGIN_SUCCESS">Logins</option>
          <option value="ML_MODEL_TRAIN">ML Training</option>
          <option value="FUNDING_SCENARIO_SIMULATION">Funding Simulations</option>
          <option value="ANOMALY_STATUS_UPDATE">Anomaly Reviews</option>
          <option value="USER_CREATED">User Management</option>
        </select>
      </div>

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px] tracking-wider">
              <tr>
                <th className="py-2.5 px-4">Timestamp</th>
                <th className="py-2.5 px-4">User</th>
                <th className="py-2.5 px-4">Action</th>
                <th className="py-2.5 px-4">Entity</th>
                <th className="py-2.5 px-4">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {loading ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-slate-400">Loading audit log...</td>
                </tr>
              ) : logs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-slate-400">No events found.</td>
                </tr>
              ) : (
                logs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50">
                    <td className="py-2.5 px-4 font-mono text-slate-500 whitespace-nowrap">
                      {new Date(log.timestamp).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })}
                    </td>
                    <td className="py-2.5 px-4 font-medium text-navy-900">{log.user_email}</td>
                    <td className="py-2.5 px-4">
                      <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200">
                        {log.action}
                      </span>
                    </td>
                    <td className="py-2.5 px-4 font-medium text-blue-800">{log.entity}</td>
                    <td className="py-2.5 px-4 max-w-md text-slate-600 truncate" title={log.details}>
                      {log.details}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
