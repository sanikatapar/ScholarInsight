import React from 'react';
import Plot from 'react-plotly.js';
import { ChartCard } from '@/components/ui/ChartCard';
import { PLOT_EXPORT_CONFIG } from '@/utils/plotlyConfig';
import { getFeatureLabel } from '@/utils/featureLabels';

interface CorrelationHeatmapProps {
  data: {
    features: string[];
    matrix: number[][];
  } | null;
  loading?: boolean;
  error?: string | null;
  controls?: React.ReactNode;
}

export const CorrelationHeatmap: React.FC<CorrelationHeatmapProps> = ({ data, loading, error, controls }) => {
  const features = data?.features || [];
  const matrix = data?.matrix || [];
  const shortLabels = features.map((f) => getFeatureLabel(f, true));

  const annotations: any[] = [];
  let strongestPos = { a: '', b: '', r: -1 };
  let strongestNeg = { a: '', b: '', r: 1 };

  for (let i = 0; i < features.length; i++) {
    for (let j = 0; j < features.length; j++) {
      const val = matrix[i]?.[j] ?? 0;
      annotations.push({
        xref: 'x',
        yref: 'y',
        x: shortLabels[j],
        y: shortLabels[i],
        text: val.toFixed(2),
        font: {
          family: 'Inter, sans-serif',
          size: features.length > 10 ? 8 : 9.5,
          color: Math.abs(val) > 0.52 ? '#FFFFFF' : '#0F172A',
        },
        showarrow: false,
      });

      if (i < j && !features[i].includes('composite') && !features[j].includes('composite') && !features[i].includes('dropout') && !features[j].includes('dropout')) {
        if (val > strongestPos.r) strongestPos = { a: shortLabels[i], b: shortLabels[j], r: val };
        if (val < strongestNeg.r) strongestNeg = { a: shortLabels[i], b: shortLabels[j], r: val };
      }
    }
  }

  const plotData: any[] = [
    {
      z: matrix,
      x: shortLabels,
      y: shortLabels,
      type: 'heatmap',
      colorscale: [
        [0.0, '#B91C1C'],
        [0.3, '#FCA5A5'],
        [0.5, '#F8FAFC'],
        [0.7, '#93C5FD'],
        [1.0, '#0F2942'],
      ],
      zmin: -1.0,
      zmax: 1.0,
      hoverongaps: false,
      colorbar: {
        title: { text: 'r', font: { size: 11, color: '#334155' } },
        thickness: 12,
        len: 0.85,
        tickfont: { size: 9.5, color: '#64748B' },
      },
      hovertemplate: '<b>%{y}</b> vs <b>%{x}</b><br>Pearson r = %{z:.3f}<extra></extra>',
    },
  ];

  const insight =
    features.length >= 2
      ? {
          observation: `Strongest non-derived positive correlation: ${strongestPos.a} & ${strongestPos.b} (r = ${strongestPos.r.toFixed(2)}).`,
          keyFinding: `Strongest inverse relationship: ${strongestNeg.a} & ${strongestNeg.b} (r = ${strongestNeg.r.toFixed(2)}).`,
        }
      : null;

  return (
    <ChartCard
      title="Pearson Correlation Matrix Heatmap"
      subtitle="Pairwise linear correlation coefficients (r from -1.0 to +1.0) across district indicators"
      controls={controls}
      loading={loading}
      error={error}
      empty={!loading && matrix.length === 0}
      insight={insight}
      heightClass="h-[400px]"
    >
      <div className="w-full overflow-hidden">
        <Plot
          data={plotData}
          layout={{
            autosize: true,
            height: 410,
            margin: { l: 120, r: 20, t: 10, b: 110 },
            paper_bgcolor: 'transparent',
            plot_bgcolor: 'transparent',
            annotations,
            xaxis: { tickangle: -40, tickfont: { size: 9.5, color: '#334155' }, ticks: '' },
            yaxis: { tickfont: { size: 9.5, color: '#334155' }, ticks: '', autorange: 'reversed' },
          }}
          useResizeHandler={true}
          style={{ width: '100%', height: '100%' }}
          config={PLOT_EXPORT_CONFIG}
        />
      </div>
    </ChartCard>
  );
};
