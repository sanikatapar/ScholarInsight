import React from 'react';
import Plot from 'react-plotly.js';
import { ChartCard } from '@/components/ui/ChartCard';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { getFeatureLabel, getFeatureUnit } from '@/utils/featureLabels';

interface HistogramChartProps {
  data: {
    feature: string;
    bins: number[];
    counts: number[];
    density_curve: { x: number; y: number }[];
    stats: any;
  } | null;
  loading?: boolean;
  error?: string | null;
  controls?: React.ReactNode;
}

export const HistogramChart: React.FC<HistogramChartProps> = ({ data, loading, error, controls }) => {
  const feature = data?.feature || 'overall_literacy';
  const label = getFeatureLabel(feature);
  const unit = getFeatureUnit(feature);

  const binMidpoints: number[] = [];
  const binWidths: number[] = [];
  if (data?.bins && data.bins.length >= 2) {
    for (let i = 0; i < data.bins.length - 1; i++) {
      binMidpoints.push((data.bins[i] + data.bins[i + 1]) / 2);
      binWidths.push(data.bins[i + 1] - data.bins[i]);
    }
  }

  const kdeX = data?.density_curve?.map((p) => p.x) || [];
  const kdeY = data?.density_curve?.map((p) => p.y) || [];

  const plotData: any[] = [
    {
      x: binMidpoints,
      y: data?.counts || [],
      width: binWidths,
      type: 'bar',
      name: 'District Count',
      marker: {
        color: 'rgba(37, 99, 235, 0.72)',
        line: { color: '#1E3A8A', width: 1 },
      },
      hovertemplate: `<b>Interval Midpoint:</b> %{x:.1f} ${unit}<br><b>Districts:</b> %{y}<extra></extra>`,
    },
    ...(kdeX.length > 0
      ? [
          {
            x: kdeX,
            y: kdeY,
            type: 'scatter',
            mode: 'lines',
            name: 'Gaussian KDE',
            line: { color: '#0F2942', width: 2.2, shape: 'spline' },
            hovertemplate: `<b>Value:</b> %{x:.1f} ${unit}<br><b>Density:</b> %{y:.1f}<extra></extra>`,
          },
        ]
      : []),
  ];

  // Dynamic statistical insight
  let insight: any = null;
  if (data?.stats) {
    const { mean, median, std_dev, skewness, count } = data.stats;
    const skewDir =
      skewness < -0.35
        ? 'left-skewed (a tail of lower-performing districts pulls the mean below the median)'
        : skewness > 0.35
        ? 'right-skewed (a subset of high values pulls the mean above the median)'
        : 'approximately symmetric around the central tendency';
    insight = {
      observation: `Across ${count} districts, ${getFeatureLabel(feature, true)} averages ${mean}${unit === '%' ? '%' : ''} (median ${median}${unit === '%' ? '%' : ''}, SD ${std_dev}).`,
      interpretation: `Distribution is ${skewDir} (skewness = ${skewness}).`,
    };
  }

  return (
    <ChartCard
      title={`Distribution: ${label}`}
      subtitle="District frequency histogram overlaid with scaled Gaussian Kernel Density curve"
      controls={controls}
      loading={loading}
      error={error}
      empty={!loading && (!data || !data.bins || data.bins.length < 2)}
      insight={insight}
    >
      <Plot
        data={plotData}
        layout={{
          autosize: true,
          height: 300,
          margin: { l: 48, r: 16, t: 10, b: 44 },
          paper_bgcolor: 'transparent',
          plot_bgcolor: 'transparent',
          showlegend: true,
          legend: { orientation: 'h', y: -0.22, x: 0 },
          xaxis: {
            title: { text: label, font: { size: 11, color: '#475569' } },
            tickfont: { size: 10, color: '#64748B' },
            gridcolor: '#F1F5F9',
            zeroline: false,
          },
          yaxis: {
            title: { text: 'Number of Districts', font: { size: 11, color: '#475569' } },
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
