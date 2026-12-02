import React from 'react';
import Plot from 'react-plotly.js';
import { ChartCard } from '@/components/ui/ChartCard';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { getFeatureLabel } from '@/utils/featureLabels';

interface ScatterPlotChartProps {
  data: {
    x_feature: string;
    y_feature: string;
    count: number;
    pearson_r: number;
    covariance?: number;
    p_value: number;
    show_trendline: boolean;
    trendline: {
      slope: number;
      intercept: number;
      r_squared: number;
      x: number[];
      y: number[];
    } | null;
    interpretation: string;
    points: Array<{
      name: string;
      state_name: string;
      cluster_label: string;
      x: number;
      y: number;
    }>;
  } | null;
  loading?: boolean;
  error?: string | null;
  controls?: React.ReactNode;
}

const CLUSTER_COLORS: Record<string, string> = {
  'Aspirational: Critical Infrastructure & High Need': '#DC2626',
  'Developing: Moderate Literacy & Rural Disparity': '#64748B',
  'Progressing: Strong Coverage & Urbanizing': '#2563EB',
  'Advanced: High Literacy & Educational Hub': '#0F2942',
  'High Priority: Infrastructure & Digital Gap': '#DC2626',
  'Developing: Moderate Connectivity & PTR Pressure': '#64748B',
  'Advancing: Strong Core Infra, Growing Digital': '#2563EB',
  'High Performing: Near-Universal Infra & Digital Readiness': '#0F2942',
};

export const ScatterPlotChart: React.FC<ScatterPlotChartProps> = ({ data, loading, error, controls }) => {
  const xLabel = getFeatureLabel(data?.x_feature || 'schools_with_electricity_pct');
  const yLabel = getFeatureLabel(data?.y_feature || 'overall_literacy');
  const points = data?.points || [];

  // Group points by cluster_label for clear legend
  const grouped: Record<string, typeof points> = {};
  points.forEach((p) => {
    const key = p.cluster_label || 'Unassigned';
    if (!grouped[key]) grouped[key] = [];
    grouped[key].push(p);
  });

  const traces: any[] = Object.entries(grouped).map(([cluster, pts]) => ({
    x: pts.map((p) => p.x),
    y: pts.map((p) => p.y),
    text: pts.map((p) => `<b>${p.name}</b> (${p.state_name})<br>${xLabel}: ${p.x}<br>${yLabel}: ${p.y}`),
    mode: 'markers',
    type: 'scatter',
    name: cluster.split(':')[0],
    marker: {
      size: 6.5,
      color: CLUSTER_COLORS[cluster] || '#64748B',
      opacity: 0.78,
    },
    hovertemplate: '%{text}<extra></extra>',
  }));

  if (data?.show_trendline && data.trendline) {
    traces.push({
      x: data.trendline.x,
      y: data.trendline.y,
      mode: 'lines',
      type: 'scatter',
      name: `OLS Fit (R²=${data.trendline.r_squared.toFixed(2)})`,
      line: { color: '#0F172A', width: 2, dash: 'dash' },
      hoverinfo: 'skip',
    });
  }

  return (
    <ChartCard
      title={`Bivariate Scatter: ${getFeatureLabel(data?.y_feature || '', true)} vs. ${getFeatureLabel(data?.x_feature || '', true)}`}
      subtitle={
        data
          ? `n = ${data.count} districts • Pearson r = ${data.pearson_r}${data.covariance !== undefined ? ` • Cov = ${data.covariance}` : ''} (p = ${data.p_value < 0.0001 ? '< 0.0001' : data.p_value})`
          : 'Relationship between district indicators with statistically validated trendline'
      }
      controls={controls}
      loading={loading}
      error={error}
      empty={!loading && points.length === 0}
      insight={
        data
          ? {
              observation: data.interpretation,
              interpretation: data.show_trendline
                ? `OLS trendline shown (p < 0.05 and |r| ≥ 0.20). Slope = ${data.trendline?.slope}.`
                : 'Linear trendline omitted because linear correlation is weak or non-significant.',
            }
          : null
      }
      heightClass="h-[400px]"
    >
      <Plot
        data={traces}
        layout={{
          autosize: true,
          height: 390,
          margin: { l: 55, r: 16, t: 10, b: 60 },
          paper_bgcolor: 'transparent',
          plot_bgcolor: 'transparent',
          showlegend: true,
          legend: { orientation: 'h', y: -0.18, x: 0, font: { size: 10 } },
          xaxis: {
            title: { text: xLabel, font: { size: 11, color: '#475569' } },
            tickfont: { size: 10, color: '#64748B' },
            gridcolor: '#F1F5F9',
            zeroline: false,
          },
          yaxis: {
            title: { text: yLabel, font: { size: 11, color: '#475569' } },
            tickfont: { size: 10, color: '#64748B' },
            gridcolor: '#F1F5F9',
            zeroline: false,
          },
        }}
        useResizeHandler={true}
        style={{ width: '100%', height: '100%' }}
        config={PLOT_EXPORT_CONFIG}
      />
    </ChartCard>
  );
};

