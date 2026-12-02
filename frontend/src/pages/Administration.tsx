import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Database, Users, Activity, Lock } from 'lucide-react';

import { DatasetAdmin } from './DatasetAdmin';
import { UserAdmin } from './UserAdmin';
import { SystemMonitorAdmin } from './SystemMonitorAdmin';

const VALID_TABS = ['datasets', 'users', 'monitoring'];

export const Administration: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const rawTab = searchParams.get('tab') || 'datasets';
  const mappedTab = rawTab === 'audit' ? 'monitoring' : VALID_TABS.includes(rawTab) ? rawTab : 'datasets';
  const [activeTab, setActiveTab] = useState<string>(mappedTab);

  useEffect(() => {
    const tab = searchParams.get('tab');
    if (tab === 'audit') setActiveTab('monitoring');
    else if (tab && VALID_TABS.includes(tab)) setActiveTab(tab);
  }, [searchParams]);

  const userJson = localStorage.getItem('user');
  const currentUser = userJson ? JSON.parse(userJson) : null;
  const isAdmin = currentUser?.role === 'Admin';

  const handleTabChange = (tabId: string) => {
    setActiveTab(tabId);
    setSearchParams({ tab: tabId });
  };

  if (!isAdmin) {
    return (
      <div className="bg-white rounded-lg border border-slate-200 p-8 max-w-lg mx-auto my-10 text-center space-y-3">
        <div className="w-10 h-10 bg-slate-100 text-navy-900 rounded-full flex items-center justify-center mx-auto border border-slate-200">
          <Lock className="w-5 h-5" />
        </div>
        <h2 className="text-sm font-bold text-navy-900">Administrator Access Required</h2>
        <p className="text-xs text-slate-500">
          Dataset management, user administration, and system monitoring are restricted to Admin accounts.
          Signed in as <span className="font-mono text-slate-700">{currentUser?.email || 'Unknown'}</span> ({currentUser?.role || 'Analyst'}).
        </p>
      </div>
    );
  }

  const tabs = [
    { id: 'datasets', label: 'Dataset Management', icon: Database },
    { id: 'users', label: 'User Management', icon: Users },
    { id: 'monitoring', label: 'System & Settings', icon: Activity },
  ];

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-lg border border-slate-200 p-1 inline-flex flex-wrap gap-1">
        {tabs.map((t) => {
          const Icon = t.icon;
          const isActive = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => handleTabChange(t.id)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-colors cursor-pointer ${
                isActive
                  ? 'bg-navy-900 text-white'
                  : 'text-slate-600 hover:text-navy-900 hover:bg-slate-100'
              }`}
            >
              <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-white' : 'text-slate-400'}`} />
              <span>{t.label}</span>
            </button>
          );
        })}
      </div>

      <div>
        {activeTab === 'datasets' && <DatasetAdmin />}
        {activeTab === 'users' && <UserAdmin />}
        {activeTab === 'monitoring' && <SystemMonitorAdmin />}
      </div>
    </div>
  );
};
