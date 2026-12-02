import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { GitBranch, TrendingUp, Layers, Compass, AlertTriangle, Database } from 'lucide-react';

import { MLStudio } from './MLStudio';
import { PCALaboratory } from './PCALaboratory';
import { AnomalyMonitoring } from './AnomalyMonitoring';

const VALID_TABS = ['regression', 'classification', 'clustering', 'pca', 'anomalies'];

export const AdvancedAnalytics: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const rawTab = searchParams.get('tab') || 'regression';
  const mappedTab = rawTab === 'ml' ? 'regression' : VALID_TABS.includes(rawTab) ? rawTab : 'regression';
  const [activeTab, setActiveTab] = useState<string>(mappedTab);
  const [dataset, setDataset] = useState<'udise_2025_26' | 'historical_2015_16'>('udise_2025_26');

  useEffect(() => {
    const t = searchParams.get('tab');
    if (t === 'ml') setActiveTab('regression');
    else if (t && VALID_TABS.includes(t)) setActiveTab(t);
  }, [searchParams]);

  const handleTabChange = (tabId: string) => {
    setActiveTab(tabId);
    setSearchParams({ tab: tabId }, { replace: true });
  };

  const tabs = [
    { id: 'regression', label: 'Regression (Primary)', icon: TrendingUp },
    { id: 'classification', label: 'Classification', icon: GitBranch },
    { id: 'clustering', label: 'Clustering', icon: Layers },
    { id: 'pca', label: 'PCA', icon: Compass },
    { id: 'anomalies', label: 'Anomaly Detection', icon: AlertTriangle },
  ];

  return (
    <div className="space-y-5">
      {/* Header + Step 1: Dataset Selection */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-navy-900">Machine Learning</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Select dataset, technique, features and model parameters to train or inspect district models
          </p>
        </div>

        <div className="flex items-center gap-2 bg-white border border-slate-200 rounded-md px-3 py-1.5 shadow-xs">
          <Database className="w-3.5 h-3.5 text-slate-400" />
          <span className="text-[11px] font-medium text-slate-500">1. Dataset:</span>
          <select
            aria-label="Machine Learning Dataset"
            value={dataset}
            onChange={(e) => setDataset(e.target.value as 'udise_2025_26' | 'historical_2015_16')}
            className="text-xs font-semibold text-navy-900 bg-transparent focus:outline-none cursor-pointer"
          >
            <option value="udise_2025_26">UDISE+ 2025–26 (784 Districts)</option>
            <option value="historical_2015_16">Baseline 2011 &amp; 2015–16 (680 Districts)</option>
          </select>
        </div>
      </div>

      {/* Step 2: Select ML Technique */}
      <div className="border-b border-slate-200 flex items-center gap-1 overflow-x-auto">
        {tabs.map((t) => {
          const Icon = t.icon;
          const isActive = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => handleTabChange(t.id)}
              className={`inline-flex items-center gap-2 px-4 py-2.5 text-xs font-medium border-b-2 transition-colors whitespace-nowrap cursor-pointer ${
                isActive
                  ? 'border-blue-600 text-blue-700'
                  : 'border-transparent text-slate-600 hover:text-navy-900 hover:border-slate-300'
              }`}
            >
              <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-blue-600' : 'text-slate-400'}`} />
              <span>{t.label}</span>
            </button>
          );
        })}
      </div>

      {/* Steps 3-6 Workspace */}
      <div>
        {activeTab === 'classification' && <MLStudio mode="classification" defaultDataset={dataset} />}
        {activeTab === 'regression' && <MLStudio mode="regression" defaultDataset={dataset} />}
        {activeTab === 'clustering' && <PCALaboratory mode="clustering" defaultDataset={dataset} />}
        {activeTab === 'pca' && <PCALaboratory mode="pca" defaultDataset={dataset} />}
        {activeTab === 'anomalies' && <AnomalyMonitoring defaultDataset={dataset} />}
      </div>
    </div>
  );
};
