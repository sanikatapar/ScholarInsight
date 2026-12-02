import React, { useState, useEffect, useMemo } from 'react';
import { useOutletContext } from 'react-router-dom';
import Plot from 'react-plotly.js';
import { api } from '@/services/api';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { Sliders, Sparkles, GitCompare, AlertCircle, MapPin, Layers, Scale } from 'lucide-react';
import { ChartCard } from '@/components/ui/ChartCard';

export const FundingAnalytics: React.FC = () => {
  const outletCtx = useOutletContext<any>() || {};
  const ctxStatesList: any[] = Array.isArray(outletCtx.statesList) ? outletCtx.statesList : [];

  const [scenarioName, setScenarioName] = useState<string>('Baseline Proxy Scenario');
  const [targetState, setTargetState] = useState<string>('All');
  const [targetDistrict, setTargetDistrict] = useState<string>('All');
  const [districtOptions, setDistrictOptions] = useState<string[]>([]);
  const [incomeCap, setIncomeCap] = useState<number>(250000);
  const [meritCutoff, setMeritCutoff] = useState<number>(60.0);
  const [coverageRate, setCoverageRate] = useState<number>(75.0);
  const [allocatedBudgetCr, setAllocatedBudgetCr] = useState<number>(6500.0);
  const [avgGrantInr, setAvgGrantInr] = useState<number>(22500);
  const [infraShare, setInfraShare] = useState<number>(25);
  const [digitalShare, setDigitalShare] = useState<number>(20);
  const [teacherShare, setTeacherShare] = useState<number>(15);
  const [scholarshipShare, setScholarshipShare] = useState<number>(40);

  const [simResult, setSimResult] = useState<any>(null);
  const [simulating, setSimulating] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [savedScenarios, setSavedScenarios] = useState<any[]>([]);

  const totalPillarShare = infraShare + digitalShare + teacherShare + scholarshipShare;

  const normalizePillars = () => {
    if (totalPillarShare <= 0) {
      setInfraShare(25);
      setDigitalShare(20);
      setTeacherShare(15);
      setScholarshipShare(40);
      return;
    }
    const i = Math.round((infraShare / totalPillarShare) * 100);
    const d = Math.round((digitalShare / totalPillarShare) * 100);
    const t = Math.round((teacherShare / totalPillarShare) * 100);
    const s = Math.max(0, 100 - i - d - t);
    setInfraShare(i);
    setDigitalShare(d);
    setTeacherShare(t);
    setScholarshipShare(s);
  };

  useEffect(() => {
    setTargetDistrict('All');
    if (targetState === 'All') {
      setDistrictOptions([]);
      return;
    }
    let cancelled = false;
    api
      .getDistricts({ state: targetState, limit: 700 })
      .then((res: any) => {
        if (cancelled) return;
        const rows = Array.isArray(res) ? res : res?.districts || res?.items || [];
        const names = Array.from(
          new Set(
            rows
              .map((r: any) => r.district_name || r.name || r.district)
              .filter((n: any) => typeof n === 'string' && n.trim().length > 0)
          )
        ).sort() as string[];
        setDistrictOptions(names);
      })
      .catch(() => {
        if (!cancelled) setDistrictOptions([]);
      });
    return () => {
      cancelled = true;
    };
  }, [targetState]);

  useEffect(() => {
    runSimulation();
    loadSavedScenarios();
  }, []);

  const loadSavedScenarios = async () => {
    try {
      const data = await api.getFundingScenarios();
      setSavedScenarios(data || []);
    } catch (err) {
      console.error('Failed to load saved scenarios:', err);
    }
  };

  const runSimulation = async () => {
    if (allocatedBudgetCr < 0 || !Number.isFinite(allocatedBudgetCr)) {
      setError('Available budget must be zero or greater.');
      return;
    }
    if (avgGrantInr <= 0 || !Number.isFinite(avgGrantInr)) {
      setError('Assumed grant per student must be greater than zero.');
      return;
    }
    setSimulating(true);
    setError(null);
    try {
      const res = await api.simulateFunding({
        scenario_name: scenarioName,
        income_ceiling_inr: incomeCap,
        merit_cutoff_pct: meritCutoff,
        coverage_rate_pct: coverageRate,
        total_budget_allocated_inr: allocatedBudgetCr * 10000000,
        avg_grant_inr: avgGrantInr,
        target_state: targetState === 'All' ? null : targetState,
        target_district: targetDistrict === 'All' ? null : targetDistrict,
        infra_share_pct: infraShare,
        digital_share_pct: digitalShare,
        teacher_share_pct: teacherShare,
        scholarship_share_pct: scholarshipShare,
      });
      setSimResult(res);
      loadSavedScenarios();
    } catch (err: any) {
      setError(err.message || 'Simulation failed.');
    } finally {
      setSimulating(false);
    }
  };

  const topStates = simResult?.state_breakdown?.slice(0, 12) || [];
  const stateOptions = useMemo(() => {
    if (ctxStatesList.length > 0) {
      return ctxStatesList.map((st: any) => (typeof st === 'string' ? st : st.name)).filter(Boolean);
    }
    return (simResult?.state_breakdown || []).map((s: any) => s.state_name).filter(Boolean).sort();
  }, [ctxStatesList, simResult]);

  return (
    <div className="space-y-4">
      <div className="text-[11px] text-slate-400">
        Scenario output uses Census 2011 &amp; U-DISE 2015–16 demographic proxy baselines.
      </div>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded text-xs text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Levers */}
        <div className="lg:col-span-4 bg-white rounded-lg border border-slate-200 p-5 space-y-4">
          <div className="flex items-center gap-2 pb-2.5 border-b border-slate-100">
            <Sliders className="w-4 h-4 text-navy-700" />
            <h2 className="text-sm font-semibold text-navy-900">Policy Parameters</h2>
          </div>

          <div className="space-y-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Scenario Name</label>
              <input
                type="text"
                value={scenarioName}
                onChange={(e) => setScenarioName(e.target.value)}
                className="w-full border border-slate-300 rounded p-2 bg-white text-xs font-medium"
              />
            </div>

            {/* Scope Filter: State & District */}
            <div className="p-3 rounded border border-slate-200 bg-slate-50/70 space-y-2.5">
              <div className="flex items-center gap-1.5 font-semibold text-navy-900">
                <MapPin className="w-3.5 h-3.5 text-teal-700" />
                <span>Geographic Policy Scope</span>
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-600 mb-1">Target State / UT</label>
                <select
                  value={targetState}
                  onChange={(e) => setTargetState(e.target.value)}
                  className="w-full border border-slate-300 rounded p-1.5 bg-white text-xs"
                >
                  <option value="All">All India (National Scope)</option>
                  {stateOptions.map((stName: string) => (
                    <option key={stName} value={stName}>
                      {stName}
                    </option>
                  ))}
                </select>
              </div>

              {targetState !== 'All' && (
                <div>
                  <label className="block text-[11px] font-medium text-slate-600 mb-1">Target District (Optional)</label>
                  <select
                    value={targetDistrict}
                    onChange={(e) => setTargetDistrict(e.target.value)}
                    className="w-full border border-slate-300 rounded p-1.5 bg-white text-xs"
                  >
                    <option value="All">All Districts in {targetState}</option>
                    {districtOptions.map((dName: string) => (
                      <option key={dName} value={dName}>
                        {dName}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            <div>
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>Annual Income Ceiling</span>
                <span className="text-navy-900 font-bold">₹{incomeCap.toLocaleString('en-IN')}</span>
              </div>
              <input
                type="range"
                min={100000}
                max={800000}
                step={25000}
                value={incomeCap}
                onChange={(e) => setIncomeCap(Number(e.target.value))}
                className="w-full accent-blue-700 cursor-pointer"
              />
            </div>

            <div>
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>Merit Cutoff</span>
                <span className="text-navy-900 font-bold">{meritCutoff}%</span>
              </div>
              <input
                type="range"
                min={45}
                max={80}
                step={5}
                value={meritCutoff}
                onChange={(e) => setMeritCutoff(Number(e.target.value))}
                className="w-full accent-blue-700 cursor-pointer"
              />
            </div>

            <div>
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>Target Take-Up Rate</span>
                <span className="text-navy-900 font-bold">{coverageRate}%</span>
              </div>
              <input
                type="range"
                min={40}
                max={100}
                step={5}
                value={coverageRate}
                onChange={(e) => setCoverageRate(Number(e.target.value))}
                className="w-full accent-blue-700 cursor-pointer"
              />
            </div>

            <div>
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>Proposed Budget (₹ Crores)</span>
                <span className="text-navy-900 font-bold">₹{allocatedBudgetCr.toLocaleString('en-IN')} Cr</span>
              </div>
              <input
                type="number"
                min={0}
                value={allocatedBudgetCr}
                onChange={(e) => setAllocatedBudgetCr(Number(e.target.value))}
                className="w-full border border-slate-300 rounded p-2 bg-white font-mono font-semibold"
              />
            </div>

            <div>
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>Assumed Grant / Student (₹)</span>
                <span className="text-navy-900 font-bold">₹{avgGrantInr.toLocaleString('en-IN')}</span>
              </div>
              <input
                type="number"
                min={1000}
                step={500}
                value={avgGrantInr}
                onChange={(e) => setAvgGrantInr(Number(e.target.value))}
                className="w-full border border-slate-300 rounded p-2 bg-white font-mono font-semibold"
              />
            </div>

            {/* 4-Pillar Sectoral Budget Allocation */}
            <div className="p-3 rounded border border-slate-200 bg-slate-50/70 space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-semibold text-navy-900">
                  <Layers className="w-3.5 h-3.5 text-teal-700" />
                  <span>Sectoral Budget Split</span>
                </span>
                <span
                  className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                    totalPillarShare === 100
                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      : 'bg-amber-50 text-amber-800 border border-amber-200'
                  }`}
                >
                  Total: {totalPillarShare}%
                </span>
              </div>

              {[
                { label: 'School Infrastructure', val: infraShare, set: setInfraShare },
                { label: 'Digital Education', val: digitalShare, set: setDigitalShare },
                { label: 'Teachers & Training', val: teacherShare, set: setTeacherShare },
                { label: 'Student Scholarships', val: scholarshipShare, set: setScholarshipShare },
              ].map((p) => (
                <div key={p.label}>
                  <div className="flex justify-between text-[11px] text-slate-600 mb-0.5">
                    <span>{p.label}</span>
                    <span className="font-bold text-slate-800">{p.val}%</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={100}
                    step={5}
                    value={p.val}
                    onChange={(e) => p.set(Number(e.target.value))}
                    className="w-full accent-teal-700 cursor-pointer h-1.5"
                  />
                </div>
              ))}

              {totalPillarShare !== 100 && (
                <button
                  type="button"
                  onClick={normalizePillars}
                  className="w-full py-1 px-2 rounded text-[11px] font-semibold bg-amber-100 hover:bg-amber-200 text-amber-900 cursor-pointer"
                >
                  Auto-Normalize Pillars to 100%
                </button>
              )}
            </div>

            <button
              onClick={runSimulation}
              disabled={simulating}
              className="w-full py-2.5 px-4 rounded-md text-xs font-semibold text-white bg-navy-900 hover:bg-navy-800 transition-colors flex items-center justify-center gap-2 cursor-pointer"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>{simulating ? 'Simulating...' : 'Run Simulation'}</span>
            </button>
          </div>
        </div>

        {/* Simulation Output + Visual Bar Chart */}
        <div className="lg:col-span-8 space-y-5">
          {simResult && (
            <>
              <div className="bg-white rounded-lg border border-slate-200 p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                  <div>
                    <h3 className="text-sm font-bold text-navy-900">{simResult.scenario_name}</h3>
                    <p className="text-xs text-slate-500">
                      Scope: <strong className="text-slate-700">{simResult.baseline_comparison?.scope_label || 'All India'}</strong>
                      {' '}({simResult.baseline_comparison?.districts_in_scope ?? 680} districts) — Modelled Proxy Output
                    </p>
                  </div>
                  <span
                    className={`px-2.5 py-1 rounded text-xs font-semibold ${
                      simResult.is_deficit
                        ? 'bg-red-50 text-red-800 border border-red-200'
                        : 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                    }`}
                  >
                    {simResult.is_deficit ? 'Projected Deficit' : 'Within Proposed Budget'}
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
                  <div className="p-3.5 rounded border border-slate-200 bg-slate-50">
                    <span className="text-[10px] text-slate-500 uppercase font-semibold block">Potentially Eligible</span>
                    <span className="text-base font-bold text-navy-900">
                      {simResult.estimated_beneficiaries?.toLocaleString('en-IN')}
                    </span>
                    <span className="block text-[10px] text-slate-500 mt-0.5">
                      Funded capacity: {(simResult.funded_beneficiaries_capacity ?? simResult.estimated_beneficiaries)?.toLocaleString('en-IN')}
                    </span>
                  </div>
                  <div className="p-3.5 rounded border border-slate-200 bg-slate-50">
                    <span className="text-[10px] text-slate-500 uppercase font-semibold block">Available Budget</span>
                    <span className="text-base font-bold text-navy-900">
                      ₹{Number(simResult.total_budget_allocated_crores ?? allocatedBudgetCr).toFixed(2)} Cr
                    </span>
                    <span className="block text-[10px] text-slate-500 mt-0.5">
                      ₹{(simResult.avg_grant_inr ?? avgGrantInr).toLocaleString('en-IN')}/student
                    </span>
                  </div>
                  <div className="p-3.5 rounded border border-slate-200 bg-slate-50">
                    <span className="text-[10px] text-slate-500 uppercase font-semibold block">Simulated Demand</span>
                    <span className="text-base font-bold text-blue-700">
                      ₹{(simResult.estimated_disbursement_inr / 10000000).toFixed(2)} Cr
                    </span>
                    <span className="block text-[10px] text-slate-500 mt-0.5">
                      {simResult.budget_utilization_pct ?? 100}% budget usage
                    </span>
                  </div>
                  <div className="p-3.5 rounded border border-slate-200 bg-slate-50">
                    <span className="text-[10px] text-slate-500 uppercase font-semibold block">
                      {simResult.is_deficit ? 'Uncovered Demand' : 'Remaining Budget'}
                    </span>
                    <span className={`text-base font-bold ${simResult.is_deficit ? 'text-red-700' : 'text-emerald-700'}`}>
                      ₹{(
                        simResult.is_deficit
                          ? simResult.estimated_uncovered_demand_crores ?? Math.abs(simResult.variance_crores ?? 0)
                          : simResult.estimated_remaining_budget_crores ?? Math.max(0, simResult.variance_crores ?? 0)
                      ).toFixed(2)} Cr
                    </span>
                    {simResult.is_deficit && (simResult.uncovered_beneficiaries ?? 0) > 0 && (
                      <span className="block text-[10px] text-red-600 mt-0.5">
                        {simResult.uncovered_beneficiaries.toLocaleString('en-IN')} uncovered students
                      </span>
                    )}
                  </div>
                </div>
              </div>

              <ChartCard
                title="Top 12 States by Projected Funding Requirement"
                subtitle="Modelled annual outlay in ₹ Crores under current simulation parameters"
                heightClass="h-72"
                insight={
                  topStates.length > 0
                    ? `${topStates[0].state_name} accounts for the largest modelled demand at ₹${topStates[0].projected_disbursement_crores} Cr across ${topStates[0].projected_beneficiaries.toLocaleString('en-IN')} estimated beneficiaries.`
                    : null
                }
              >
                <Plot
                  data={[
                    {
                      type: 'bar',
                      orientation: 'h',
                      y: [...topStates].reverse().map((s: any) => s.state_name),
                      x: [...topStates].reverse().map((s: any) => s.projected_disbursement_crores),
                      marker: { color: '#1E3A5F' },
                      hovertemplate: '<b>%{y}</b><br>Projected Outlay: ₹%{x:.2f} Cr<extra></extra>',
                    },
                  ]}
                  layout={{
                    autosize: true,
                    height: 270,
                    margin: { l: 120, r: 24, t: 8, b: 36 },
                    paper_bgcolor: 'transparent',
                    plot_bgcolor: 'transparent',
                    xaxis: { title: { text: 'Projected Outlay (₹ Crores)', font: { size: 10.5 } }, gridcolor: '#F1F5F9' },
                    yaxis: { tickfont: { size: 9.5 } },
                  }}
                  useResizeHandler={true}
                  style={{ width: '100%', height: '100%' }}
                  config={PLOT_EXPORT_CONFIG}
                />
              </ChartCard>

              {/* Baseline Reference vs Proposed Budget & 4-Pillar Sectoral Allocation */}
              <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
                {simResult.baseline_comparison && (
                  <div className="xl:col-span-5 bg-white rounded-lg border border-slate-200 p-4 space-y-3">
                    <div className="flex items-center gap-2 pb-2 border-b border-slate-100">
                      <Scale className="w-4 h-4 text-teal-700" />
                      <h4 className="text-xs font-bold text-navy-900 uppercase tracking-wide">
                        NSP Reference vs. Proposed Budget
                      </h4>
                    </div>
                    <div className="space-y-2.5 text-xs">
                      <div className="flex justify-between items-center p-2 rounded bg-slate-50">
                        <span className="text-slate-600">Prorated NSP Scheme Reference</span>
                        <span className="font-bold text-navy-900">
                          ₹{Number(simResult.baseline_comparison.existing_scheme_reference_crores || 0).toLocaleString('en-IN')} Cr
                        </span>
                      </div>
                      <div className="flex justify-between items-center p-2 rounded bg-slate-50">
                        <span className="text-slate-600">Proposed Scenario Budget</span>
                        <span className="font-bold text-blue-700">
                          ₹{Number(simResult.baseline_comparison.proposed_budget_crores || 0).toLocaleString('en-IN')} Cr
                        </span>
                      </div>
                      <div className="flex justify-between items-center p-2 rounded bg-slate-50">
                        <span className="text-slate-600">Variance vs. Reference Baseline</span>
                        <span
                          className={`font-bold ${
                            (simResult.baseline_comparison.difference_vs_reference_crores || 0) >= 0
                              ? 'text-emerald-700'
                              : 'text-amber-700'
                          }`}
                        >
                          {(simResult.baseline_comparison.difference_vs_reference_crores || 0) >= 0 ? '+' : ''}
                          ₹{Number(simResult.baseline_comparison.difference_vs_reference_crores || 0).toLocaleString('en-IN')} Cr
                        </span>
                      </div>
                    </div>
                    <p className="text-[11px] text-slate-500 leading-relaxed">
                      {simResult.baseline_comparison.note}
                    </p>
                  </div>
                )}

                {simResult.sector_allocation && (
                  <div className="xl:col-span-7 bg-white rounded-lg border border-slate-200 p-4 space-y-3">
                    <div className="flex items-center justify-between pb-2 border-b border-slate-100">
                      <span className="inline-flex items-center gap-2 text-xs font-bold text-navy-900 uppercase tracking-wide">
                        <Layers className="w-4 h-4 text-teal-700" />
                        4-Pillar Sectoral Budget Allocation
                      </span>
                      <span className="text-[11px] text-slate-500">Normalized from proposed outlay</span>
                    </div>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                      {[
                        { key: 'infrastructure', label: 'Infrastructure', color: 'border-l-amber-600' },
                        { key: 'digital_education', label: 'Digital Edu', color: 'border-l-blue-600' },
                        { key: 'teachers_training', label: 'Teachers', color: 'border-l-emerald-600' },
                        { key: 'student_scholarships', label: 'Scholarships', color: 'border-l-teal-700' },
                      ].map((item) => {
                        const sec = simResult.sector_allocation[item.key] || { share_pct: 0, amount_crores: 0 };
                        return (
                          <div key={item.key} className={`p-2.5 rounded border border-slate-200 border-l-4 ${item.color} bg-slate-50/60`}>
                            <div className="text-[10px] font-semibold text-slate-500 uppercase">{item.label}</div>
                            <div className="text-sm font-bold text-navy-900 mt-0.5">
                              ₹{Number(sec.amount_crores || 0).toLocaleString('en-IN')} Cr
                            </div>
                            <div className="text-[11px] text-slate-600">{sec.share_pct}% share</div>
                          </div>
                        );
                      })}
                    </div>
                    <Plot
                      data={[
                        {
                          type: 'bar',
                          orientation: 'h',
                          y: ['Student Scholarships', 'Teachers & Training', 'Digital Education', 'Infrastructure'],
                          x: [
                            simResult.sector_allocation.student_scholarships?.amount_crores || 0,
                            simResult.sector_allocation.teachers_training?.amount_crores || 0,
                            simResult.sector_allocation.digital_education?.amount_crores || 0,
                            simResult.sector_allocation.infrastructure?.amount_crores || 0,
                          ],
                          marker: { color: ['#0f766e', '#059669', '#1d4ed8', '#d97706'] },
                          text: [
                            `${simResult.sector_allocation.student_scholarships?.share_pct || 0}%`,
                            `${simResult.sector_allocation.teachers_training?.share_pct || 0}%`,
                            `${simResult.sector_allocation.digital_education?.share_pct || 0}%`,
                            `${simResult.sector_allocation.infrastructure?.share_pct || 0}%`,
                          ],
                          textposition: 'auto',
                        },
                      ]}
                      layout={{
                        height: 155,
                        margin: { l: 135, r: 20, t: 8, b: 30 },
                        paper_bgcolor: 'transparent',
                        plot_bgcolor: 'transparent',
                        font: { size: 10.5, color: '#334155' },
                        xaxis: { title: { text: 'Allocated Outlay (₹ Crores)', font: { size: 10 } }, gridcolor: '#F1F5F9' },
                      }}
                      config={PLOT_EXPORT_CONFIG}
                      style={{ width: '100%' }}
                    />
                  </div>
                )}
              </div>

              {/* High-Priority Districts Need Ranking Table */}
              {Array.isArray(simResult.high_priority_districts) && simResult.high_priority_districts.length > 0 && (
                <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-100">
                    <h4 className="text-xs font-bold text-navy-900 uppercase tracking-wide">
                      High-Priority Districts in Scope (UDISE+ Gap &amp; Demand Priority Ranking)
                    </h4>
                    <span className="text-[11px] text-slate-500">
                      Ranked by composite infrastructure gap, digital gap, &amp; secondary dropout
                    </span>
                  </div>
                  <div className="overflow-x-auto max-h-64">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 uppercase text-[10px]">
                        <tr>
                          <th className="py-2 px-2.5">District (State)</th>
                          <th className="py-2 px-2.5 text-right">Est. Beneficiaries</th>
                          <th className="py-2 px-2.5 text-right">Outlay (₹ Cr)</th>
                          <th className="py-2 px-2.5 text-right">Infra Gap</th>
                          <th className="py-2 px-2.5 text-right">Digital Gap</th>
                          <th className="py-2 px-2.5 text-right">Dropout</th>
                          <th className="py-2 px-2.5 text-right">Priority Score</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 text-slate-700">
                        {simResult.high_priority_districts.map((d: any, idx: number) => (
                          <tr key={`${d.state_name}-${d.district_name}-${idx}`} className="hover:bg-slate-50">
                            <td className="py-2 px-2.5">
                              <span className="font-semibold text-navy-900">{d.district_name}</span>
                              <span className="text-[11px] text-slate-500 ml-1">({d.state_name})</span>
                            </td>
                            <td className="py-2 px-2.5 text-right font-mono text-[11px]">
                              {Number(d.projected_beneficiaries || 0).toLocaleString('en-IN')}
                            </td>
                            <td className="py-2 px-2.5 text-right font-semibold text-blue-700">
                              ₹{Number(d.projected_disbursement_crores || 0).toFixed(2)}
                            </td>
                            <td className="py-2 px-2.5 text-right">{d.infra_gap_pct}%</td>
                            <td className="py-2 px-2.5 text-right">{d.digital_gap_pct}%</td>
                            <td className="py-2 px-2.5 text-right">{d.secondary_dropout_pct}%</td>
                            <td className="py-2 px-2.5 text-right">
                              <span className="px-1.5 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 font-bold text-[11px]">
                                {d.priority_score}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>

        {/* Scenario Comparison Table */}
      <div className="bg-white rounded-lg border border-slate-200 p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-slate-100">
          <div className="flex items-center gap-2">
            <GitCompare className="w-4 h-4 text-navy-700" />
            <h3 className="text-sm font-semibold text-navy-900">Recorded Simulation Scenarios</h3>
          </div>
          <span className="text-[11px] text-slate-500">
            Assumptions: school-age share = 30% of Census population; demographic proxy take-up scaled by income &amp; merit parameters (simulation only).
          </span>
        </div>

        {savedScenarios.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 uppercase text-[10px]">
                <tr>
                  <th className="py-2.5 px-3">Scenario</th>
                  <th className="py-2.5 px-3">Scope</th>
                  <th className="py-2.5 px-3 text-right">Income Cap</th>
                  <th className="py-2.5 px-3 text-right">Merit Cutoff</th>
                  <th className="py-2.5 px-3 text-right">Take-Up</th>
                  <th className="py-2.5 px-3 text-right">Budget (₹ Cr)</th>
                  <th className="py-2.5 px-3 text-right">Est. Demand (₹ Cr)</th>
                  <th className="py-2.5 px-3 text-right">Balance (₹ Cr)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                {savedScenarios.map((sc: any) => (
                  <tr key={sc.id} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-semibold text-navy-900">{sc.scenario_name}</td>
                    <td className="py-2.5 px-3 text-slate-600">{sc.scope || 'All India'}</td>
                    <td className="py-2.5 px-3 text-right">₹{sc.income_ceiling_inr?.toLocaleString('en-IN')}</td>
                    <td className="py-2.5 px-3 text-right">{sc.merit_cutoff_pct}%</td>
                    <td className="py-2.5 px-3 text-right">{sc.coverage_rate_pct}%</td>
                    <td className="py-2.5 px-3 text-right">₹{sc.budget_allocated_crores?.toFixed(2)}</td>
                    <td className="py-2.5 px-3 text-right font-semibold text-blue-700">₹{sc.projected_disbursement_crores?.toFixed(2)}</td>
                    <td className={`py-2.5 px-3 text-right font-semibold ${sc.is_deficit ? 'text-red-700' : 'text-emerald-700'}`}>
                      {sc.variance_crores >= 0 ? '+' : ''}₹{sc.variance_crores?.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="py-6 text-center text-slate-400 text-xs">Run a simulation to compare scenarios.</div>
        )}
      </div>
    </div>
  );
};
