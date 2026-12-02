import React, { useState, useEffect } from 'react';
import { api } from '@/services/api';
import { ExternalLink, ChevronDown, ChevronUp } from 'lucide-react';

export const DataSources: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<'All' | 'Active' | 'Historical'>('All');
  const [expandedKey, setExpandedKey] = useState<string | null>(null);

  useEffect(() => {
    api.getDataSources()
      .then((res) => {
        setData(res);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const datasets = (data?.datasets || []).filter((ds: any) => {
    if (filter === 'All') return true;
    if (filter === 'Active') return String(ds.status).startsWith('Active');
    return String(ds.status).includes('Historical');
  });

  const dbTables = data?.database_tables || {};

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="text-xs text-slate-500">
          Verified government datasets loaded: <strong className="text-navy-900">{datasets.length}</strong> sources ·{' '}
          <strong className="text-navy-900">{dbTables.udise_district_2025_26 ?? '—'}</strong> modern districts
        </div>
        <div className="flex items-center gap-1 bg-white border border-slate-200 p-0.5 rounded-md">
          {(['All', 'Active', 'Historical'] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setFilter(tab)}
              className={`px-2.5 py-1 rounded text-xs font-medium transition-colors cursor-pointer ${
                filter === tab ? 'bg-navy-900 text-white' : 'text-slate-600 hover:text-navy-900'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="bg-white p-8 rounded-lg border border-slate-200 text-center text-xs text-slate-400">
          Loading dataset provenance...
        </div>
      ) : (
        <div className="bg-white rounded-lg border border-slate-200 overflow-hidden divide-y divide-slate-100">
          {datasets.map((ds: any) => {
            const isOpen = expandedKey === ds.dataset_key;
            const isHistorical = String(ds.status).includes('Historical');
            return (
              <div key={ds.dataset_key} className="p-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xs font-semibold text-navy-900">{ds.name}</span>
                      <span
                        className={`text-[10px] font-semibold px-1.5 py-0.5 rounded ${
                          isHistorical ? 'bg-slate-100 text-slate-600' : 'bg-blue-50 text-blue-700'
                        }`}
                      >
                        {ds.reference_period}
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5 truncate">
                      {ds.department} · {ds.granularity}
                    </div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    {ds.source_url && (
                      <a
                        href={ds.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-200 text-[11px] font-medium text-blue-700 hover:bg-slate-50"
                      >
                        <span>Portal</span>
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                    <button
                      onClick={() => setExpandedKey(isOpen ? null : ds.dataset_key)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-slate-200 text-[11px] font-medium text-slate-600 hover:text-navy-900 cursor-pointer"
                    >
                      <span>{isOpen ? 'Hide' : 'Scope'}</span>
                      {isOpen ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                    </button>
                  </div>
                </div>

                {isOpen && (
                  <div className="mt-3 pt-3 border-t border-slate-100 grid grid-cols-1 md:grid-cols-2 gap-4 text-xs text-slate-600">
                    <div>
                      <span className="font-semibold text-slate-700 block mb-1">Key Indicators</span>
                      <ul className="list-disc pl-4 space-y-0.5">
                        {(ds.key_indicators || []).map((ind: string, i: number) => (
                          <li key={i}>{ind}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <span className="font-semibold text-slate-700 block mb-1">Methodological Notes</span>
                      <p className="leading-relaxed">{ds.limitations}</p>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
