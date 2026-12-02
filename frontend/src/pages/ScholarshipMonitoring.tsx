import React, { useState, useEffect, useMemo } from 'react';
import Plot from 'react-plotly.js';
import { api } from '@/services/api';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import {
  Activity,
  Award,
  IndianRupee,
  AlertTriangle,
  Users,
  CheckCircle2,
  ExternalLink,
  Search,
  Info,
} from 'lucide-react';

export const ScholarshipMonitoring: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [onlyPriority, setOnlyPriority] = useState<boolean>(false);
  const [stateSearch, setStateSearch] = useState<string>('');

  useEffect(() => {
    const loadMonitoring = async () => {
      try {
        setLoading(true);
        setError(null);
        const res = await api.getScholarshipMonitoring();
        setData(res);
      } catch (err: any) {
        setError(err.message || 'Failed to load scholarship monitoring metrics.');
      } finally {
        setLoading(false);
      }
    };
    loadMonitoring();
  }, []);

  const filteredStates = useMemo(() => {
    const list = data?.state_coverage || [];
    return list.filter((st: any) => {
      if (onlyPriority && !st.priority_outreach) return false;
      if (stateSearch.trim()) {
        const q = stateSearch.toLowerCase();
        return (
          st.state_name.toLowerCase().includes(q) ||
          (st.priority_notes || '').toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [data, onlyPriority, stateSearch]);

  if (loading) {
    return (
      <div className="bg-white border border-slate-200 rounded-md p-8 text-center text-xs text-slate-500">
        Loading scholarship coverage & state outreach analytics...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-md p-5 text-xs text-red-700">
        {error || 'No monitoring data available.'}
      </div>
    );
  }

  const priorityCount = (data.state_coverage || []).filter((s: any) => s.priority_outreach).length;
  const totalStates = (data.state_coverage || []).length;
  const schemes = data.schemes || [];
  const validMatrixStates = (data.state_coverage || []).filter(
    (s: any) => s.aishe_ger_pct != null && s.secondary_dropout_pct != null
  );
  const priorityStates = validMatrixStates.filter((s: any) => s.priority_outreach);
  const standardStates = validMatrixStates.filter((s: any) => !s.priority_outreach);

  return (
    <div className="space-y-6">
      {/* Official PFMS / Observed Data Transparency Banner */}
      <div className="bg-amber-50/80 border border-amber-200 rounded-md px-4 py-3 flex items-start gap-3 text-xs text-amber-950">
        <Info className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
        <div>
          <strong className="font-semibold">Monitoring & Provenance Disclosure: </strong>
          {data.official_tracking_disclosure}
        </div>
      </div>

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200 rounded-md p-4">
          <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
            <span>Total Active Schemes</span>
            <Award className="w-4 h-4 text-teal-700" />
          </div>
          <div className="text-2xl font-bold text-navy-900">{data.total_schemes}</div>
          <p className="text-[11px] text-slate-500 mt-1">
            {data.central_schemes_count ?? 0} Central · {data.state_schemes_count ?? 0} State/UT Schemes
          </p>
        </div>

        <div className="bg-white border border-slate-200 rounded-md p-4">
          <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
            <span>Documented Reference Budget</span>
            <IndianRupee className="w-4 h-4 text-emerald-700" />
          </div>
          <div className="text-2xl font-bold text-navy-900">
            ₹{Number(data.total_reference_budget_crores || 0).toLocaleString('en-IN')} Cr
          </div>
          <p className="text-[11px] text-slate-500 mt-1">
            Disbursed Ref: ₹{Number(data.total_reference_disbursed_crores || 0).toLocaleString('en-IN')} Cr
          </p>
        </div>

        <div className="bg-white border border-slate-200 rounded-md p-4">
          <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
            <span>Reference Target Slots</span>
            <Users className="w-4 h-4 text-blue-700" />
          </div>
          <div className="text-2xl font-bold text-navy-900">
            {Number(data.total_reference_beneficiaries || 0).toLocaleString('en-IN')}
          </div>
          <p className="text-[11px] text-slate-500 mt-1">Cumulative ministry scheme target seats</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-md p-4">
          <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
            <span>Priority Outreach States</span>
            <AlertTriangle className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-bold text-amber-700">
            {priorityCount} / {totalStates}
          </div>
          <p className="text-[11px] text-slate-500 mt-1">Dropout &gt;12%, GER &lt;25%, or SC/ST ≥35%</p>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Chart 1: Scheme Grant vs Income Ceiling */}
        <div className="bg-white border border-slate-200 rounded-md p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-1">
            Scheme Annual Grant vs. Family Income Ceiling
          </h3>
          <p className="text-[11px] text-slate-500 mb-3">
            Comparing annual stipend benefit (₹K) against parental income cap (₹ Lakhs) across tracked central schemes
          </p>
          <Plot
            data={[
              {
                type: 'bar',
                name: 'Annual Grant (₹ Thousands)',
                x: schemes.map((s: any) => s.code),
                y: schemes.map((s: any) => Math.round((s.grant_amount_annual_inr || 0) / 1000)),
                marker: { color: '#0f766e' },
                text: schemes.map((s: any) => `₹${((s.grant_amount_annual_inr || 0) / 1000).toFixed(0)}k`),
                textposition: 'auto',
              },
              {
                type: 'bar',
                name: 'Income Ceiling (₹ Lakhs / 10)',
                x: schemes.map((s: any) => s.code),
                y: schemes.map((s: any) => Number(((s.annual_income_ceiling_inr || 0) / 10000).toFixed(1))),
                marker: { color: '#d97706' },
                text: schemes.map((s: any) => `₹${((s.annual_income_ceiling_inr || 0) / 100000).toFixed(1)}L`),
                textposition: 'auto',
              },
            ]}
            layout={{
              height: 320,
              margin: { l: 45, r: 15, t: 20, b: 65 },
              barmode: 'group',
              paper_bgcolor: 'rgba(0,0,0,0)',
              plot_bgcolor: 'rgba(0,0,0,0)',
              font: { family: 'Inter, system-ui, sans-serif', size: 11, color: '#334155' },
              legend: { orientation: 'h', y: 1.12 },
              xaxis: { tickangle: -20 },
              yaxis: { title: { text: 'Scaled Value (₹K Grant / ₹10K Ceiling)' }, gridcolor: '#f1f5f9' },
            }}
            config={PLOT_EXPORT_CONFIG}
            style={{ width: '100%' }}
          />
        </div>

        {/* Chart 2: Outreach Matrix */}
        <div className="bg-white border border-slate-200 rounded-md p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-1">
            State Retention Need: Secondary Dropout vs. Higher Ed GER
          </h3>
          <p className="text-[11px] text-slate-500 mb-3">
            Observed UDISE+ (2025–26) Secondary Dropout % plotted against AISHE (2023–24) GER % across States &amp; UTs
          </p>
          <Plot
            data={[
              {
                type: 'scatter',
                mode: 'markers',
                name: 'Priority Outreach',
                x: priorityStates.map((s: any) => s.aishe_ger_pct),
                y: priorityStates.map((s: any) => s.secondary_dropout_pct),
                text: priorityStates.map(
                  (s: any) =>
                    `${s.state_name}<br>GER: ${s.aishe_ger_pct}% | Dropout: ${s.secondary_dropout_pct}%<br>${s.priority_notes}`
                ),
                hoverinfo: 'text',
                marker: { color: '#d97706', size: 10, line: { color: '#78350f', width: 1 } },
              },
              {
                type: 'scatter',
                mode: 'markers',
                name: 'Standard Baseline',
                x: standardStates.map((s: any) => s.aishe_ger_pct),
                y: standardStates.map((s: any) => s.secondary_dropout_pct),
                text: standardStates.map(
                  (s: any) =>
                    `${s.state_name}<br>GER: ${s.aishe_ger_pct}% | Dropout: ${s.secondary_dropout_pct}%`
                ),
                hoverinfo: 'text',
                marker: { color: '#0f766e', size: 9, line: { color: '#134e4a', width: 1 } },
              },
            ]}
            layout={{
              height: 320,
              margin: { l: 50, r: 15, t: 20, b: 45 },
              paper_bgcolor: 'rgba(0,0,0,0)',
              plot_bgcolor: 'rgba(0,0,0,0)',
              font: { family: 'Inter, system-ui, sans-serif', size: 11, color: '#334155' },
              legend: { orientation: 'h', y: 1.12 },
              xaxis: { title: { text: 'AISHE Gross Enrolment Ratio (%)' }, gridcolor: '#f1f5f9' },
              yaxis: { title: { text: 'UDISE+ Secondary Dropout (%)' }, gridcolor: '#f1f5f9' },
            }}
            config={PLOT_EXPORT_CONFIG}
            style={{ width: '100%' }}
          />
        </div>
      </div>

      {/* State-Specific Scholarship Count Chart */}
      {(data.state_coverage || []).some((s: any) => (s.state_specific_schemes || 0) > 0) && (
        <div className="bg-white border border-slate-200 rounded-md p-5">
          <h3 className="text-sm font-bold text-navy-900 mb-1">
            Top States &amp; UTs by Registered State-Government Scholarship Count
          </h3>
          <p className="text-[11px] text-slate-500 mb-3">
            In addition to {data.central_schemes_count ?? 147} Central schemes, each State/UT administers localized schemes curated via MyScheme.gov.in
          </p>
          <Plot
            data={[
              {
                type: 'bar',
                x: [...(data.state_coverage || [])]
                  .sort((a: any, b: any) => (b.state_specific_schemes || 0) - (a.state_specific_schemes || 0))
                  .slice(0, 18)
                  .map((s: any) => s.state_name),
                y: [...(data.state_coverage || [])]
                  .sort((a: any, b: any) => (b.state_specific_schemes || 0) - (a.state_specific_schemes || 0))
                  .slice(0, 18)
                  .map((s: any) => s.state_specific_schemes || 0),
                marker: { color: '#0f766e' },
                text: [...(data.state_coverage || [])]
                  .sort((a: any, b: any) => (b.state_specific_schemes || 0) - (a.state_specific_schemes || 0))
                  .slice(0, 18)
                  .map((s: any) => s.state_specific_schemes || 0),
                textposition: 'auto',
              },
            ]}
            layout={{
              height: 280,
              margin: { l: 45, r: 15, t: 15, b: 80 },
              paper_bgcolor: 'rgba(0,0,0,0)',
              plot_bgcolor: 'rgba(0,0,0,0)',
              font: { family: 'Inter, system-ui, sans-serif', size: 11, color: '#334155' },
              xaxis: { tickangle: -30 },
              yaxis: { title: { text: 'State / UT Schemes Count' }, gridcolor: '#f1f5f9' },
            }}
            config={PLOT_EXPORT_CONFIG}
            style={{ width: '100%' }}
          />
        </div>
      )}

      {/* Documented Policy Tier Comparison Table */}
      <div className="bg-white border border-slate-200 rounded-md p-5">
        <div className="flex items-center gap-2 mb-3">
          <Activity className="w-4 h-4 text-teal-700" />
          <h3 className="text-sm font-bold text-navy-900">
            Structural Comparison Across NSP Scholarship Tiers
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-slate-600">
                <th className="py-2 px-3 font-semibold">Policy Tier</th>
                <th className="py-2 px-3 font-semibold">Representative Scheme</th>
                <th className="py-2 px-3 font-semibold">Income Ceiling</th>
                <th className="py-2 px-3 font-semibold">Annual Grant</th>
                <th className="py-2 px-3 font-semibold">Academic Cutoff</th>
                <th className="py-2 px-3 font-semibold">Policy Scope Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data.historical_policy_comparison || []).map((row: any, idx: number) => (
                <tr key={idx} className="hover:bg-slate-50/70">
                  <td className="py-2.5 px-3 font-semibold text-navy-900">{row.tier}</td>
                  <td className="py-2.5 px-3 text-blue-700 font-medium">{row.representative_scheme}</td>
                  <td className="py-2.5 px-3 font-medium">
                    ₹{Number(row.income_ceiling_inr || 0).toLocaleString('en-IN')}
                  </td>
                  <td className="py-2.5 px-3 font-bold text-emerald-700">
                    ₹{Number(row.annual_grant_inr || 0).toLocaleString('en-IN')}
                  </td>
                  <td className="py-2.5 px-3">{row.academic_cutoff_pct}%</td>
                  <td className="py-2.5 px-3 text-slate-600">{row.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* State-Wise Target Coverage & Outreach Table */}
      <div className="bg-white border border-slate-200 rounded-md p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="text-sm font-bold text-navy-900">
              State &amp; UT Scholarship Coverage &amp; Outreach Matrix ({filteredStates.length} of {totalStates})
            </h3>
            <p className="text-[11px] text-slate-500">
              Calculated from official UDISE+ (2025–26), AISHE (2023–24), and PLFS (2025) indicators
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
              <input
                type="text"
                value={stateSearch}
                onChange={(e) => setStateSearch(e.target.value)}
                placeholder="Filter state or note..."
                className="pl-8 pr-3 py-1.5 text-xs border border-slate-300 rounded bg-white"
              />
            </div>

            <label className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={onlyPriority}
                onChange={(e) => setOnlyPriority(e.target.checked)}
                className="w-3.5 h-3.5 accent-amber-600 rounded"
              />
              <span>Priority Outreach Flagged Only</span>
            </label>
          </div>
        </div>

        <div className="overflow-x-auto max-h-[460px]">
          <table className="w-full text-xs text-left border-collapse">
            <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 z-10 text-slate-600">
              <tr>
                <th className="py-2 px-3 font-semibold">State / UT</th>
                <th className="py-2 px-3 font-semibold">Region &amp; Schemes</th>
                <th className="py-2 px-3 font-semibold">School Enrolment</th>
                <th className="py-2 px-3 font-semibold">Girls %</th>
                <th className="py-2 px-3 font-semibold">SC / ST / Min %</th>
                <th className="py-2 px-3 font-semibold">Sec. Dropout %</th>
                <th className="py-2 px-3 font-semibold">AISHE GER / GPI</th>
                <th className="py-2 px-3 font-semibold">Outreach Priority</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredStates.map((st: any) => (
                <tr key={st.state_name} className="hover:bg-slate-50/70">
                  <td className="py-2 px-3 font-semibold text-navy-900">{st.state_name}</td>
                  <td className="py-2 px-3">
                    <div className="flex flex-wrap items-center gap-1">
                      <span className="px-1.5 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 text-[10px] font-semibold">
                        {st.applicable_central_schemes} Central
                      </span>
                      <span className="px-1.5 py-0.5 rounded bg-teal-50 text-teal-800 border border-teal-200 text-[10px] font-semibold">
                        {st.state_specific_schemes ?? 0} State
                      </span>
                    </div>
                    <div className="text-[10px] text-slate-400 mt-0.5">{st.region_type}</div>
                  </td>
                  <td className="py-2 px-3 font-mono text-[11px]">
                    {Number(st.school_enrolment_total || 0).toLocaleString('en-IN')}
                  </td>
                  <td className="py-2 px-3">{st.girls_enrolment_pct != null ? `${st.girls_enrolment_pct}%` : '—'}</td>
                  <td className="py-2 px-3 text-[11px] text-slate-600">
                    {st.sc_share_pct}% / {st.st_share_pct}% / {st.minority_share_pct}%
                  </td>
                  <td className="py-2 px-3 font-semibold">
                    {st.secondary_dropout_pct != null ? (
                      <span className={st.secondary_dropout_pct > 12 ? 'text-amber-700' : 'text-slate-800'}>
                        {st.secondary_dropout_pct}%
                      </span>
                    ) : (
                      '—'
                    )}
                  </td>
                  <td className="py-2 px-3 text-[11px]">
                    {st.aishe_ger_pct != null ? `${st.aishe_ger_pct}%` : '—'}
                    {st.aishe_gpi != null && <span className="text-slate-400"> (GPI {st.aishe_gpi})</span>}
                  </td>
                  <td className="py-2 px-3">
                    {st.priority_outreach ? (
                      <div>
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 font-semibold text-[10px]">
                          <AlertTriangle className="w-3 h-3" /> Priority Focus
                        </span>
                        <div className="text-[10px] text-slate-600 mt-0.5">{st.priority_notes}</div>
                      </div>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200 font-medium text-[10px]">
                        <CheckCircle2 className="w-3 h-3" /> Baseline
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Registered Schemes Quick Summary Footer */}
        <div className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
          <span>
            Rules coverage: {schemes.reduce((acc: number, s: any) => acc + (s.rules_count || 0), 0)} verifiable statutory rules active across {schemes.length} schemes.
          </span>
          <a
            href="https://scholarships.gov.in"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 font-semibold text-blue-700 hover:underline"
          >
            <span>National Scholarship Portal (NSP)</span>
            <ExternalLink className="w-3 h-3" />
          </a>
        </div>
      </div>
    </div>
  );
};
