import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Info } from 'lucide-react';
import { api } from '@/services/api';

import {
  SchoolEducationView,
  HigherEducationView,
  EducationEmploymentView,
  HistoricalComparisonView,
} from './ModernExplorers';
import { DistrictIntelligence } from './DistrictIntelligence';

const DATASET_OPTIONS = [
  { id: 'school', registryKey: 'udise_plus_2025_26', label: 'School Education · UDISE+ (2023–26)', source: 'DoSEL, Ministry of Education', updated: '2025–26 Official', cols: 'Schools, NEP Enrolment, Teachers, PTR, Utilities, Digital Access, Dropouts, PGI-D' },
  { id: 'higher', registryKey: 'aishe_2023_24', label: 'Higher Education · AISHE (2023–24)', source: 'Dept. of Higher Education, MoE', updated: '2023–24 Final Report', cols: 'Universities, Colleges, Standalone Inst., Enrolment (PhD/PG/UG/Diploma), GER, GPI, PTR' },
  { id: 'employment', registryKey: 'plfs_2025', label: 'Literacy & Labour · PLFS (2025)', source: 'NSO / MoSPI', updated: 'Jan–Dec 2025 (Rev. May 2026)', cols: 'Literacy 7+ & 5+, LFPR, WPR, Unemployment Rate by 10 Education Levels, Sector & Gender' },
  { id: 'historical', registryKey: 'udise_plus_2025_26', label: '10-Yr Historical Shifts (2015–16 vs 2025–26)', source: 'Census 2011, U-DISE 2015–16, PLFS 2025, UDISE+ 2025–26', updated: '2025–26 Comparison', cols: 'State Literacy Shift, Electrification Gain, Computer Access Gain, Projected 2026 Population' },
  { id: 'districts', registryKey: 'education_in_india_dise', label: 'Baseline Districts · 2011 & 2015–16', source: 'Census PCA 2011 & U-DISE 2015–16', updated: '2015–16 Baseline', cols: 'Census Literacy, Urban %, SC/ST %, Baseline School Infra, Composite Index' },
];

export const ExploreData: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const urlTab = searchParams.get('tab') || 'school';
  const validIds = DATASET_OPTIONS.map((d) => d.id);
  const [activeDataset, setActiveDataset] = useState<string>(validIds.includes(urlTab) ? urlTab : 'school');
  const [showInfo, setShowInfo] = useState<boolean>(false);
  const [registryMap, setRegistryMap] = useState<Record<string, any>>({});

  useEffect(() => {
    const nextTab = searchParams.get('tab') || 'school';
    if (validIds.includes(nextTab)) {
      setActiveDataset(nextTab);
    }
  }, [searchParams]);

  useEffect(() => {
    api.getDatasets()
      .then((rows) => {
        const map: Record<string, any> = {};
        (rows || []).forEach((r: any) => {
          map[r.dataset_key] = r;
        });
        setRegistryMap(map);
      })
      .catch(() => {});
  }, []);

  const handleSelect = (id: string) => {
    setActiveDataset(id);
    setSearchParams({ tab: id });
  };

  const currentMeta = DATASET_OPTIONS.find((d) => d.id === activeDataset) || DATASET_OPTIONS[0];
  const reg = registryMap[currentMeta.registryKey];
  const lastUpdatedStr = reg?.updated_at
    ? reg.updated_at.slice(0, 10)
    : reg?.collection_date || currentMeta.updated;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <label htmlFor="explore-dataset-select" className="text-xs font-medium text-slate-500">
            Dataset
          </label>
          <select
            id="explore-dataset-select"
            value={activeDataset}
            onChange={(e) => handleSelect(e.target.value)}
            className="text-xs font-semibold bg-white border border-slate-200 rounded-md px-3 py-1.5 text-navy-900 focus:outline-none focus:ring-1 focus:ring-blue-600 cursor-pointer"
          >
            {DATASET_OPTIONS.map((opt) => (
              <option key={opt.id} value={opt.id}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-3">
          <span className="hidden sm:inline text-[11px] text-slate-500">
            Source: <strong className="font-medium text-slate-700">{reg?.source_name || currentMeta.source}</strong> · Updated: <strong className="font-medium text-slate-700">{lastUpdatedStr}</strong>
          </span>
          <button
            onClick={() => setShowInfo((prev) => !prev)}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-navy-900 px-2.5 py-1.5 rounded-md border border-slate-200 bg-white cursor-pointer"
          >
            <Info className="w-3.5 h-3.5 text-slate-400" />
            <span>{showInfo ? 'Hide metadata' : 'Metadata'}</span>
          </button>
        </div>
      </div>

      {showInfo && (
        <div className="bg-white border border-slate-200 rounded-lg px-4 py-3 text-xs text-slate-600 grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <span className="text-slate-400 block text-[11px]">Official Source</span>
            <span className="font-medium text-navy-900">{reg?.source_name || currentMeta.source}</span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">Version / Reference Period</span>
            <span className="font-medium text-navy-900">{reg?.version || currentMeta.updated} ({lastUpdatedStr})</span>
          </div>
          <div>
            <span className="text-slate-400 block text-[11px]">Key Indicators</span>
            <span className="font-medium text-slate-700">{currentMeta.cols}</span>
          </div>
        </div>
      )}

      <div>
        {activeDataset === 'school' && <SchoolEducationView />}
        {activeDataset === 'higher' && <HigherEducationView />}
        {activeDataset === 'employment' && <EducationEmploymentView />}
        {activeDataset === 'historical' && <HistoricalComparisonView />}
        {activeDataset === 'districts' && <DistrictIntelligence />}
      </div>
    </div>
  );
};
