import React from 'react';
import Plot from 'react-plotly.js';
import { ChartCard } from '@/components/ui/ChartCard';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { getFeatureLabel } from '@/utils/featureLabels';

interface BoxPlotChartProps {
  data: {
    feature: string;
    group_by?: string;
    series: Array<{
      group: string;
      count: number;
      min: number;
      q1: number;
      median: number;
      q3: number;
      max: number;
      iqr: number;
      low_whisker: number;
      high_whisker: number;
      outliers: number[];
    }>;
  } | null;
  loading?: boolean;
  error?: string | null;
  controls?: React.ReactNode;
}

export const BoxPlotChart: React.FC<BoxPlotChartProps> = ({ data, loading, error, controls }) => {
  const feature = data?.feature || 'overall_literacy';
  const label = getFeatureLabel(feature);
  const series = data?.series || [];

  const sortedSeries = [...series].sort((a, b) => b.median - a.median);

  const plotData: any[] = sortedSeries.map((item) => ({
    type: 'box',
    name: item.group,
    q1: [item.q1],
    median: [item.median],
    q3: [item.q3],
    lowerfence: [item.low_whisker],
    upperfence: [item.high_whisker],
    y: item.outliers.length > 0 ? item.outliers : undefined,
    boxpoints: item.outliers.length > 0 ? 'outliers' : false,
    marker: {
      color: '#1D4ED8',
      size: 5,
      outliercolor: '#DC2626',
    },
    line: { width: 1.5, color: '#0F2942' },
    fillcolor: 'rgba(37, 99, 235, 0.16)',
    hovertemplate:
      `<b>%{fullData.name}</b> (n=${item.count})<br>` +
      `Median: ${item.median} | IQR: ${item.iqr}<br>` +
      `Q1: ${item.q1} | Q3: ${item.q3}<br>` +
      `Min–Max: ${item.min}–${item.max}<extra></extra>`,
  }));

  let insight: any = null;
  if (sortedSeries.length > 1) {
    const top = sortedSeries[0];
    const bottom = sortedSeries[sortedSeries.length - 1];
    const widest = [...sortedSeries].sort((a, b) => b.iqr - a.iqr)[0];
    insight = {
      observation: `${top.group} shows the highest median (${top.median}) while ${bottom.group} has the lowest (${bottom.median}) among compared groups.`,
      interpretation: `${widest.group} exhibits the widest intra-state spread (IQR = ${widest.iqr}), indicating strong internal district disparity.`,
    };
  } else if (sortedSeries.length === 1) {
    const s = sortedSeries[0];
    insight = {
      observation: `${s.group} (n=${s.count} districts): median is ${s.median}, spanning Q1=${s.q1} to Q3=${s.q3} (IQR=${s.iqr}).`,
      interpretation: s.outliers.length > 0 ? `${s.outliers.length} statistical outlier district(s) lie beyond 1.5×IQR whiskers.` : 'No statistical outliers detected beyond 1.5×IQR whiskers.',
    };
  }

  return (
    <ChartCard
      title={`Quartile & Outlier Box Plot: ${label}`}
      subtitle="Five-number summary (Min, Q1, Median, Q3, Max) with 1.5×IQR whiskers and outliers"
      controls={controls}
      loading={loading}
      error={error}
      empty={!loading && sortedSeries.length === 0}
      insight={insight}
    >
      <Plot
        data={plotData}
        layout={{
          autosize: true,
          height: 300,
          margin: { l: 50, r: 16, t: 10, b: 75 },
          paper_bgcolor: 'transparent',
          plot_bgcolor: 'transparent',
          showlegend: false,
          xaxis: {
            tickangle: -30,
            tickfont: { size: 9.5, color: '#475569' },
            gridcolor: '#F1F5F9',
          },
          yaxis: {
            title: { text: label, font: { size: 11, color: '#475569' } },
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
