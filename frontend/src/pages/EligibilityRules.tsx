import React, { useState, useEffect, useMemo } from 'react';
import { api } from '@/services/api';
import { CheckCircle2, AlertTriangle, XCircle, UserCheck, Sparkles, Info, ExternalLink } from 'lucide-react';

const INDIAN_STATES_UTS = [
  'Andaman & Nicobar Islands', 'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar',
  'Chandigarh', 'Chhattisgarh', 'Dadra & Nagar Haveli and Daman & Diu', 'Delhi', 'Goa',
  'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jammu & Kashmir', 'Jharkhand', 'Karnataka',
  'Kerala', 'Ladakh', 'Lakshadweep', 'Madhya Pradesh', 'Maharashtra', 'Manipur',
  'Meghalaya', 'Mizoram', 'Nagaland', 'Odisha', 'Puducherry', 'Punjab', 'Rajasthan',
  'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
];

export const EligibilityRules: React.FC = () => {
  const [income, setIncome] = useState<number>(200000);
  const [marks, setMarks] = useState<number>(68.5);
  const [category, setCategory] = useState<string>('SC');
  const [gender, setGender] = useState<string>('Female');
  const [educationLevel, setEducationLevel] = useState<string>('Post-Matric / Higher Secondary & Above');
  const [domicileState, setDomicileState] = useState<string>('All');
  const [courseType, setCourseType] = useState<string>('Any');
  const [institutionType, setInstitutionType] = useState<string>('All');
  const [isPwD, setIsPwD] = useState<boolean>(false);
  const [evalResults, setEvalResults] = useState<any[]>([]);
  const [evaluating, setEvaluating] = useState<boolean>(false);
  const [statusFilter, setStatusFilter] = useState<string>('Matched');
  const [scopeFilter, setScopeFilter] = useState<string>('All');
  const [showAllRows, setShowAllRows] = useState<boolean>(false);

  useEffect(() => {
    runEvaluation();
  }, []);

  const runEvaluation = async () => {
    setEvaluating(true);
    try {
      const results = await api.evaluateEligibility({
        annual_family_income_inr: income,
        academic_percentage: marks,
        category,
        gender,
        education_level: educationLevel,
        domicile_state: domicileState === 'All' ? null : domicileState,
        course_type: courseType,
        institution_type: institutionType,
        is_differently_abled: isPwD,
      });
      setEvalResults(results || []);
      setShowAllRows(false);
    } catch (err) {
      console.error(err);
    } finally {
      setEvaluating(false);
    }
  };

  const counts = useMemo(() => {
    const c = { eligible: 0, missing: 0, partial: 0, disq: 0 };
    for (const r of evalResults) {
      if (r.status === 'Fully Eligible') c.eligible += 1;
      else if (r.status === 'Missing Profile Info') c.missing += 1;
      else if (r.status === 'Partially Eligible') c.partial += 1;
      else c.disq += 1;
    }
    return c;
  }, [evalResults]);

  const filteredResults = useMemo(() => {
    return evalResults.filter((r) => {
      if (scopeFilter !== 'All' && (r.scheme_scope || 'Central') !== scopeFilter) return false;
      if (statusFilter === 'Matched') {
        return r.status === 'Fully Eligible' || r.status === 'Missing Profile Info' || r.status === 'Partially Eligible';
      }
      if (statusFilter === 'Eligible') return r.status === 'Fully Eligible';
      if (statusFilter === 'Missing') return r.status === 'Missing Profile Info';
      return true;
    });
  }, [evalResults, statusFilter, scopeFilter]);

  const displayedResults = showAllRows ? filteredResults : filteredResults.slice(0, 30);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 bg-white rounded-lg border border-slate-200 p-5 space-y-4">
          <div className="flex items-center gap-2 pb-2.5 border-b border-slate-100">
            <UserCheck className="w-4 h-4 text-navy-700" />
            <h2 className="text-sm font-semibold text-navy-900">Applicant Parameters</h2>
          </div>

          <div className="space-y-4 text-xs">
            <div>
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>Annual Family Income (₹)</span>
                <span className="text-navy-900 font-bold">₹{income.toLocaleString('en-IN')}</span>
              </div>
              <input
                type="range"
                min={20000}
                max={1000000}
                step={10000}
                value={income}
                onChange={(e) => setIncome(Number(e.target.value))}
                className="w-full accent-blue-700 cursor-pointer"
              />
            </div>

            <div>
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>Academic Percentage</span>
                <span className="text-navy-900 font-bold">{marks.toFixed(1)}%</span>
              </div>
              <input
                type="range"
                min={40}
                max={100}
                step={0.5}
                value={marks}
                onChange={(e) => setMarks(Number(e.target.value))}
                className="w-full accent-blue-700 cursor-pointer"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Category</label>
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full border border-slate-300 rounded p-2 bg-white text-xs"
                >
                  <option value="SC">Scheduled Caste (SC)</option>
                  <option value="ST">Scheduled Tribe (ST)</option>
                  <option value="OBC">Other Backward Class (OBC)</option>
                  <option value="Minority">Minority</option>
                  <option value="EWS">Economically Weaker (EWS)</option>
                  <option value="General">General</option>
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Gender</label>
                <select
                  value={gender}
                  onChange={(e) => setGender(e.target.value)}
                  className="w-full border border-slate-300 rounded p-2 bg-white text-xs"
                >
                  <option value="Female">Female</option>
                  <option value="Male">Male</option>
                  <option value="Other">Other</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Education Level</label>
              <select
                value={educationLevel}
                onChange={(e) => setEducationLevel(e.target.value)}
                className="w-full border border-slate-300 rounded p-2 bg-white text-xs"
              >
                <option value="Pre-Matric / Secondary (IX-X)">Pre-Matric (Classes IX–X)</option>
                <option value="Post-Matric / Higher Secondary & Above">Post-Matric (XI–XII &amp; Degree)</option>
                <option value="Technical Degree / Diploma">Technical Degree / Diploma</option>
                <option value="Undergraduate / Postgraduate">Undergraduate / Postgraduate</option>
                <option value="Doctoral / Research Fellowship">Doctoral / Ph.D / Research</option>
              </select>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 mb-1">Domicile State / UT (Optional)</label>
              <select
                value={domicileState}
                onChange={(e) => setDomicileState(e.target.value)}
                className="w-full border border-slate-300 rounded p-2 bg-white text-xs"
              >
                <option value="All">All India / Not Specified</option>
                {INDIAN_STATES_UTS.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Course / Stream Focus</label>
                <select
                  value={courseType}
                  onChange={(e) => setCourseType(e.target.value)}
                  className="w-full border border-slate-300 rounded p-2 bg-white text-xs"
                >
                  <option value="Any">Any / General Academic</option>
                  <option value="School (Class IX-XII)">School (Class IX–XII)</option>
                  <option value="General Degree / UG-PG">General Degree (UG / PG)</option>
                  <option value="Technical / Engineering">Technical / Engineering (AICTE)</option>
                  <option value="Professional / Medical">Professional / Medical</option>
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Institution Type</label>
                <select
                  value={institutionType}
                  onChange={(e) => setInstitutionType(e.target.value)}
                  className="w-full border border-slate-300 rounded p-2 bg-white text-xs"
                >
                  <option value="All">All Recognised / Any</option>
                  <option value="Government School">Government / Local Body School</option>
                  <option value="Government-Aided">Government-Aided Institution</option>
                  <option value="Private Unaided School">Private Unaided School</option>
                  <option value="Government / AICTE College">Government / AICTE-Approved College</option>
                  <option value="Private Recognised College">Private Recognised College (AISHE/NSP)</option>
                </select>
              </div>
            </div>

            <label className="flex items-center gap-2 cursor-pointer pt-1">
              <input
                type="checkbox"
                checked={isPwD}
                onChange={(e) => setIsPwD(e.target.checked)}
                className="w-4 h-4 accent-blue-700 rounded"
              />
              <span className="font-semibold text-slate-700">Specially Abled (PwD ≥ 40%)</span>
            </label>

            <button
              onClick={runEvaluation}
              disabled={evaluating}
              className="w-full py-2.5 px-4 rounded-md text-xs font-semibold text-white bg-navy-900 hover:bg-navy-800 transition-colors flex items-center justify-center gap-2 cursor-pointer"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>{evaluating ? 'Evaluating...' : 'Evaluate Eligible Schemes'}</span>
            </button>
          </div>
        </div>

        <div className="lg:col-span-7 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 px-1">
            <h2 className="text-sm font-semibold text-navy-900">
              Evaluated Schemes ({evalResults.length} Total · Showing {displayedResults.length} of {filteredResults.length})
            </h2>
            <div className="flex flex-wrap items-center gap-2 text-[11px]">
              {[
                { key: 'Matched', label: `Relevant (${counts.eligible + counts.missing + counts.partial})` },
                { key: 'Eligible', label: `Eligible (${counts.eligible})` },
                { key: 'Missing', label: `Needs State (${counts.missing})` },
                { key: 'All', label: `All (${evalResults.length})` },
              ].map((tab) => (
                <button
                  key={tab.key}
                  onClick={() => {
                    setStatusFilter(tab.key);
                    setShowAllRows(false);
                  }}
                  className={`px-2 py-1 rounded border cursor-pointer font-medium ${
                    statusFilter === tab.key
                      ? 'bg-navy-900 text-white border-navy-900'
                      : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
              <select
                value={scopeFilter}
                onChange={(e) => setScopeFilter(e.target.value)}
                className="px-2 py-1 rounded border border-slate-200 bg-white text-slate-700 font-medium cursor-pointer"
              >
                <option value="All">Central + State</option>
                <option value="Central">Central Only</option>
                <option value="State">State Only</option>
              </select>
            </div>
          </div>

          <div className="space-y-3 max-h-[580px] overflow-y-auto pr-1">
            {evaluating ? (
              <div className="p-10 text-center text-slate-400 text-xs bg-white rounded-lg border border-slate-200">
                Evaluating rule criteria across all Central &amp; State schemes...
              </div>
            ) : displayedResults.length === 0 ? (
              <div className="p-10 text-center text-slate-400 text-xs bg-white rounded-lg border border-slate-200">
                No schemes match this status filter. Try selecting "All" or updating Domicile State.
              </div>
            ) : (
              displayedResults.map((res) => (
                <div
                  key={res.scheme_id}
                  className={`p-4 rounded-lg border bg-white ${
                    res.status === 'Fully Eligible'
                      ? 'border-emerald-300'
                      : res.status === 'Missing Profile Info'
                      ? 'border-blue-300'
                      : res.status === 'Partially Eligible'
                      ? 'border-amber-200'
                      : 'border-slate-200 opacity-80'
                  }`}
                >
                  <div className="flex items-start justify-between gap-3 mb-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-[10px] font-mono font-semibold text-slate-600 bg-slate-100 px-1.5 py-0.5 rounded">
                          {res.scheme_code}
                        </span>
                        <span
                          className={`text-[10px] font-semibold px-1.5 py-0.5 rounded border ${
                            res.scheme_scope === 'State'
                              ? 'bg-teal-50 text-teal-800 border-teal-200'
                              : 'bg-amber-50 text-amber-800 border-amber-200'
                          }`}
                        >
                          {res.scheme_scope || 'Central'} · {res.eligible_states || 'All India'}
                        </span>
                        {res.academic_year && (
                          <span className="text-[10px] text-slate-500 bg-slate-50 border border-slate-200 px-1.5 py-0.5 rounded">
                            AY {res.academic_year}
                          </span>
                        )}
                      </div>
                      <h3 className="text-sm font-bold text-navy-900 mt-1">{res.scheme_name}</h3>
                      <p className="text-xs text-slate-500">
                        {res.ministry}{res.source_type ? ` · ${res.source_type}` : ''}
                      </p>
                    </div>

                    <div className="text-right shrink-0">
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold ${
                          res.status === 'Fully Eligible'
                            ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                            : res.status === 'Missing Profile Info'
                            ? 'bg-blue-50 text-blue-800 border border-blue-200'
                            : res.status === 'Partially Eligible'
                            ? 'bg-amber-50 text-amber-800 border border-amber-200'
                            : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {res.status}
                      </span>
                      <div className="text-xs font-bold text-navy-900 mt-1">
                        {res.grant_amount_annual_inr > 0
                          ? `₹${Number(res.grant_amount_annual_inr).toLocaleString('en-IN')}/yr`
                          : 'Variable / Fee Waiver'}
                      </div>
                    </div>
                  </div>

                  {res.reasons.length > 0 && (
                    <div className="mt-2 space-y-1">
                      {res.reasons.map((r: string, idx: number) => (
                        <div key={idx} className="flex items-center gap-1.5 text-xs text-emerald-800">
                          <CheckCircle2 className="w-3.5 h-3.5 shrink-0 text-emerald-600" />
                          <span>{r}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {Array.isArray(res.missing_criteria) && res.missing_criteria.length > 0 && (
                    <div className="mt-2 space-y-1 pt-1.5 border-t border-slate-100">
                      {res.missing_criteria.map((m: string, idx: number) => (
                        <div key={idx} className="flex items-center gap-1.5 text-xs text-blue-700">
                          <AlertTriangle className="w-3.5 h-3.5 shrink-0 text-blue-500" />
                          <span>Missing criterion: {m}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {res.blocks.length > 0 && (
                    <div className="mt-2 space-y-1 pt-1.5 border-t border-slate-100">
                      {res.blocks.map((b: string, idx: number) => (
                        <div key={idx} className="flex items-center gap-1.5 text-xs text-red-700">
                          <XCircle className="w-3.5 h-3.5 shrink-0 text-red-500" />
                          <span>{b}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {(res.course_focus || res.application_deadline || res.benefit_summary) && (
                    <div className="mt-2.5 pt-2 border-t border-slate-100 space-y-1 text-[11px] text-slate-600">
                      {res.benefit_summary && (
                        <div>
                          <strong className="text-slate-700">Benefits:</strong> {res.benefit_summary}
                        </div>
                      )}
                      <div className="flex flex-wrap gap-3">
                        {res.course_focus && (
                          <span>
                            <strong className="text-slate-700">Course Focus:</strong> {res.course_focus}
                          </span>
                        )}
                        {res.application_deadline && (
                          <span>
                            <strong className="text-slate-700">Portal Cycle:</strong> {res.application_deadline}
                          </span>
                        )}
                      </div>
                    </div>
                  )}

                  <div className="mt-3 pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                    {Array.isArray(res.required_documents) && res.required_documents.length > 0 && (
                      <span className="truncate max-w-md">
                        <strong className="text-slate-600">Documents:</strong> {res.required_documents.join(', ')}
                      </span>
                    )}
                    <a
                      href={res.website_url || res.source_url || 'https://scholarships.gov.in'}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-blue-700 hover:underline shrink-0"
                    >
                      <span>Official Portal</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                </div>
              ))
            )}
            {!evaluating && !showAllRows && filteredResults.length > 30 && (
              <div className="pt-2 text-center">
                <button
                  onClick={() => setShowAllRows(true)}
                  className="px-4 py-1.5 rounded border border-slate-300 bg-white hover:bg-slate-50 text-xs font-semibold text-navy-900 cursor-pointer"
                >
                  Show All {filteredResults.length} Matching Schemes
                </button>
              </div>
            )}
          </div>

          <div className="flex items-start gap-2 p-3 rounded-md bg-slate-50 border border-slate-200 text-[11px] text-slate-600">
            <Info className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
            <span>
              Indicative eligibility check based on documented NSP/AICTE/UGC criteria. ScholarInsight does not submit applications or determine final government approval.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
