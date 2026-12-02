import React, { useState, useEffect } from 'react';
import Plot from 'react-plotly.js';
import { api } from '@/services/api';
import { Sliders, Sparkles, GitCompare, AlertCircle } from 'lucide-react';
import { ChartCard } from '@/components/ui/ChartCard';

export const FundingAnalytics: React.FC = () => {
  const [scenarioName, setScenarioName] = useState<string>('Baseline Proxy Scenario');
  const [incomeCap, setIncomeCap] = useState<number>(250000);
  const [meritCutoff, setMeritCutoff] = useState<number>(60.0);
  const [coverageRate, setCoverageRate] = useState<number>(75.0);
  const [allocatedBudgetCr, setAllocatedBudgetCr] = useState<number>(6500.0);
  const [avgGrantInr, setAvgGrantInr] = useState<number>(22500);

  const [simResult, setSimResult] = useState<any>(null);
  const [simulating, setSimulating] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [savedScenarios, setSavedScenarios] = useState<any[]>([]);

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
                    <p className="text-xs text-slate-500">Modelled Demographic Proxy Output</p>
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
                  config={{ displayModeBar: false, responsive: true }}
                />
              </ChartCard>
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
