import React, { useState, useEffect } from 'react';
import { useOutletContext } from 'react-router-dom';
import Plot from 'react-plotly.js';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { api } from '@/services/api';
import { HistogramChart } from '@/components/charts/HistogramChart';
import { BoxPlotChart } from '@/components/charts/BoxPlotChart';
import { ChartCard } from '@/components/ui/ChartCard';
import { ChevronDown, ChevronUp } from 'lucide-react';
import { getFeatureLabel } from '@/utils/featureLabels';

interface EDADashboardProps {
  dataset?: 'udise_2025_26' | 'historical_2015_16';
}

export const EDADashboard: React.FC<EDADashboardProps> = ({ dataset = 'udise_2025_26' }) => {
  const { selectedState } = useOutletContext<{ selectedState: string }>();

  const isModern = dataset === 'udise_2025_26';
  const [feature, setFeature] = useState<string>(isModern ? 'infrastructure_composite_pct' : 'overall_literacy');
  const [bins, setBins] = useState<number>(25);
  const [groupBy, setGroupBy] = useState<string>('state_name');

  const [histData, setHistData] = useState<any>(null);
  const [boxData, setBoxData] = useState<any>(null);
  const [profile, setProfile] = useState<any>(null);

  const [histLoading, setHistLoading] = useState<boolean>(true);
  const [boxLoading, setBoxLoading] = useState<boolean>(true);
  const [showSummaryTable, setShowSummaryTable] = useState<boolean>(true);

  useEffect(() => {
    setFeature(dataset === 'udise_2025_26' ? 'infrastructure_composite_pct' : 'overall_literacy');
  }, [dataset]);

  useEffect(() => {
    setHistLoading(true);
    api.getHistogram(feature, bins, selectedState, dataset)
      .then((res) => {
        setHistData(res);
        setHistLoading(false);
      })
      .catch(() => setHistLoading(false));
  }, [feature, bins, selectedState, dataset]);

  useEffect(() => {
    setBoxLoading(true);
    api.getBoxPlot(feature, groupBy, selectedState, dataset)
      .then((res) => {
        setBoxData(res);
        setBoxLoading(false);
      })
      .catch(() => setBoxLoading(false));
  }, [feature, groupBy, selectedState, dataset]);

  useEffect(() => {
    api.getEDAProfile(selectedState, dataset)
      .then((res) => setProfile(res))
      .catch(() => {});
  }, [selectedState, dataset]);

  const featureSelect = (
    <select
      aria-label="Distribution Variable"
      value={feature}
      onChange={(e) => setFeature(e.target.value)}
      className="text-xs font-medium bg-slate-50 border border-slate-300 rounded px-2 py-1 focus:outline-none focus:ring-1 focus:ring-blue-600 cursor-pointer"
    >
      {isModern ? (
        <>
          <option value="infrastructure_composite_pct">Infra Composite (25–26 %)</option>
          <option value="digital_readiness_pct">Digital Readiness (25–26 %)</option>
          <option value="electricity_pct">Schools with Electricity (%)</option>
          <option value="computer_pct">Schools with Computers (%)</option>
          <option value="internet_pct">Schools with Internet (%)</option>
          <option value="smart_classroom_func_pct">Smart Classrooms (%)</option>
          <option value="overall_ptr">Pupil–Teacher Ratio (PTR)</option>
          <option value="dropout_secondary_pct">Secondary Dropout Rate (%)</option>
          <option value="pgi_score">PGI-D District Score</option>
        </>
      ) : (
        <>
          <option value="overall_literacy">Overall Literacy (%)</option>
          <option value="female_literacy">Female Literacy (%)</option>
          <option value="male_literacy">Male Literacy (%)</option>
          <option value="schools_with_electricity_pct">Schools with Electricity (%)</option>
          <option value="schools_with_computer_pct">Schools with Computers (%)</option>
          <option value="schools_with_water_pct">Schools with Water (%)</option>
          <option value="urban_pop_pct">Urban Population (%)</option>
          <option value="composite_educational_index">Composite Index (/100)</option>
          <option value="dropout_risk_index">Dropout Risk Index (/100)</option>
        </>
      )}
    </select>
  );

  return (
    <div className="space-y-5">
      {/* Row 1: Histogram + Box Plot */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <HistogramChart
          data={histData}
          loading={histLoading}
          controls={
            <div className="flex items-center gap-2">
              {featureSelect}
              <select
                aria-label="Histogram Bins"
                value={bins}
                onChange={(e) => setBins(Number(e.target.value))}
                className="text-xs font-medium bg-slate-50 border border-slate-300 rounded px-2 py-1 cursor-pointer"
              >
                <option value={15}>15 bins</option>
                <option value={25}>25 bins</option>
                <option value={40}>40 bins</option>
              </select>
            </div>
          }
        />

        <BoxPlotChart
          data={boxData}
          loading={boxLoading}
          controls={
            selectedState === 'All' ? (
              <select
                aria-label="Box Plot Group By"
                value={groupBy}
                onChange={(e) => setGroupBy(e.target.value)}
                className="text-xs font-medium bg-slate-50 border border-slate-300 rounded px-2 py-1 cursor-pointer"
              >
                <option value="state_name">By Top States</option>
                <option value="cluster_label">By Cluster Profile</option>
                <option value="None">National Aggregate</option>
              </select>
            ) : undefined
          }
        />
      </div>

      {/* Missing-Value & Data Completeness Profile */}
      {profile?.missing_by_column && profile.missing_by_column.length > 0 && (
        <ChartCard
          title="Missing-Value & Completeness Profile"
          subtitle={`Field-level data completeness across ${profile.total_districts} districts in ${profile.dataset_name}`}
          heightClass="h-64"
        >
          <Plot
            data={[
              {
                type: 'bar',
                orientation: 'h',
                y: [...profile.missing_by_column].reverse().map((m: any) => getFeatureLabel(m.feature, true)),
                x: [...profile.missing_by_column].reverse().map((m: any) => m.completeness_pct),
                text: [...profile.missing_by_column].reverse().map((m: any) =>
                  m.missing_count > 0 ? `${m.completeness_pct}% (${m.missing_count} missing)` : '100% complete'
                ),
                textposition: 'outside',
                marker: {
                  color: [...profile.missing_by_column]
                    .reverse()
                    .map((m: any) => (m.missing_count > 0 ? '#D97706' : '#0D9488')),
                },
                hovertemplate: '<b>%{y}</b><br>Completeness: %{x}%<extra></extra>',
              },
            ]}
            layout={{
              autosize: true,
              height: 245,
              margin: { l: 155, r: 95, t: 8, b: 32 },
              paper_bgcolor: 'transparent',
              plot_bgcolor: 'transparent',
              xaxis: { range: [0, 118], title: { text: 'Completeness (%)', font: { size: 10 } }, gridcolor: '#F1F5F9' },
              yaxis: { tickfont: { size: 9.5 } },
            }}
            useResizeHandler
            style={{ width: '100%', height: '245px' }}
            config={PLOT_EXPORT_CONFIG}
          />
        </ChartCard>
      )}

      {/* Collapsible Summary Reference Table */}
      {profile && (
        <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
          <button
            onClick={() => setShowSummaryTable(!showSummaryTable)}
            className="w-full p-4 flex items-center justify-between text-left hover:bg-slate-50 transition-colors cursor-pointer"
          >
            <div>
              <h3 className="text-sm font-semibold text-navy-900">
                Summary Quantiles Table ({profile.total_districts} districts in scope)
              </h3>
              <p className="text-xs text-slate-500">
                Mean, standard deviation, and quartiles across core educational indicators
              </p>
            </div>
            {showSummaryTable ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
          </button>

          {showSummaryTable && (
            <div className="overflow-x-auto border-t border-slate-100">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase text-[10px] tracking-wider">
                  <tr>
                    <th className="py-2.5 px-4">Indicator</th>
                    <th className="py-2.5 px-4 text-right">Mean</th>
                    <th className="py-2.5 px-4 text-right">Std Dev</th>
                    <th className="py-2.5 px-4 text-right">Min</th>
                    <th className="py-2.5 px-4 text-right">Q1 (25%)</th>
                    <th className="py-2.5 px-4 text-right">Median</th>
                    <th className="py-2.5 px-4 text-right">Q3 (75%)</th>
                    <th className="py-2.5 px-4 text-right">Max</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {profile.key_metrics_summary?.map((m: any) => (
                    <tr key={m.feature} className="hover:bg-slate-50">
                      <td className="py-2.5 px-4 font-semibold text-navy-900">
                        {getFeatureLabel(m.feature)}
                      </td>
                      <td className="py-2.5 px-4 text-right font-medium">{m.mean.toLocaleString('en-IN')}</td>
                      <td className="py-2.5 px-4 text-right">{m.std.toLocaleString('en-IN')}</td>
                      <td className="py-2.5 px-4 text-right">{m.min.toLocaleString('en-IN')}</td>
                      <td className="py-2.5 px-4 text-right text-slate-500">{m.q25.toLocaleString('en-IN')}</td>
                      <td className="py-2.5 px-4 text-right font-semibold text-blue-700">{m.median.toLocaleString('en-IN')}</td>
                      <td className="py-2.5 px-4 text-right text-slate-500">{m.q75.toLocaleString('en-IN')}</td>
                      <td className="py-2.5 px-4 text-right">{m.max.toLocaleString('en-IN')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
