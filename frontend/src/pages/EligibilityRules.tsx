import React, { useState, useEffect } from 'react';
import { useOutletContext } from 'react-router-dom';
import { api } from '@/services/api';
import { CheckCircle2, AlertTriangle, XCircle, UserCheck, Sparkles, Info, ExternalLink } from 'lucide-react';

export const EligibilityRules: React.FC = () => {
  const outlet = useOutletContext<{ statesList?: Array<{ name: string; code: string }> }>() || {};
  const statesList = outlet.statesList || [];

  const [income, setIncome] = useState<number>(200000);
  const [marks, setMarks] = useState<number>(68.5);
  const [category, setCategory] = useState<string>('SC');
  const [gender, setGender] = useState<string>('Female');
  const [educationLevel, setEducationLevel] = useState<string>('Post-Matric / Higher Secondary & Above');
  const [domicileState, setDomicileState] = useState<string>('All');
  const [isPwD, setIsPwD] = useState<boolean>(false);
  const [evalResults, setEvalResults] = useState<any[]>([]);
  const [evaluating, setEvaluating] = useState<boolean>(false);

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
        is_differently_abled: isPwD,
      });
      setEvalResults(results || []);
    } catch (err) {
      console.error(err);
    } finally {
      setEvaluating(false);
    }
  };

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
                  <option value="General">General / EWS</option>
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
                {statesList.map((st) => (
                  <option key={st.code} value={st.name}>
                    {st.name}
                  </option>
                ))}
              </select>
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
          <div className="flex items-center justify-between px-1">
            <h2 className="text-sm font-semibold text-navy-900">
              Matched Schemes ({evalResults.length})
            </h2>
            <div className="flex items-center gap-3 text-xs">
              <span className="flex items-center gap-1 text-emerald-700 font-medium">
                <CheckCircle2 className="w-3.5 h-3.5" /> Eligible
              </span>
              <span className="flex items-center gap-1 text-amber-700 font-medium">
                <AlertTriangle className="w-3.5 h-3.5" /> Partial
              </span>
              <span className="flex items-center gap-1 text-red-600 font-medium">
                <XCircle className="w-3.5 h-3.5" /> Not Eligible
              </span>
            </div>
          </div>

          <div className="space-y-3 max-h-[580px] overflow-y-auto pr-1">
            {evaluating ? (
              <div className="p-10 text-center text-slate-400 text-xs bg-white rounded-lg border border-slate-200">
                Evaluating rule criteria...
              </div>
            ) : (
              evalResults.map((res) => (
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
                        ₹{res.grant_amount_annual_inr.toLocaleString('en-IN')}/yr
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
