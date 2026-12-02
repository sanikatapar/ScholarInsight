import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Award, CheckCircle2, Sliders, Activity } from 'lucide-react';
import { ScholarshipDirectory } from './ScholarshipDirectory';
import { EligibilityRules } from './EligibilityRules';
import { FundingAnalytics } from './FundingAnalytics';
import { ScholarshipMonitoring } from './ScholarshipMonitoring';

type ScholarshipTab = 'schemes' | 'eligibility' | 'monitoring' | 'simulation';

const TABS: { key: ScholarshipTab; label: string; icon: React.FC<{ className?: string }> }[] = [
  { key: 'schemes', label: 'Scheme Exploration', icon: Award },
  { key: 'eligibility', label: 'Eligibility Checking', icon: CheckCircle2 },
  { key: 'monitoring', label: 'Monitoring & Coverage', icon: Activity },
  { key: 'simulation', label: 'Funding Simulation', icon: Sliders },
];

export const ScholarshipAnalysis: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const tabParam = searchParams.get('tab') as ScholarshipTab | null;
  const [activeTab, setActiveTab] = useState<ScholarshipTab>(
    tabParam && TABS.some((t) => t.key === tabParam) ? tabParam : 'schemes'
  );

  useEffect(() => {
    if (tabParam && TABS.some((t) => t.key === tabParam)) {
      setActiveTab(tabParam);
    }
  }, [tabParam]);

  const handleTabChange = (tab: ScholarshipTab) => {
    setActiveTab(tab);
    setSearchParams({ tab }, { replace: true });
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-navy-900">Scholarship Analysis</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Central scheme rules, individual eligibility assessment, and policy funding simulation
          </p>
        </div>

        <span
          className={`self-start sm:self-auto px-2.5 py-1 rounded text-[11px] font-medium border ${
            activeTab === 'simulation'
              ? 'bg-amber-50 text-amber-800 border-amber-200'
              : 'bg-teal-50 text-teal-800 border-teal-200'
          }`}
        >
          {activeTab === 'simulation'
            ? 'Simulated Policy Model (Census 2011 / U-DISE Baseline)'
            : activeTab === 'monitoring'
            ? 'Observed Education + NSP Reference Coverage'
            : 'Official NSP Scheme Rules'}
        </span>
      </div>

      {/* Tab Bar */}
      <div className="border-b border-slate-200 flex items-center gap-1 overflow-x-auto">
        {TABS.map(({ key, label, icon: Icon }) => {
          const active = activeTab === key;
          return (
            <button
              key={key}
              onClick={() => handleTabChange(key)}
              className={`inline-flex items-center gap-2 px-4 py-2.5 text-xs font-medium border-b-2 transition-colors whitespace-nowrap ${
                active
                  ? 'border-blue-600 text-blue-700'
                  : 'border-transparent text-slate-600 hover:text-navy-900 hover:border-slate-300'
              }`}
            >
              <Icon className={`w-3.5 h-3.5 ${active ? 'text-blue-600' : 'text-slate-400'}`} />
              {label}
            </button>
          );
        })}
      </div>

      {activeTab === 'schemes' && <ScholarshipDirectory />}
      {activeTab === 'eligibility' && <EligibilityRules />}
      {activeTab === 'monitoring' && <ScholarshipMonitoring />}
      {activeTab === 'simulation' && <FundingAnalytics />}
    </div>
  );
};

