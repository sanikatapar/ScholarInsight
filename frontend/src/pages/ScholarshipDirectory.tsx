import React, { useState, useEffect, useRef, useMemo } from 'react';
import { api } from '@/services/api';
import { ExternalLink, ShieldCheck, Filter, Search, Calendar, BookOpen, Scale, X, MapPin, Layers } from 'lucide-react';

const INDIAN_STATES_UTS = [
  'Andaman & Nicobar Islands', 'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar',
  'Chandigarh', 'Chhattisgarh', 'Dadra & Nagar Haveli and Daman & Diu', 'Delhi', 'Goa',
  'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jammu & Kashmir', 'Jharkhand', 'Karnataka',
  'Kerala', 'Ladakh', 'Lakshadweep', 'Madhya Pradesh', 'Maharashtra', 'Manipur',
  'Meghalaya', 'Mizoram', 'Nagaland', 'Odisha', 'Puducherry', 'Punjab', 'Rajasthan',
  'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
];

const PAGE_SIZE = 24;

export const ScholarshipDirectory: React.FC = () => {
  const [schemes, setSchemes] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [categoryFilter, setCategoryFilter] = useState<string>('All');
  const [scopeFilter, setScopeFilter] = useState<string>('All');
  const [stateFilter, setStateFilter] = useState<string>('All');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [page, setPage] = useState<number>(1);
  const [selectedSchemeRules, setSelectedSchemeRules] = useState<any>(null);
  const [compareIds, setCompareIds] = useState<number[]>([]);
  const matrixRef = useRef<HTMLDivElement>(null);

  const toggleCompare = (id: number) => {
    setCompareIds((prev) => {
      if (prev.includes(id)) return prev.filter((item) => item !== id);
      if (prev.length >= 4) return prev;
      return [...prev, id];
    });
  };

  const comparedSchemes = schemes.filter((s) => compareIds.includes(s.id));

  useEffect(() => {
    setLoading(true);
    setPage(1);
    api.getScholarships(categoryFilter, 'All', scopeFilter, stateFilter)
      .then((data) => {
        setSchemes(data || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [categoryFilter, scopeFilter, stateFilter]);

  useEffect(() => {
    setPage(1);
  }, [searchQuery]);

  const viewRules = (schemeId: number) => {
    api.getScholarshipDetails(schemeId)
      .then((data) => setSelectedSchemeRules(data))
      .catch((err) => console.error(err));
  };

  const filteredSchemes = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return schemes;
    return schemes.filter(
      (s) =>
        (s.name || '').toLowerCase().includes(q) ||
        (s.ministry || '').toLowerCase().includes(q) ||
        (s.code || '').toLowerCase().includes(q) ||
        (s.eligible_states || '').toLowerCase().includes(q)
    );
  }, [schemes, searchQuery]);

  const totalPages = Math.max(1, Math.ceil(filteredSchemes.length / PAGE_SIZE));
  const paginatedSchemes = filteredSchemes.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <div className="space-y-4">
      {/* Filter & Search */}
      <div className="bg-white p-4 rounded-lg border border-slate-200 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="relative flex-1 min-w-[240px]">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search across 638 Central & State schemes by name, state, or department..."
              className="w-full pl-9 pr-4 py-1.5 text-xs border border-slate-300 rounded-md bg-white focus:outline-none focus:ring-1 focus:ring-blue-600"
            />
          </div>
          <div className="text-xs font-semibold text-navy-900 bg-slate-50 border border-slate-200 px-3 py-1.5 rounded">
            Showing {filteredSchemes.length} Scheme{filteredSchemes.length !== 1 ? 's' : ''}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-1 text-xs text-slate-600">
          <div className="flex items-center gap-1.5">
            <Layers className="w-3.5 h-3.5 text-slate-400" />
            <span>Scope:</span>
            <select
              value={scopeFilter}
              onChange={(e) => setScopeFilter(e.target.value)}
              className="text-xs font-medium bg-slate-50 border border-slate-300 rounded px-2.5 py-1.5 cursor-pointer"
            >
              <option value="All">Central + State/UT (All)</option>
              <option value="Central">Central Government Only</option>
              <option value="State">State / UT Government Only</option>
            </select>
          </div>

          <div className="flex items-center gap-1.5">
            <MapPin className="w-3.5 h-3.5 text-slate-400" />
            <span>State / UT:</span>
            <select
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="text-xs font-medium bg-slate-50 border border-slate-300 rounded px-2.5 py-1.5 cursor-pointer max-w-[210px]"
            >
              <option value="All">All States / UTs</option>
              {INDIAN_STATES_UTS.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-1.5">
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
              <option value="OBC">Other Backward Classes (OBC)</option>
              <option value="Minority">Minority Communities</option>
              <option value="EWS">Economically Weaker (EWS/BPL)</option>
              <option value="Girls">Girl Students</option>
              <option value="PwD">Specially Abled (PwD)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Schemes Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {loading ? (
          <div className="col-span-full py-12 text-center text-slate-400 text-xs">Loading Central &amp; State schemes...</div>
        ) : paginatedSchemes.length === 0 ? (
          <div className="col-span-full py-12 text-center text-slate-400 text-xs">No schemes match the selected filter.</div>
        ) : (
          paginatedSchemes.map((s) => (
            <div key={s.id} className="bg-white rounded-lg border border-slate-200 p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between gap-2 mb-2">
                  <span className="text-[10px] font-mono font-semibold text-navy-800 bg-navy-50 px-2 py-0.5 rounded border border-navy-100 truncate max-w-[140px]">
                    {s.code}
                  </span>
                  <div className="flex flex-wrap items-center justify-end gap-1">
                    <span
                      className={`text-[10px] font-semibold px-1.5 py-0.5 rounded border ${
                        s.scheme_scope === 'State'
                          ? 'bg-teal-50 text-teal-800 border-teal-200'
                          : 'bg-amber-50 text-amber-800 border-amber-200'
                      }`}
                    >
                      {s.scheme_scope === 'State' ? s.eligible_states : s.eligible_states || 'Pan India'}
                    </span>
                    <span className="text-[10px] font-medium text-slate-600 bg-slate-100 px-2 py-0.5 rounded">
                      {s.beneficiary_category}
                    </span>
                  </div>
                </div>

                <h3 className="text-sm font-bold text-navy-900 leading-snug mb-1">{s.name}</h3>
                <p className="text-xs text-blue-700 font-medium mb-2.5">{s.ministry}</p>
                <p className="text-xs text-slate-600 line-clamp-3 mb-3 leading-relaxed">{s.description}</p>

                <div className="mb-3 space-y-1 text-[11px] text-slate-600 bg-slate-50 border border-slate-100 rounded p-2">
                  <div className="flex items-start gap-1.5">
                    <BookOpen className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
                    <span>
                      <strong className="text-slate-700">Focus:</strong> {s.course_focus || s.level}
                    </span>
                  </div>
                  <div className="flex items-start gap-1.5">
                    <Calendar className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
                    <span>
                      <strong className="text-slate-700">Cycle:</strong> {s.application_deadline || 'Annual NSP Window'}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs bg-slate-50 p-2.5 rounded border border-slate-100 mb-4">
                  <div>
                    <span className="text-[10px] text-slate-500 block">Annual Grant</span>
                    <span className="font-bold text-slate-900">
                      {s.grant_amount_annual_inr > 0
                        ? `₹${Number(s.grant_amount_annual_inr).toLocaleString('en-IN')}/yr`
                        : 'Variable / Fee Waiver'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-500 block">Income Ceiling</span>
                    <span className="font-bold text-slate-900">
                      {s.has_income_cap !== false && s.annual_income_ceiling_inr > 0
                        ? `≤ ₹${Number(s.annual_income_ceiling_inr).toLocaleString('en-IN')}`
                        : 'No Income Cap'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-500 block">Min Marks</span>
                    <span className="font-bold text-slate-900">
                      {s.min_academic_percentage > 0 ? `≥ ${s.min_academic_percentage}%` : 'Qualifying Pass'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-500 block">Level</span>
                    <span className="font-medium text-slate-700 truncate block">{s.level}</span>
                  </div>
                </div>
              </div>

              <div className="mb-2.5 flex items-center justify-between text-[11px]">
                <label className="inline-flex items-center gap-1.5 cursor-pointer text-slate-700 font-medium select-none">
                  <input
                    type="checkbox"
                    checked={compareIds.includes(s.id)}
                    disabled={!compareIds.includes(s.id) && compareIds.length >= 4}
                    onChange={() => toggleCompare(s.id)}
                    className="w-3.5 h-3.5 accent-teal-700 rounded cursor-pointer disabled:opacity-40"
                  />
                  <span>Compare side-by-side</span>
                </label>
                {compareIds.includes(s.id) && (
                  <span className="px-1.5 py-0.5 rounded bg-teal-50 text-teal-700 border border-teal-200 font-semibold text-[10px]">
                    Selected
                  </span>
                )}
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

      {/* Pagination Bar */}
      {totalPages > 1 && (
        <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-slate-200 rounded-lg px-4 py-2.5 text-xs">
          <span className="text-slate-600">
            Page <strong>{page}</strong> of <strong>{totalPages}</strong> ({filteredSchemes.length} schemes total)
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1}
              className="px-3 py-1 rounded border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-40 cursor-pointer"
            >
              Previous
            </button>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages}
              className="px-3 py-1 rounded border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-40 cursor-pointer"
            >
              Next
            </button>
          </div>
        </div>
      )}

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

            <div className="space-y-2.5 max-h-[60vh] overflow-y-auto pr-1">
              {selectedSchemeRules.rules && selectedSchemeRules.rules.length > 0 ? (
                selectedSchemeRules.rules.map((r: any, idx: number) => (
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
                ))
              ) : (
                <div className="space-y-2.5 text-xs">
                  {selectedSchemeRules.scheme?.eligibility_summary && (
                    <div className="p-3 rounded border border-slate-200 bg-slate-50">
                      <div className="font-semibold text-slate-800 mb-1">Official Eligibility Guidelines</div>
                      <p className="text-slate-600 leading-relaxed">{selectedSchemeRules.scheme.eligibility_summary}</p>
                    </div>
                  )}
                  {selectedSchemeRules.scheme?.benefit_summary && (
                    <div className="p-3 rounded border border-emerald-200 bg-emerald-50/50">
                      <div className="font-semibold text-emerald-900 mb-1">Scheme Benefits</div>
                      <p className="text-emerald-800 leading-relaxed">{selectedSchemeRules.scheme.benefit_summary}</p>
                    </div>
                  )}
                  {selectedSchemeRules.scheme?.documents_required_text && (
                    <div className="p-3 rounded border border-slate-200 bg-white">
                      <div className="font-semibold text-slate-800 mb-1">Key Documents Required</div>
                      <p className="text-slate-600">{selectedSchemeRules.scheme.documents_required_text}</p>
                    </div>
                  )}
                </div>
              )}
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

      {/* Floating Comparison Dock */}
      {compareIds.length > 0 && (
        <div className="fixed bottom-4 right-6 z-40 bg-navy-900 text-white px-4 py-2.5 rounded-lg shadow-lg border border-slate-700 flex items-center gap-3 text-xs">
          <Scale className="w-4 h-4 text-teal-300 shrink-0" />
          <span>
            <strong>{compareIds.length}/4</strong> scheme{compareIds.length > 1 ? 's' : ''} selected
          </span>
          {compareIds.length >= 2 ? (
            <button
              onClick={() => matrixRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })}
              className="px-2.5 py-1 rounded bg-teal-600 hover:bg-teal-500 text-white font-semibold cursor-pointer"
            >
              View Matrix
            </button>
          ) : (
            <span className="text-[11px] text-slate-300">Select 1 more to compare</span>
          )}
          <button
            onClick={() => setCompareIds([])}
            className="text-slate-300 hover:text-white cursor-pointer"
            title="Clear comparison"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Side-by-Side Scheme Comparison Matrix */}
      {comparedSchemes.length >= 2 && (
        <div ref={matrixRef} className="bg-white border border-teal-200 rounded-md shadow-sm p-5 mt-6">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 mb-4 border-b border-slate-200">
            <div className="flex items-center gap-2">
              <Scale className="w-4 h-4 text-teal-700" />
              <h3 className="text-sm font-bold text-navy-900">
                Side-by-Side Scheme Comparison Matrix ({comparedSchemes.length} Schemes)
              </h3>
            </div>
            <button
              onClick={() => setCompareIds([])}
              className="px-2.5 py-1 rounded border border-slate-200 text-xs text-slate-600 hover:bg-slate-50 cursor-pointer"
            >
              Clear Selection
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200">
                  <th className="py-2.5 px-3 font-semibold text-slate-600 w-44">Policy Parameter</th>
                  {comparedSchemes.map((s) => (
                    <th key={s.id} className="py-2.5 px-3 font-bold text-navy-900 min-w-[200px]">
                      <div className="flex items-start justify-between gap-2">
                        <span>{s.name}</span>
                        <button
                          onClick={() => toggleCompare(s.id)}
                          className="text-slate-400 hover:text-red-600 cursor-pointer shrink-0"
                          title="Remove from comparison"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      </div>
                      <span className="text-[10px] font-mono text-slate-500 font-normal">{s.code}</span>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                <tr>
                  <td className="py-2 px-3 font-semibold text-slate-700 bg-slate-50/50">Ministry / Agency</td>
                  {comparedSchemes.map((s) => (
                    <td key={s.id} className="py-2 px-3 text-slate-700">{s.ministry}</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 px-3 font-semibold text-slate-700 bg-slate-50/50">Education Level</td>
                  {comparedSchemes.map((s) => (
                    <td key={s.id} className="py-2 px-3 text-slate-700">{s.level}</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 px-3 font-semibold text-slate-700 bg-slate-50/50">Course Focus</td>
                  {comparedSchemes.map((s) => (
                    <td key={s.id} className="py-2 px-3 text-slate-700">{s.course_focus || 'General Academic'}</td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 px-3 font-semibold text-slate-700 bg-slate-50/50">Beneficiary Group</td>
                  {comparedSchemes.map((s) => (
                    <td key={s.id} className="py-2 px-3">
                      <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-800 border border-blue-200 font-medium text-[11px]">
                        {s.beneficiary_category}
                      </span>
                      {s.gender_criteria && s.gender_criteria !== 'All' && (
                        <span className="ml-1.5 text-[11px] text-slate-600">({s.gender_criteria})</span>
                      )}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 px-3 font-semibold text-slate-700 bg-slate-50/50">Scope / Domicile</td>
                  {comparedSchemes.map((s) => (
                    <td key={s.id} className="py-2 px-3 text-slate-700">
                      {s.scheme_scope || 'Central'} · {s.eligible_states || 'All India'}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 px-3 font-semibold text-slate-700 bg-slate-50/50">Annual Income Ceiling</td>
                  {comparedSchemes.map((s) => (
                    <td key={s.id} className="py-2 px-3 font-semibold text-slate-900">
                      {s.has_income_cap !== false && s.annual_income_ceiling_inr > 0
                        ? `₹${Number(s.annual_income_ceiling_inr).toLocaleString('en-IN')}/yr`
                        : 'No Income Cap'}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 px-3 font-semibold text-slate-700 bg-slate-50/50">Minimum Merit %</td>
                  {comparedSchemes.map((s) => (
                    <td key={s.id} className="py-2 px-3 text-slate-800">
                      {s.min_academic_percentage > 0 ? `${s.min_academic_percentage}%` : 'Pass Qualifying Exam'}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 px-3 font-semibold text-slate-700 bg-slate-50/50">Annual Grant Benefit</td>
                  {comparedSchemes.map((s) => (
                    <td key={s.id} className="py-2 px-3 font-bold text-emerald-700">
                      {s.grant_amount_annual_inr > 0
                        ? `₹${Number(s.grant_amount_annual_inr).toLocaleString('en-IN')}/yr`
                        : 'Variable Fee + Maintenance'}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 px-3 font-semibold text-slate-700 bg-slate-50/50">Application Cycle</td>
                  {comparedSchemes.map((s) => (
                    <td key={s.id} className="py-2 px-3 text-slate-700">{s.application_deadline || 'Annual NSP Window'}</td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
