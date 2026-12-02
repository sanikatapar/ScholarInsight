import React, { useState, useEffect } from 'react';
import { useOutletContext } from 'react-router-dom';
import Plot from 'react-plotly.js';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { api } from '@/services/api';
import { Play, AlertCircle, Info } from 'lucide-react';
import { ChartCard } from '@/components/ui/ChartCard';
import { HistogramChart } from '@/components/charts/HistogramChart';
import { getFeatureLabel } from '@/utils/featureLabels';

interface StatisticalLabProps {
  dataset?: 'udise_2025_26' | 'historical_2015_16';
  mode?: 'descriptive' | 'hypothesis';
}

export const StatisticalLab: React.FC<StatisticalLabProps> = ({
  dataset = 'udise_2025_26',
  mode = 'descriptive',
}) => {
  const { selectedState, statesList } = useOutletContext<{
    selectedState: string;
    statesList: Array<{ name: string; code: string }>;
  }>();

  const [features, setFeatures] = useState<string[]>([]);
  const [selectedFeature, setSelectedFeature] = useState<string>(
    dataset === 'udise_2025_26' ? 'infrastructure_composite_pct' : 'overall_literacy'
  );
  const [descStats, setDescStats] = useState<any>(null);
  const [histData, setHistData] = useState<any>(null);
  const [loadingStats, setLoadingStats] = useState<boolean>(true);
  const [showMethodHelp, setShowMethodHelp] = useState<boolean>(false);

  // Hypothesis Testing State
  const [testType, setTestType] = useState<string>('two_sample_t_test');
  const [testFeature, setTestFeature] = useState<string>(
    dataset === 'udise_2025_26' ? 'infrastructure_composite_pct' : 'overall_literacy'
  );
  const [group1State, setGroup1State] = useState<string>('Kerala');
  const [group2State, setGroup2State] = useState<string>('Bihar');
  const [alpha, setAlpha] = useState<number>(0.05);
  const [hypoResult, setHypoResult] = useState<any>(null);
  const [testingHypo, setTestingHypo] = useState<boolean>(false);
  const [hypoError, setHypoError] = useState<string | null>(null);

  useEffect(() => {
    api.getFeatures(dataset).then((feats) => {
      setFeatures(feats || []);
      if (feats && feats.length > 0) {
        const preferred = dataset === 'udise_2025_26' ? 'infrastructure_composite_pct' : 'overall_literacy';
        const init = feats.includes(preferred) ? preferred : feats[0];
        setSelectedFeature(init);
        setTestFeature(init);
      }
    });
  }, [dataset]);

  useEffect(() => {
    if (mode !== 'descriptive' || !selectedFeature) return;
    setLoadingStats(true);
    Promise.all([
      api.getDescriptiveStats(selectedFeature, selectedState, dataset),
      api.getHistogram(selectedFeature, 25, selectedState, dataset),
    ])
      .then(([statsRes, histRes]) => {
        setDescStats(statsRes);
        setHistData(histRes);
        setLoadingStats(false);
      })
      .catch(() => setLoadingStats(false));
  }, [mode, selectedFeature, selectedState, dataset]);

  const handleRunHypothesisTest = async () => {
    setTestingHypo(true);
    setHypoError(null);
    try {
      const res = await api.runHypothesisTest(
        {
          test_type: testType,
          feature_x: testFeature,
          alpha,
          group_column: testType === 'one_way_anova' ? 'cluster_label' : 'state_name',
          group1_value: testType === 'two_sample_t_test' ? group1State : undefined,
          group2_value: testType === 'two_sample_t_test' ? group2State : undefined,
        },
        dataset
      );
      setHypoResult(res);
    } catch (err: any) {
      setHypoError(err.message || 'Hypothesis test failed.');
    } finally {
      setTestingHypo(false);
    }
  };

  if (mode === 'descriptive') {
    return (
      <div className="space-y-4">
        <div className="bg-white rounded-lg border border-slate-200 p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="text-slate-500 font-medium">Variable:</span>
            <select
              aria-label="Select Indicator for Descriptive Stats"
              value={selectedFeature}
              onChange={(e) => setSelectedFeature(e.target.value)}
              className="font-medium bg-slate-50 border border-slate-200 rounded px-2.5 py-1.5 text-navy-900 cursor-pointer"
            >
              {features.map((f) => (
                <option key={f} value={f}>
                  {getFeatureLabel(f)}
                </option>
              ))}
            </select>
            <span className="text-slate-400">
              Scope: <strong className="text-slate-700">{selectedState === 'All' ? 'All India' : selectedState}</strong>
            </span>
          </div>

          <button
            onClick={() => setShowMethodHelp((v) => !v)}
            className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-500 hover:text-navy-900 cursor-pointer"
          >
            <Info className="w-3.5 h-3.5" />
            <span>{showMethodHelp ? 'Hide notes' : 'Statistical notes'}</span>
          </button>
        </div>

        {showMethodHelp && (
          <div className="bg-white border border-slate-200 rounded-md px-4 py-2.5 text-xs text-slate-600">
            Sample standard deviation and variance use Bessel correction (ddof = 1). Skewness &gt; 0 indicates right tail; IQR measures middle 50% spread (Q3 − Q1).
          </div>
        )}

        {descStats && (
          <div className="bg-white rounded-lg border border-slate-200 grid grid-cols-2 sm:grid-cols-6 divide-y sm:divide-y-0 sm:divide-x divide-slate-100 text-xs">
            {[
              { label: 'Mean', value: Number(descStats.mean).toLocaleString('en-IN') },
              {
                label: '95% CI (Mean)',
                value:
                  descStats.ci_95_low !== undefined && descStats.ci_95_high !== undefined
                    ? `[${Number(descStats.ci_95_low).toLocaleString('en-IN')}, ${Number(descStats.ci_95_high).toLocaleString('en-IN')}]`
                    : '—',
              },
              { label: 'Median (Q2)', value: Number(descStats.median).toLocaleString('en-IN') },
              { label: 'Mode', value: Number(descStats.mode).toLocaleString('en-IN') },
              { label: 'Std Dev', value: Number(descStats.std_dev).toLocaleString('en-IN') },
              { label: 'Variance', value: Number(descStats.variance).toLocaleString('en-IN') },
              { label: 'Min', value: Number(descStats.min).toLocaleString('en-IN') },
              { label: 'Q1 (25%)', value: Number(descStats.q1).toLocaleString('en-IN') },
              { label: 'Q3 (75%)', value: Number(descStats.q3).toLocaleString('en-IN') },
              { label: 'Max', value: Number(descStats.max).toLocaleString('en-IN') },
              { label: 'IQR', value: Number(descStats.iqr).toLocaleString('en-IN') },
              { label: 'Skewness', value: descStats.skewness },
            ].map((item) => (
              <div key={item.label} className="p-3 border-b border-slate-100">
                <span className="text-[10px] text-slate-400 uppercase block">{item.label}</span>
                <span className="text-xs sm:text-sm font-bold text-navy-900 font-mono">
                  {item.value}
                </span>
              </div>
            ))}
          </div>
        )}

        <HistogramChart data={histData} loading={loadingStats} />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-lg border border-slate-200 p-4 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-[13px] font-semibold text-navy-900">Configure Hypothesis Test</h3>
          <button
            onClick={() => setShowMethodHelp((v) => !v)}
            className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-500 hover:text-navy-900 cursor-pointer"
          >
            <Info className="w-3.5 h-3.5" />
            <span>{showMethodHelp ? 'Hide notes' : 'Method details'}</span>
          </button>
        </div>

        {showMethodHelp && (
          <div className="p-2.5 bg-slate-50 border border-slate-200 rounded text-xs text-slate-600">
            Welch&apos;s t-test compares two states without assuming equal variance. One-way ANOVA tests variance across clusters; Chi-square tests independence across tertiles.
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
          <div>
            <label className="block font-medium text-slate-600 mb-1">Test Method</label>
            <select
              value={testType}
              onChange={(e) => setTestType(e.target.value)}
              className="w-full border border-slate-200 rounded p-2 bg-white"
            >
              <option value="two_sample_t_test">Welch&apos;s t-Test (2 States)</option>
              <option value="student_t_test">Student&apos;s t-Test (Equal Var)</option>
              <option value="one_way_anova">One-Way ANOVA (Clusters)</option>
              <option value="chi_square">Chi-Square (Independence)</option>
            </select>
          </div>

          <div>
            <label className="block font-medium text-slate-600 mb-1">Variable</label>
            <select
              value={testFeature}
              onChange={(e) => setTestFeature(e.target.value)}
              className="w-full border border-slate-200 rounded p-2 bg-white"
            >
              {features.map((f) => (
                <option key={f} value={f}>
                  {getFeatureLabel(f, true)}
                </option>
              ))}
            </select>
          </div>

          {testType === 'two_sample_t_test' && (
            <>
              <div>
                <label className="block font-medium text-slate-600 mb-1">Group 1 (State)</label>
                <select
                  value={group1State}
                  onChange={(e) => setGroup1State(e.target.value)}
                  className="w-full border border-slate-200 rounded p-2 bg-white"
                >
                  {(statesList || []).map((st) => (
                    <option key={st.code} value={st.name}>
                      {st.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-medium text-slate-600 mb-1">Group 2 (State)</label>
                <select
                  value={group2State}
                  onChange={(e) => setGroup2State(e.target.value)}
                  className="w-full border border-slate-200 rounded p-2 bg-white"
                >
                  {(statesList || []).map((st) => (
                    <option key={st.code} value={st.name}>
                      {st.name}
                    </option>
                  ))}
                </select>
              </div>
            </>
          )}

          <div>
            <label className="block font-medium text-slate-600 mb-1">Significance (α)</label>
            <select
              value={alpha}
              onChange={(e) => setAlpha(Number(e.target.value))}
              className="w-full border border-slate-200 rounded p-2 bg-white"
            >
              <option value={0.01}>α = 0.01 (99%)</option>
              <option value={0.05}>α = 0.05 (95%)</option>
              <option value={0.10}>α = 0.10 (90%)</option>
            </select>
          </div>

          <div className="flex items-end">
            <button
              onClick={handleRunHypothesisTest}
              disabled={testingHypo}
              className="w-full py-2 px-4 rounded-md text-xs font-semibold text-white bg-navy-900 hover:bg-navy-800 transition-colors flex items-center justify-center gap-1.5 cursor-pointer h-[34px]"
            >
              <Play className="w-3.5 h-3.5" />
              <span>{testingHypo ? 'Running...' : 'Execute Analysis'}</span>
            </button>
          </div>
        </div>

        {hypoError && (
          <div className="p-2.5 rounded bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{hypoError}</span>
          </div>
        )}
      </div>

      {hypoResult && (
        <div className="space-y-4">
          <div className="bg-white rounded-lg border border-slate-200 grid grid-cols-2 sm:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-slate-100 text-xs">
            <div className="p-3.5">
              <span className="text-[11px] text-slate-400 block">Decision</span>
              <span className={`text-sm font-bold ${hypoResult.is_significant ? 'text-teal-700' : 'text-slate-700'}`}>
                {hypoResult.is_significant ? 'Significant (p < α)' : 'Not Significant'}
              </span>
            </div>
            <div className="p-3.5">
              <span className="text-[11px] text-slate-400 block">Test Statistic</span>
              <span className="text-base font-bold text-navy-900 font-mono">{hypoResult.test_statistic}</span>
            </div>
            <div className="p-3.5">
              <span className="text-[11px] text-slate-400 block">p-Value</span>
              <span className="text-base font-bold text-navy-900 font-mono">{hypoResult.p_value}</span>
            </div>
            <div className="p-3.5">
              <span className="text-[11px] text-slate-400 block">Degrees of Freedom</span>
              <span className="text-base font-bold text-navy-900 font-mono">{hypoResult.degrees_of_freedom ?? 'N/A'}</span>
            </div>
          </div>

          {hypoResult.details?.group1 && hypoResult.details?.group2 && (
            <ChartCard
              title={`${hypoResult.test_type}: ${hypoResult.details.group1.name} vs ${hypoResult.details.group2.name}`}
              subtitle={hypoResult.null_hypothesis}
              insight={hypoResult.conclusion}
              heightClass="h-60"
            >
              <Plot
                data={[
                  {
                    x: [hypoResult.details.group1.name, hypoResult.details.group2.name],
                    y: [hypoResult.details.group1.mean, hypoResult.details.group2.mean],
                    error_y: {
                      type: 'data',
                      array: [hypoResult.details.group1.std, hypoResult.details.group2.std],
                      visible: true,
                    },
                    type: 'bar',
                    marker: { color: ['#0F2942', '#2563EB'] },
                    width: 0.35,
                  },
                ]}
                layout={{
                  autosize: true,
                  height: 225,
                  margin: { l: 50, r: 20, t: 12, b: 36 },
                  paper_bgcolor: 'transparent',
                  plot_bgcolor: 'transparent',
                  yaxis: { title: { text: getFeatureLabel(testFeature, true), font: { size: 10 } }, gridcolor: '#F1F5F9' },
                }}
                useResizeHandler
                style={{ width: '100%', height: '225px' }}
                config={PLOT_EXPORT_CONFIG}
              />
            </ChartCard>
          )}

          {!hypoResult.details?.group1 && (
            <div className="bg-white rounded-lg border border-slate-200 p-4 text-xs text-slate-700">
              <strong className="text-navy-900">{hypoResult.test_type}:</strong> {hypoResult.conclusion}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
