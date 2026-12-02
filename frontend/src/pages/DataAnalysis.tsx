import React, { useState, useEffect } from 'react';
import { useSearchParams, useOutletContext } from 'react-router-dom';
import Plot from 'react-plotly.js';
import { api } from '@/services/api';
import { EDADashboard } from './EDADashboard';
import { StatisticalLab } from './StatisticalLab';
import { AnomalyMonitoring } from './AnomalyMonitoring';
import { CorrelationHeatmap } from '@/components/charts/CorrelationHeatmap';
import { ScatterPlotChart } from '@/components/charts/ScatterPlotChart';
import { StateComparisonBarChart, StateComparisonItem } from '@/components/charts/StateComparisonBarChart';
import { GenderGapChart } from '@/components/charts/GenderGapChart';
import { ChartCard } from '@/components/ui/ChartCard';
import { getFeatureLabel } from '@/utils/featureLabels';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';

const HISTORICAL_SCATTER_FEATURES = [
  'overall_literacy',
  'female_literacy',
  'male_literacy',
  'schools_with_electricity_pct',
  'schools_with_computer_pct',
  'schools_with_water_pct',
  'urban_pop_pct',
  'sc_pop_pct',
  'st_pop_pct',
  'composite_educational_index',
  'dropout_risk_index',
  'estimated_household_income_annual',
];

const MODERN_SCATTER_FEATURES = [
  'infrastructure_composite_pct',
  'digital_readiness_pct',
  'electricity_pct',
  'computer_pct',
  'internet_pct',
  'smart_classroom_func_pct',
  'overall_ptr',
  'govt_enrolment_pct',
  'pvt_enrolment_pct',
  'dropout_secondary_pct',
  'transition_middle_to_sec_pct',
  'pgi_score',
];

const VALID_TABS = ['descriptive', 'distribution', 'correlation', 'hypothesis', 'outliers', 'comparison'];

export const DataAnalysis: React.FC = () => {
  const { selectedState } = useOutletContext<{ selectedState: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = searchParams.get('tab') || 'descriptive';
  const mappedInitial =
    initialTab === 'stats'
      ? 'descriptive'
      : initialTab === 'distributions'
      ? 'distribution'
      : initialTab === 'correlations' || initialTab === 'eda'
      ? 'correlation'
      : VALID_TABS.includes(initialTab)
      ? initialTab
      : 'descriptive';

  const [activeTab, setActiveTab] = useState<string>(mappedInitial);
  const [dataset, setDataset] = useState<'udise_2025_26' | 'historical_2015_16'>('udise_2025_26');

  // Correlation & Scatter state
  const [corrData, setCorrData] = useState<any>(null);
  const [corrLoading, setCorrLoading] = useState<boolean>(false);
  const [xFeature, setXFeature] = useState<string>('digital_readiness_pct');
  const [yFeature, setYFeature] = useState<string>('pgi_score');
  const [scatterData, setScatterData] = useState<any>(null);
  const [scatterLoading, setScatterLoading] = useState<boolean>(false);
  const [scatterError, setScatterError] = useState<string | null>(null);

  // State & District comparison state
  const [stateComparisons, setStateComparisons] = useState<StateComparisonItem[]>([]);
  const [stateDistricts, setStateDistricts] = useState<any[]>([]);
  const [compLoading, setCompLoading] = useState<boolean>(false);
  const [compMetric, setCompMetric] = useState<string>('infrastructure_composite_pct');

  const handleDatasetChange = (next: 'udise_2025_26' | 'historical_2015_16') => {
    setDataset(next);
    if (next === 'udise_2025_26') {
      setXFeature('digital_readiness_pct');
      setYFeature('pgi_score');
      setCompMetric('infrastructure_composite_pct');
    } else {
      setXFeature('schools_with_electricity_pct');
      setYFeature('overall_literacy');
      setCompMetric('avg_literacy');
    }
  };

  useEffect(() => {
    const tab = searchParams.get('tab');
    if (tab && VALID_TABS.includes(tab)) setActiveTab(tab);
  }, [searchParams]);

  useEffect(() => {
    if (activeTab !== 'correlation') return;
    setCorrLoading(true);
    api.getCorrelation(selectedState, dataset)
      .then((res) => {
        setCorrData(res);
        setCorrLoading(false);
      })
      .catch(() => setCorrLoading(false));
  }, [activeTab, selectedState, dataset]);

  useEffect(() => {
    if (activeTab !== 'correlation') return;
    setScatterLoading(true);
    setScatterError(null);
    api.getScatter(xFeature, yFeature, selectedState, dataset)
      .then((res) => {
        setScatterData(res);
        setScatterLoading(false);
      })
      .catch((err) => {
        setScatterError(err.message || 'Unable to compute scatter analysis.');
        setScatterLoading(false);
      });
  }, [activeTab, xFeature, yFeature, selectedState, dataset]);

  useEffect(() => {
    if (activeTab !== 'comparison') return;
    setCompLoading(true);
    Promise.all([
      api.getStateComparisons(),
      api.getModernOverview(),
      selectedState !== 'All' ? api.getDistricts({ state: selectedState, limit: 200 }) : Promise.resolve([]),
    ])
      .then(([histStates, modOv, dists]) => {
        if (dataset === 'udise_2025_26' && modOv?.state_summary) {
          setStateComparisons(
            modOv.state_summary.map((s: any) => ({
              name: s.state_name,
              code: s.state_name.slice(0, 3).toUpperCase(),
              districts_count: 0,
              avg_literacy: s.plfs_literacy_7plus ?? 0,
              avg_male_literacy: s.plfs_male_literacy_7plus ?? 0,
              avg_female_literacy: s.plfs_female_literacy_7plus ?? 0,
              literacy_gap:
                s.plfs_male_literacy_7plus && s.plfs_female_literacy_7plus
                  ? Number((s.plfs_male_literacy_7plus - s.plfs_female_literacy_7plus).toFixed(1))
                  : 0,
              avg_electricity_pct: s.electricity_pct ?? 0,
              avg_computer_pct: s.computer_pct ?? 0,
              avg_water_pct: s.drinking_water_pct ?? 0,
              avg_composite_index: s.infrastructure_composite_pct ?? 0,
              ...s,
            }))
          );
        } else {
          setStateComparisons(histStates || []);
        }
        setStateDistricts(dists || []);
        setCompLoading(false);
      })
      .catch(() => setCompLoading(false));
  }, [activeTab, dataset, selectedState]);

  const handleTabChange = (tabId: string) => {
    setActiveTab(tabId);
    setSearchParams({ tab: tabId });
  };

  const scatterFeatures = dataset === 'udise_2025_26' ? MODERN_SCATTER_FEATURES : HISTORICAL_SCATTER_FEATURES;

  const tabs = [
    { id: 'descriptive', label: 'Descriptive Statistics' },
    { id: 'distribution', label: 'Distribution Analysis' },
    { id: 'correlation', label: 'Correlation Analysis' },
    { id: 'hypothesis', label: 'Hypothesis Testing' },
    { id: 'outliers', label: 'Outlier Analysis' },
    { id: 'comparison', label: 'State & District Comparison' },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="bg-white rounded-lg border border-slate-200 p-1 inline-flex flex-wrap gap-1">
          {tabs.map((t) => {
            const isActive = activeTab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => handleTabChange(t.id)}
                className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer ${
                  isActive
                    ? 'bg-navy-900 text-white font-semibold'
                    : 'text-slate-600 hover:text-navy-900 hover:bg-slate-100'
                }`}
              >
                {t.label}
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-2 text-xs">
          <span className="text-slate-500">Dataset</span>
          <select
            aria-label="Analysis Dataset Version"
            value={dataset}
            onChange={(e) => handleDatasetChange(e.target.value as any)}
            className="font-semibold text-navy-900 bg-white border border-slate-200 rounded-md px-2.5 py-1.5 cursor-pointer"
          >
            <option value="udise_2025_26">UDISE+ 2025–26 (784 Districts)</option>
            <option value="historical_2015_16">Baseline 2011 / 2015–16 (680 Districts)</option>
          </select>
        </div>
      </div>

      {activeTab === 'descriptive' && <StatisticalLab dataset={dataset} mode="descriptive" />}

      {activeTab === 'distribution' && <EDADashboard dataset={dataset} />}

      {activeTab === 'correlation' && (
        <div className="space-y-5">
          <ScatterPlotChart
            data={scatterData}
            loading={scatterLoading}
            error={scatterError}
            controls={
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="text-slate-500">X:</span>
                <select
                  aria-label="X Feature"
                  value={xFeature}
                  onChange={(e) => setXFeature(e.target.value)}
                  className="bg-slate-50 border border-slate-200 rounded px-2 py-1 text-xs font-medium cursor-pointer"
                >
                  {scatterFeatures.map((f) => (
                    <option key={f} value={f}>
                      {getFeatureLabel(f, true)}
                    </option>
                  ))}
                </select>
                <span className="text-slate-500">Y:</span>
                <select
                  aria-label="Y Feature"
                  value={yFeature}
                  onChange={(e) => setYFeature(e.target.value)}
                  className="bg-slate-50 border border-slate-200 rounded px-2 py-1 text-xs font-medium cursor-pointer"
                >
                  {scatterFeatures.map((f) => (
                    <option key={f} value={f}>
                      {getFeatureLabel(f, true)}
                    </option>
                  ))}
                </select>
              </div>
            }
          />

          <CorrelationHeatmap data={corrData} loading={corrLoading} />
        </div>
      )}

      {activeTab === 'hypothesis' && <StatisticalLab dataset={dataset} mode="hypothesis" />}

      {activeTab === 'outliers' && <AnomalyMonitoring defaultDataset={dataset} />}

      {activeTab === 'comparison' && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <StateComparisonBarChart
              states={stateComparisons}
              metric={compMetric}
              selectedState={selectedState}
              loading={compLoading}
              maxItems={16}
              height={360}
              controls={
                <select
                  aria-label="Comparison Indicator"
                  value={compMetric}
                  onChange={(e) => setCompMetric(e.target.value)}
                  className="text-xs font-medium bg-slate-50 border border-slate-200 rounded px-2 py-1 cursor-pointer"
                >
                  {dataset === 'udise_2025_26' ? (
                    <>
                      <option value="infrastructure_composite_pct">Infra Composite (%)</option>
                      <option value="computer_pct">Computers (%)</option>
                      <option value="internet_pct">Internet (%)</option>
                      <option value="plfs_literacy_7plus">PLFS 2025 Literacy (%)</option>
                      <option value="aishe_ger_total">AISHE Higher Ed GER (%)</option>
                    </>
                  ) : (
                    <>
                      <option value="avg_literacy">Overall Literacy (%)</option>
                      <option value="avg_electricity_pct">School Electricity (%)</option>
                      <option value="avg_computer_pct">School Computers (%)</option>
                      <option value="avg_composite_index">Composite Index (/100)</option>
                    </>
                  )}
                </select>
              }
            />

            <GenderGapChart
              states={stateComparisons}
              districts={stateDistricts}
              selectedState={selectedState}
              loading={compLoading}
            />
          </div>

          {dataset === 'udise_2025_26' && stateComparisons.length > 0 && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <ChartCard
                title="Government vs. Private School Share by State (UDISE+ 2025–26)"
                subtitle="Percentage of students enrolled in Government vs. Private Unaided schools"
                loading={compLoading}
                heightClass="h-72"
              >
                <Plot
                  data={[
                    {
                      name: 'Govt Enrolment %',
                      x: stateComparisons.slice(0, 14).map((s: any) => s.name),
                      y: stateComparisons.slice(0, 14).map((s: any) =>
                        s.total_students ? Number((((s.enrolment_govt || 0) / s.total_students) * 100).toFixed(1)) : 0
                      ),
                      type: 'bar',
                      marker: { color: '#0F2942' },
                    },
                    {
                      name: 'Private Unaided Enrolment %',
                      x: stateComparisons.slice(0, 14).map((s: any) => s.name),
                      y: stateComparisons.slice(0, 14).map((s: any) =>
                        s.total_students ? Number((((s.enrolment_pvt_unaided || 0) / s.total_students) * 100).toFixed(1)) : 0
                      ),
                      type: 'bar',
                      marker: { color: '#2563EB' },
                    },
                  ]}
                  layout={{
                    barmode: 'group',
                    autosize: true,
                    height: 270,
                    margin: { l: 42, r: 14, t: 10, b: 80 },
                    paper_bgcolor: 'transparent',
                    plot_bgcolor: 'transparent',
                    xaxis: { tickangle: -35, tickfont: { size: 9.5 } },
                    yaxis: { title: { text: 'Enrolment Share (%)', font: { size: 10 } }, range: [0, 100], gridcolor: '#F1F5F9' },
                    legend: { orientation: 'h', y: 1.12, font: { size: 10 } },
                  }}
                  useResizeHandler
                  style={{ width: '100%', height: '270px' }}
                  config={PLOT_EXPORT_CONFIG}
                />
              </ChartCard>

              <ChartCard
                title="Rural vs. Urban School Distribution by State (UDISE+ 2025–26)"
                subtitle="Observed Rural vs. Urban school percentage split across states"
                loading={compLoading}
                heightClass="h-72"
              >
                <Plot
                  data={[
                    {
                      name: 'Rural Schools %',
                      x: stateComparisons.slice(0, 14).map((s: any) => s.name),
                      y: stateComparisons.slice(0, 14).map((s: any) =>
                        s.total_schools ? Number((((s.schools_rural || 0) / s.total_schools) * 100).toFixed(1)) : 0
                      ),
                      type: 'bar',
                      marker: { color: '#0D9488' },
                    },
                    {
                      name: 'Urban Schools %',
                      x: stateComparisons.slice(0, 14).map((s: any) => s.name),
                      y: stateComparisons.slice(0, 14).map((s: any) =>
                        s.total_schools ? Number((((s.schools_urban || 0) / s.total_schools) * 100).toFixed(1)) : 0
                      ),
                      type: 'bar',
                      marker: { color: '#64748B' },
                    },
                  ]}
                  layout={{
                    barmode: 'stack',
                    autosize: true,
                    height: 270,
                    margin: { l: 42, r: 14, t: 10, b: 80 },
                    paper_bgcolor: 'transparent',
                    plot_bgcolor: 'transparent',
                    xaxis: { tickangle: -35, tickfont: { size: 9.5 } },
                    yaxis: { title: { text: 'Schools (%)', font: { size: 10 } }, range: [0, 105], gridcolor: '#F1F5F9' },
                    legend: { orientation: 'h', y: 1.12, font: { size: 10 } },
                  }}
                  useResizeHandler
                  style={{ width: '100%', height: '270px' }}
                  config={PLOT_EXPORT_CONFIG}
                />
              </ChartCard>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
