import React, { useState, useEffect } from 'react';
import { api } from '@/services/api';
import { ExternalLink, ShieldCheck, Filter, Search } from 'lucide-react';

export const ScholarshipDirectory: React.FC = () => {
  const [schemes, setSchemes] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [categoryFilter, setCategoryFilter] = useState<string>('All');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedSchemeRules, setSelectedSchemeRules] = useState<any>(null);

  useEffect(() => {
    setLoading(true);
    api.getScholarships(categoryFilter)
      .then((data) => {
        setSchemes(data || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [categoryFilter]);

  const viewRules = (schemeId: number) => {
    api.getScholarshipDetails(schemeId)
      .then((data) => setSelectedSchemeRules(data))
      .catch((err) => console.error(err));
  };

  const filteredSchemes = schemes.filter(
    (s) =>
      s.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.ministry.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.code.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="space-y-4">
      {/* Filter & Search */}
      <div className="bg-white p-4 rounded-lg border border-slate-200 flex flex-wrap items-center justify-between gap-4">
        <div className="relative flex-1 min-w-[240px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search scheme name, ministry, or code..."
            className="w-full pl-9 pr-4 py-1.5 text-xs border border-slate-300 rounded-md bg-white focus:outline-none focus:ring-1 focus:ring-blue-600"
          />
        </div>

        <div className="flex items-center gap-2 text-xs text-slate-600">
          <Filter className="w-3.5 h-3.5 text-slate-400" />
          <span>Target Group:</span>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="text-xs font-medium bg-slate-50 border border-slate-300 rounded px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-blue-600 cursor-pointer"
          >
            <option value="All">All Categories</option>
            <option value="SC">Scheduled Caste (SC)</option>
            <option value="ST">Scheduled Tribe (ST)</option>
            <option value="Minority">Minority Communities</option>
            <option value="Girls">Girl Students</option>
            <option value="PwD">Specially Abled (PwD)</option>
          </select>
        </div>
      </div>

      {/* Schemes Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {loading ? (
          <div className="col-span-full py-12 text-center text-slate-400 text-xs">Loading schemes...</div>
        ) : filteredSchemes.length === 0 ? (
          <div className="col-span-full py-12 text-center text-slate-400 text-xs">No schemes match the selected filter.</div>
        ) : (
          filteredSchemes.map((s) => (
            <div key={s.id} className="bg-white rounded-lg border border-slate-200 p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between gap-2 mb-2">
                  <span className="text-[10px] font-mono font-semibold text-navy-800 bg-navy-50 px-2 py-0.5 rounded border border-navy-100">
                    {s.code}
                  </span>
                  <div className="flex items-center gap-1.5">
                    {s.academic_year && (
                      <span className="text-[10px] font-medium text-slate-500 bg-slate-50 border border-slate-200 px-1.5 py-0.5 rounded">
                        AY {s.academic_year}
                      </span>
                    )}
                    <span className="text-[10px] font-medium text-slate-600 bg-slate-100 px-2 py-0.5 rounded">
                      {s.beneficiary_category}
                    </span>
                  </div>
                </div>

                <h3 className="text-sm font-bold text-navy-900 leading-snug mb-1">{s.name}</h3>
                <p className="text-xs text-blue-700 font-medium mb-2.5">{s.ministry}</p>
                <p className="text-xs text-slate-600 line-clamp-3 mb-4 leading-relaxed">{s.description}</p>

                <div className="grid grid-cols-2 gap-2 text-xs bg-slate-50 p-2.5 rounded border border-slate-100 mb-4">
                  <div>
                    <span className="text-[10px] text-slate-500 block">Annual Grant</span>
                    <span className="font-bold text-slate-900">₹{s.grant_amount_annual_inr.toLocaleString('en-IN')}/yr</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-500 block">Income Ceiling</span>
                    <span className="font-bold text-slate-900">≤ ₹{s.annual_income_ceiling_inr.toLocaleString('en-IN')}</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-500 block">Min Marks</span>
                    <span className="font-bold text-slate-900">≥ {s.min_academic_percentage}%</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-500 block">Level</span>
                    <span className="font-medium text-slate-700 truncate block">{s.level}</span>
                  </div>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex items-center justify-between">
                <button
                  onClick={() => viewRules(s.id)}
                  className="text-xs font-semibold text-blue-700 hover:text-blue-900 inline-flex items-center gap-1 cursor-pointer"
                >
                  <ShieldCheck className="w-3.5 h-3.5" />
                  <span>View Rules</span>
                </button>

                <a
                  href={s.website_url || 'https://scholarships.gov.in'}
                  target="_blank"
                  rel="noreferrer"
                  className="text-slate-400 hover:text-blue-700 transition-colors p-1"
                  title="NSP Portal"
                >
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Rules Modal */}
      {selectedSchemeRules && (
        <div className="fixed inset-0 bg-slate-900/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg border border-slate-200 max-w-lg w-full p-5 shadow-lg">
            <div className="flex items-start justify-between pb-3 border-b border-slate-100 mb-4">
              <div>
                <h3 className="text-base font-bold text-navy-900">{selectedSchemeRules.scheme.name}</h3>
                <p className="text-xs text-slate-500">Eligibility Rule Parameters</p>
              </div>
              <button
                onClick={() => setSelectedSchemeRules(null)}
                className="text-slate-400 hover:text-slate-700 font-semibold p-1 cursor-pointer"
              >
                ✕
              </button>
            </div>

            <div className="space-y-2.5">
              {selectedSchemeRules.rules.map((r: any, idx: number) => (
                <div key={idx} className="p-3 rounded border border-slate-200 bg-slate-50 flex items-center justify-between text-xs">
                  <div>
                    <div className="font-semibold text-slate-900">{r.rule_name}</div>
                    <div className="text-[11px] text-slate-500 font-mono mt-0.5">
                      {r.parameter_name} {r.operator} {r.target_value}
                    </div>
                  </div>
                  <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-blue-50 text-blue-800 border border-blue-200">
                    {r.is_mandatory ? 'Mandatory' : 'Advisory'}
                  </span>
                </div>
              ))}
            </div>

            <div className="mt-4 pt-3 border-t border-slate-100 flex justify-end">
              <button
                onClick={() => setSelectedSchemeRules(null)}
                className="px-4 py-1.5 rounded-md text-xs font-semibold text-white bg-navy-900 hover:bg-navy-800 cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
