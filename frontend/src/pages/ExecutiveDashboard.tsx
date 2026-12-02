import React, { useState, useEffect } from 'react';
import { useOutletContext, Link } from 'react-router-dom';
import Plot from 'react-plotly.js';
import { api } from '@/services/api';
import { IndiaChoroplethMap } from '@/components/charts/IndiaChoroplethMap';
import { StateComparisonBarChart, StateComparisonItem } from '@/components/charts/StateComparisonBarChart';
import { ChartCard } from '@/components/ui/ChartCard';

export const ExecutiveDashboard: React.FC = () => {
  const { selectedState } = useOutletContext<{ selectedState: string }>();
  const [overview, setOverview] = useState<any>(null);
  const [schoolData, setSchoolData] = useState<any>(null);
  const [historicalData, setHistoricalData] = useState<any>(null);
  const [stateComparisons, setStateComparisons] = useState<StateComparisonItem[]>([]);
  const [datasetsMeta, setDatasetsMeta] = useState<any[]>([]);

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [mapDataset, setMapDataset] = useState<'udise_2025_26' | 'historical_2015_16'>('udise_2025_26');
  const [mapMetric, setMapMetric] = useState<string>('infrastructure_composite_pct');
  const [stateMetric, setStateMetric] = useState<string>('plfs_literacy_7plus');
  const [selectedDistrictModal, setSelectedDistrictModal] = useState<any>(null);

  const handleMapDatasetChange = (next: 'udise_2025_26' | 'historical_2015_16') => {
    setMapDataset(next);
    setMapMetric(next === 'udise_2025_26' ? 'infrastructure_composite_pct' : 'overall_literacy');
  };

  useEffect(() => {
    setLoading(true);
    setError(null);
    Promise.all([
      api.getModernOverview(),
      api.getModernSchoolEducation({ state: selectedState, year: '2025-26', limit: 200 }),
      api.getHistoricalComparison(),
      api.getStateComparisons(),
      api.getDatasets().catch(() => []),
    ])
      .then(([ov, sch, hc, histStates, dsRows]) => {
        setOverview(ov);
        setSchoolData(sch);
        setHistoricalData(hc);
        setDatasetsMeta(dsRows || []);

        const mergedStates: StateComparisonItem[] = (ov?.state_summary || []).map((s: any) => {
          const histMatch = (histStates || []).find(
            (h: any) =>
              h.name.toLowerCase() === s.state_name.toLowerCase() ||
              (s.state_name === 'Jammu & Kashmir' && h.name === 'Jammu and Kashmir') ||
              (s.state_name === 'Andaman & Nicobar Islands' && h.name.includes('Andaman'))
          );
          return {
            name: s.state_name,
            code: s.state_name.slice(0, 3).toUpperCase(),
            districts_count: histMatch?.districts_count || 0,
            avg_literacy: s.plfs_literacy_7plus ?? histMatch?.avg_literacy ?? 0,
            avg_male_literacy: s.plfs_male_literacy_7plus ?? histMatch?.avg_male_literacy ?? 0,
            avg_female_literacy: s.plfs_female_literacy_7plus ?? histMatch?.avg_female_literacy ?? 0,
            literacy_gap:
              s.plfs_male_literacy_7plus && s.plfs_female_literacy_7plus
                ? Number((s.plfs_male_literacy_7plus - s.plfs_female_literacy_7plus).toFixed(1))
                : (histMatch?.literacy_gap ?? 0),
            avg_electricity_pct: s.electricity_pct ?? 0,
            avg_computer_pct: s.computer_pct ?? 0,
            avg_water_pct: s.drinking_water_pct ?? 0,
            avg_composite_index: histMatch?.avg_composite_index ?? 0,
            ...s,
          };
        });
        setStateComparisons(mergedStates);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || 'Unable to load overview data.');
        setLoading(false);
      });
  }, [selectedState]);

  const isAllIndia = selectedState === 'All';
  const schoolNat = overview?.school_education_2025_26;
  const higherNat = overview?.higher_education_2023_24;
  const litEmpNat = overview?.literacy_and_employment_2025;
  const natHist = historicalData?.national_summary;

  const stateMod = !isAllIndia
    ? (overview?.state_summary || []).find(
        (s: any) =>
          s.state_name.toLowerCase() === selectedState.toLowerCase() ||
          (selectedState === 'Jammu and Kashmir' && s.state_name === 'Jammu & Kashmir')
      )
    : null;

  const stateHistRow = !isAllIndia
    ? (historicalData?.rows || []).find(
        (r: any) =>
          r.state_name.toLowerCase() === selectedState.toLowerCase() ||
          (selectedState === 'Jammu and Kashmir' && r.state_name === 'Jammu & Kashmir')
      )
    : null;

  const kpiSchools = stateMod?.total_schools ?? schoolNat?.total_schools ?? 0;
  const kpiStudents = stateMod?.total_students ?? schoolNat?.total_students ?? 0;
  const kpiTeachers = stateMod?.total_teachers ?? schoolNat?.total_teachers ?? 0;
  const kpiPtr = stateMod?.overall_ptr ?? schoolNat?.overall_ptr;
  const kpiLiteracy = stateMod?.plfs_literacy_7plus ?? litEmpNat?.literacy_person_7plus;

  const literacyDelta =
    isAllIndia && kpiLiteracy && natHist?.census_2011_literacy_pct
      ? `+${(kpiLiteracy - natHist.census_2011_literacy_pct).toFixed(1)} pp vs 2011 Census`
      : stateHistRow?.literacy_change_pp_2011_to_2025 !== null && stateHistRow?.literacy_change_pp_2011_to_2025 !== undefined
      ? `+${stateHistRow.literacy_change_pp_2011_to_2025} pp vs 2011 Census`
      : 'PLFS Jan–Dec 2025';

  const fmtCount = (num: number) => {
    if (!num) return '0';
    if (num >= 1e7) return `${(num / 1e7).toFixed(2)} Cr`;
    if (num >= 1e5) return `${(num / 1e5).toFixed(2)} L`;
    return num.toLocaleString('en-IN');
  };

  // Meaningful multi-year education trend chart (UDISE+ 2023-24 -> 2024-25 -> 2025-26)
  const timeSeries = schoolData?.all_india_time_series || [];

  return (
    <div className="space-y-5">
      {/* Top Section */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-bold text-navy-900 tracking-tight">Overview</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            {isAllIndia
              ? 'National education indicators across UDISE+ (2025–26), AISHE (2023–24) and PLFS (2025).'
              : `State education profile for ${selectedState} across UDISE+ (2025–26) and PLFS (2025).`}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            aria-label="Dataset Vintage"
            value={mapDataset}
            onChange={(e) => handleMapDatasetChange(e.target.value as 'udise_2025_26' | 'historical_2015_16')}
            className="text-xs font-medium bg-white border border-slate-200 rounded-md px-3 py-1.5 text-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-600 cursor-pointer"
          >
            <option value="udise_2025_26">UDISE+ 2025–26 (Latest)</option>
            <option value="historical_2015_16">Baseline 2011 / 2015–16</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-md text-xs text-red-700">{error}</div>
      )}

      {/* 4 Core KPI Indicators */}
      <div className="bg-white rounded-lg border border-slate-200 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-slate-100">
        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500">Total Schools</div>
          <div className="text-xl font-bold text-navy-900 mt-1">
            {loading ? '—' : Number(kpiSchools).toLocaleString('en-IN')}
          </div>
          <div className="text-[11px] text-slate-400 mt-0.5">
            {isAllIndia ? `${schoolNat?.total_districts ?? 784} districts · UDISE+ 2025–26` : 'UDISE+ 2025–26'}
          </div>
        </div>

        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500">Total Student Enrolment</div>
          <div className="text-xl font-bold text-navy-900 mt-1">
            {loading ? '—' : fmtCount(kpiStudents)}
          </div>
          <div className="text-[11px] text-slate-400 mt-0.5">
            {schoolNat?.girls_enrolment_pct && isAllIndia
              ? `${schoolNat.girls_enrolment_pct}% girls · K–12`
              : 'Foundational to Class 12'}
          </div>
        </div>

        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500">Total Teachers</div>
          <div className="text-xl font-bold text-navy-900 mt-1">
            {loading ? '—' : fmtCount(kpiTeachers)}
          </div>
          <div className="text-[11px] text-teal-700 font-medium mt-0.5">
            {kpiPtr ? `PTR ${kpiPtr} students / teacher` : 'UDISE+ 2025–26'}
          </div>
        </div>

        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500">Average Literacy Rate</div>
          <div className="text-xl font-bold text-navy-900 mt-1">
            {loading ? '—' : kpiLiteracy !== undefined && kpiLiteracy !== null ? `${kpiLiteracy}%` : '—'}
          </div>
          <div className="text-[11px] text-teal-700 font-medium mt-0.5">{literacyDelta}</div>
        </div>
      </div>

      {/* Row 1: Geographical Distribution + State-Wise Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7">
          <IndiaChoroplethMap
            dataset={mapDataset}
            selectedMetric={mapMetric}
            selectedState={selectedState}
            onDistrictSelect={(props) => setSelectedDistrictModal(props)}
            height={380}
            controls={
              <select
                aria-label="Map Indicator"
                value={mapMetric}
                onChange={(e) => setMapMetric(e.target.value)}
                className="text-xs font-medium bg-slate-50 border border-slate-200 rounded px-2.5 py-1 focus:outline-none focus:ring-1 focus:ring-blue-600 cursor-pointer"
              >
                {mapDataset === 'udise_2025_26' ? (
                  <>
                    <option value="infrastructure_composite_pct">Infra Composite (%)</option>
                    <option value="digital_readiness_pct">Digital Readiness (%)</option>
                    <option value="electricity_pct">Electricity (%)</option>
                    <option value="computer_pct">Computers (%)</option>
                    <option value="internet_pct">Internet (%)</option>
                    <option value="overall_ptr">Pupil–Teacher Ratio</option>
                    <option value="dropout_secondary_pct">Secondary Dropout (%)</option>
                  </>
                ) : (
                  <>
                    <option value="overall_literacy">Literacy 2011 (%)</option>
                    <option value="female_literacy">Female Literacy (%)</option>
                    <option value="schools_with_electricity_pct">Electricity 15–16 (%)</option>
                    <option value="schools_with_computer_pct">Computers 15–16 (%)</option>
                  </>
                )}
              </select>
            }
          />
        </div>

        <div className="lg:col-span-5">
          <StateComparisonBarChart
            states={stateComparisons}
            metric={stateMetric}
            selectedState={selectedState}
            loading={loading}
            maxItems={14}
            height={380}
            controls={
              <select
                aria-label="State Comparison Metric"
                value={stateMetric}
                onChange={(e) => setStateMetric(e.target.value)}
                className="text-xs font-medium bg-slate-50 border border-slate-200 rounded px-2.5 py-1 focus:outline-none focus:ring-1 focus:ring-blue-600 cursor-pointer"
              >
                <option value="plfs_literacy_7plus">PLFS 2025 Literacy (%)</option>
                <option value="aishe_ger_total">AISHE Higher Ed GER (%)</option>
                <option value="infrastructure_composite_pct">Infra Composite (%)</option>
                <option value="computer_pct">School Computers (%)</option>
                <option value="internet_pct">School Internet (%)</option>
                <option value="dropout_secondary_pct">Secondary Dropout (%)</option>
              </select>
            }
          />
        </div>
      </div>

      {/* Row 2: Education Infrastructure Trend + Compact Key Findings */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7">
          <ChartCard
            title="National School Infrastructure & Digital Trend (UDISE+ 2023–24 to 2025–26)"
            subtitle="Year-over-year percentage of schools with electricity, computers, internet and smart classrooms"
            loading={loading}
            heightClass="h-64"
            insight={
              timeSeries.length >= 2
                ? `Between 2023–24 and 2025–26, school computer availability increased from ${timeSeries[0].computer_pct}% to ${timeSeries[timeSeries.length - 1].computer_pct}% and internet connectivity from ${timeSeries[0].internet_pct}% to ${timeSeries[timeSeries.length - 1].internet_pct}%.`
                : null
            }
          >
            {timeSeries.length > 0 && (
              <Plot
                data={[
                  { name: 'Electricity %', x: timeSeries.map((y: any) => y.year), y: timeSeries.map((y: any) => y.electricity_pct), type: 'scatter', mode: 'lines+markers', line: { color: '#0F2942', width: 2.5 } },
                  { name: 'Computers %', x: timeSeries.map((y: any) => y.year), y: timeSeries.map((y: any) => y.computer_pct), type: 'scatter', mode: 'lines+markers', line: { color: '#2563EB', width: 2.5 } },
                  { name: 'Internet %', x: timeSeries.map((y: any) => y.year), y: timeSeries.map((y: any) => y.internet_pct), type: 'scatter', mode: 'lines+markers', line: { color: '#0D9488', width: 2.5 } },
                  { name: 'Smart Classrooms %', x: timeSeries.map((y: any) => y.year), y: timeSeries.map((y: any) => y.smart_classroom_func_pct), type: 'scatter', mode: 'lines+markers', line: { color: '#64748B', width: 2, dash: 'dot' } },
                ]}
                layout={{
                  autosize: true,
                  height: 245,
                  margin: { l: 44, r: 16, t: 10, b: 36 },
                  paper_bgcolor: 'transparent',
                  plot_bgcolor: 'transparent',
                  yaxis: { title: { text: 'Schools (%)', font: { size: 10 } }, range: [0, 105], gridcolor: '#F1F5F9' },
                  xaxis: { tickfont: { size: 10.5 }, gridcolor: '#F1F5F9' },
                  legend: { orientation: 'h', y: 1.15, font: { size: 10 } },
                }}
                useResizeHandler
                style={{ width: '100%', height: '245px' }}
                config={{ displayModeBar: false, responsive: true }}
              />
            )}
          </ChartCard>
        </div>

        <div className="lg:col-span-5 bg-white rounded-lg border border-slate-200 p-4 sm:p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-2.5 border-b border-slate-100 mb-3">
              <h3 className="text-[13px] font-semibold text-navy-900">Key Findings</h3>
              <Link to="/analysis" className="text-xs font-medium text-blue-700 hover:underline">
                Open analysis &rarr;
              </Link>
            </div>
            <ul className="space-y-2.5 text-xs text-slate-600">
              {(overview?.findings || []).map((f: string, idx: number) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-blue-600 shrink-0 mt-1.5" />
                  <span className="leading-relaxed">{f}</span>
                </li>
              ))}
            </ul>
          </div>

          {higherNat && litEmpNat && (
            <div className="mt-4 pt-3 border-t border-slate-100 space-y-1.5 text-[11px] text-slate-500">
              <div className="flex flex-wrap gap-x-4 gap-y-1">
                <span>AISHE HEIs: <strong className="text-navy-900">{higherNat.total_institutions?.toLocaleString('en-IN')}</strong> (GER {higherNat.ger_total}%)</span>
                <span>PLFS UR (15+): <strong className="text-navy-900">{litEmpNat.ur_all_15plus}%</strong> · Graduate UR: <strong className="text-navy-900">{litEmpNat.ur_graduate}%</strong></span>
              </div>
              {datasetsMeta.length > 0 && (
                <div className="flex flex-wrap gap-x-4 gap-y-1">
                  <span>Datasets: <strong className="text-navy-900">{datasetsMeta.length}</strong> ({datasetsMeta.reduce((acc, d) => acc + (d.row_count || 0), 0).toLocaleString('en-IN')} indexed records)</span>
                  <span>Coverage: <strong className="text-navy-900">36 States/UTs · 784 Districts (2025–26)</strong></span>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* District Profile Modal */}
      {selectedDistrictModal && (
        <div className="fixed inset-0 bg-slate-900/35 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-lg border border-slate-200 max-w-sm w-full p-5 shadow-lg">
            <div className="flex items-start justify-between pb-2.5 border-b border-slate-100 mb-3">
              <div>
                <h3 className="text-sm font-bold text-navy-900">
                  {selectedDistrictModal.district_name || selectedDistrictModal.NAME_2}
                </h3>
                <p className="text-[11px] text-slate-400">
                  {selectedDistrictModal.state_name || selectedDistrictModal.NAME_1}
                </p>
              </div>
              <button
                onClick={() => setSelectedDistrictModal(null)}
                className="text-slate-400 hover:text-slate-700 text-xs font-semibold p-1 cursor-pointer"
              >
                ✕
              </button>
            </div>

            <div className="space-y-1.5 text-xs">
              {selectedDistrictModal.overall_literacy !== undefined && selectedDistrictModal.overall_literacy !== null && (
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Literacy (Census 2011)</span>
                  <span className="font-semibold text-navy-900">{selectedDistrictModal.overall_literacy}%</span>
                </div>
              )}
              {selectedDistrictModal.infrastructure_composite_pct !== undefined && (
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Infra Composite (25–26)</span>
                  <span className="font-semibold text-navy-900">{selectedDistrictModal.infrastructure_composite_pct}%</span>
                </div>
              )}
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Electricity</span>
                <span className="font-semibold text-slate-800">{selectedDistrictModal.schools_with_electricity_pct ?? 'N/A'}%</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-100">
                <span className="text-slate-500">Computers</span>
                <span className="font-semibold text-slate-800">{selectedDistrictModal.schools_with_computer_pct ?? 'N/A'}%</span>
              </div>
              {selectedDistrictModal.internet_pct !== undefined && (
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">Internet</span>
                  <span className="font-semibold text-slate-800">{selectedDistrictModal.internet_pct}%</span>
                </div>
              )}
              {selectedDistrictModal.pupil_teacher_ratio !== undefined && (
                <div className="flex justify-between py-1 border-b border-slate-100">
                  <span className="text-slate-500">PTR</span>
                  <span className="font-semibold text-slate-800">{selectedDistrictModal.pupil_teacher_ratio}</span>
                </div>
              )}
              {selectedDistrictModal.pgi_score !== undefined && (
                <div className="flex justify-between py-1">
                  <span className="text-slate-500">PGI-D Score</span>
                  <span className="font-semibold text-navy-900">{selectedDistrictModal.pgi_score}</span>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
